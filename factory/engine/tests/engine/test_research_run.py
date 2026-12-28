"""#474: the shipped research workflow end to end against the fakes. Triage picks research, the owner confirms the
questions, one gather task runs per question, the report is drafted and critiqued, and the doc sink delivers one pull
request that adds only docs/research/<run id>.md. The run is read-only, so no branch exists before delivery.
"""

import json
import subprocess

from factory_engine import decisions as D
from factory_engine import state
from factory_engine.adapters.worker.fake import FakeWorkerAdapter, ok
from factory_engine.engine import Engine
from factory_engine.types import Request, Source

RUN = "compare-vendors-r1s2t"
TRIAGE = json.dumps({"schema_version": 1, "type": "research", "workflow": "research", "confidence": 1.0,
                     "type_source": "explicit"})
QUESTIONS = json.dumps([{"id": "q1", "question": "What does vendor A charge per seat?"},
                        {"id": "q2", "question": "What does vendor B charge per seat?"}])
NOTES = {"q1": "https://a.example/pricing", "q2": "https://b.example/pricing"}
CITED = ("# Seat prices\n\nVendor A charges 12 USD a seat [1], and vendor B 10 USD [2].\n\n"
         "## What is unknown\n\nVolume discounts.\n\n## Sources\n\n[1] https://a.example/pricing\n"
         "[2] https://b.example/pricing\n")
UNCITED = "# Seat prices\n\nVendor A is cheaper than vendor B.\n"


def _notes(address: str) -> str:
    return json.dumps({"schema_version": 1, "question": "q",
                       "sources": [{"address": address, "says": "a seat price", "trust": "vendor page"}]})


def _request() -> Request:
    src = Source("cli", "acme/report#7", "Compare the two vendors' seat prices", "Which is cheaper?", [], "alice", [])
    return Request("cli-7", src, "sha7", "repo", "Compare the two vendors' seat prices", "research", "explicit", None, [])


def _engine(repo, cfg, tracker, prs, clock, run_dir, drafts: list[str]):
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    script = {"rules": [ok(work("rules", "triage.json"))], "questions": [ok(work("questions", "questions.json"))],
              **{q: [ok(work(q, "artifact.json"))] for q in NOTES},
              "draft": [ok(work("draft", "report.md"))] * len(drafts),
              "red-team": [ok(work("red-team", "critique.json"))] * len(drafts)}
    writes = {"rules": {"triage.json": TRIAGE}, "questions": {"questions.json": QUESTIONS},
              **{q: {"artifact.json": _notes(a)} for q, a in NOTES.items()},
              "red-team": {"critique.json": json.dumps({"schema_version": 1, "findings": []})}}
    worker = FakeWorkerAdapter(script, writes=writes)
    real_start, left = worker.start, list(drafts)

    def start(ctx, conf, log):
        if ctx.task_id == "draft":  # each visit of synthesize writes the next draft
            (ctx.task_dir / "report.md").write_text(left.pop(0))
        return real_start(ctx, conf, log)

    worker.start = start
    return Engine(repo, cfg, workers={"fake": worker}, command=worker, tracker=tracker, prs=prs, clock=clock), worker


def _approve_scope(run_dir) -> None:
    visit = D.latest_visit(state.read_run(run_dir), "scope")
    doc = D.read_decision(run_dir, "scope", visit)
    D.record(run_dir, "scope", visit, packet_sha=doc["packet"]["sha"],
             choices={d["id"]: "approve" for d in doc["packet"]["decisions"]}, by="owner", channel="cli", notes="")


def _run_branch_exists(repo) -> bool:
    """The branch named after the run, locally or on the remote. Task branches (`<run>--<task>`) are the engine's own,
    local and never pushed (module 7), so they are not the run's branch."""
    refs = subprocess.run(["git", "-C", str(repo), "for-each-ref", "--format=%(refname)", f"refs/heads/{RUN}"],
                          capture_output=True, text=True, check=True).stdout
    remote = subprocess.run(["git", "-C", str(repo), "ls-remote", "--heads", "origin", RUN], capture_output=True,
                            text=True, check=True).stdout
    return bool(refs.strip() or remote.strip())


def _at_scope_stop(new_run, repo, cfg, tracker, prs, clock, drafts):
    run_dir = new_run(_request(), run_id=RUN)
    eng, worker = _engine(repo, cfg, tracker, prs, clock, run_dir, drafts)
    assert eng.run([RUN]).runs == {RUN: "awaiting_approval"}
    run = state.read_run(run_dir)
    assert (run.workflow, run.stage, run.branch) == ("research", "scope", None)
    assert not _run_branch_exists(repo)  # read-only: no branch named after the run before delivery
    _approve_scope(run_dir)
    return run_dir, eng, worker


def test_a_research_run_gathers_each_question_and_delivers_one_report_pull_request(new_run, repo, cfg, tracker, prs,
                                                                                   clock):
    """AC-2 of #474."""
    run_dir, eng, worker = _at_scope_stop(new_run, repo, cfg, tracker, prs, clock, [CITED])
    assert eng.run([RUN]).runs == {RUN: "awaiting_approval"}
    run = state.read_run(run_dir)
    assert [(s.id, s.status) for s in run.stages] == [("triage", "done"), ("scope", "done"), ("gather", "done"),
                                                      ("synthesize", "done"), ("critique", "done")]
    started = [c.task_id for c in worker.started]
    assert started[:2] + sorted(started[2:4]) + started[4:] == ["rules", "questions", "q1", "q2", "draft", "red-team"]
    assert {c.task_id: c.question for c in worker.started if c.task_id in NOTES} == {
        "q1": "What does vendor A charge per seat?", "q2": "What does vendor B charge per seat?"}
    assert [e.data["gate"] for e in state.read_events(run_dir) if e.type == "gate_passed" and
            e.data.get("stage") == "critique"] == ["every-claim-has-source"]
    assert run.pr is not None and len(prs.prs) == 1
    changed = subprocess.run(["git", "-C", str(run.worktree), "diff", "--name-only", "origin/main...HEAD"],
                             capture_output=True, text=True, check=True).stdout.split()
    assert changed == [f"docs/research/{RUN}.md"]
    assert (run.worktree / "docs" / "research" / f"{RUN}.md").read_text() == CITED
    assert _run_branch_exists(repo) and prs.prs[run.pr.number].ref.head == RUN


def test_a_critique_failure_goes_back_to_synthesize_once_and_the_second_failure_blocks(new_run, repo, cfg, tracker,
                                                                                     prs, clock):
    """AC-4 of #474: an uncited draft fails `every-claim-has-source`, the run goes back to synthesize once with the
    failure as feedback, the second uncited draft fails again, and the run blocks for a person with no pull request."""
    run_dir, eng, worker = _at_scope_stop(new_run, repo, cfg, tracker, prs, clock, [UNCITED, UNCITED])
    assert eng.run([RUN]).runs == {RUN: "blocked"}
    run = state.read_run(run_dir)
    assert run.loops == {"critique->synthesize": 1}
    assert [c.task_id for c in worker.started].count("draft") == 2
    [record] = [json.loads(p.read_text()) for p in (run_dir / "tasks" / "draft" / "feedback").glob("*.json")]
    assert record["gate"] == "every-claim-has-source" and "report.md:3: cites no source" in record["output_tail"]
    assert run.attention.kind == "blocked" and "reached its limit of 1" in run.attention.summary
    assert run.pr is None and prs.prs == {} and not _run_branch_exists(repo)
