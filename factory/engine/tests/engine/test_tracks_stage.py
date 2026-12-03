"""E8, the engine step: a stage with `tasks_from: tracks` reads the approved tasks.md of the change the request names, from
the run's worktree, and builds one task per track from its runbook (feature-openspec.md section 5A)."""

from factory_engine import decisions as D
from factory_engine import state
from factory_engine.adapters.worker.fake import ok

from engine_helpers import TRIAGE_JSON

PLAN = """\
## 1. Contract (runbook: contract)
- [ ] 1.1 Define the endpoint (scenario: CSV flag)

## 2. Backend (runbook: backend, needs: 1)
- [ ] 2.1 Add the renderer (scenario: CSV flag)
"""

WORKFLOW = """\
name: chore
type: chore
sink: pull_request
policy: {write: true}
stages:
  - id: plan
    tasks: [{id: plan, skill: plan, scope: ["openspec/changes/*/tasks.md", "openspec/changes/*/specs/*/spec.md"], out: tasks.md}]
    gate: [{check: scope-diff}]
    approval: human
    on_reject: {goto: plan}
  - id: build
    needs: [plan]
    tasks_from: tracks
    task_template: {skill: implement, helpers: {mode: off}, timeout_minutes: 30}
"""


def _runbooks(repo):
    rb = repo / ".factory" / "config" / "runbooks"
    rb.mkdir(parents=True, exist_ok=True)
    (rb / "contract.yaml").write_text('description: "Contract work."\nskill: implement\nscope: [api/**]\n')
    (rb / "backend.yaml").write_text('description: "Server work."\nskill: implement\nscope: [services/api/**]\n')


def _request_naming_a_change():
    from factory_engine.types import Request, Source
    src = Source("cli", "acme/report#1", "Add the CSV export", "Export it.", ["feature"], "alice", [])
    return Request("cli-1", src, "sha1", "repo", "Add the CSV export", "feature", "explicit", None, [],
                   change="add-csv-export", runbooks=["contract", "backend"])


def test_a_tracks_stage_builds_one_task_per_track_of_the_approved_plan(new_run, engine, repo):
    run_dir = new_run(_request_naming_a_change())
    _runbooks(repo)
    wf = repo / ".factory" / "config" / "workflows"
    wf.mkdir(parents=True, exist_ok=True)
    (wf / "chore.yaml").write_text(WORKFLOW)
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    script = {"rules": [ok(work("rules", "triage.json"))], "plan": [ok(work("plan", "tasks.md"))],
              "contract": [ok(work("contract", "artifact.json"))], "backend": [ok(work("backend", "artifact.json"))]}
    writes = {"rules": {"triage.json": TRIAGE_JSON}, "plan": {"tasks.md": PLAN},
              "contract": {"artifact.json": "{}"}, "backend": {"artifact.json": "{}"}}
    eng, worker = engine(script, writes)
    eng.run(["bump-q1w2e"])   # triage ends here, which creates the run's worktree
    eng.run(["bump-q1w2e"])   # the plan stage runs and reaches its approval stop, which creates the decision file
    run = state.read_run(run_dir)
    # The change is merged before the run starts, so the approved plan is in the run's worktree (E4).
    plan_dir = run.worktree / "openspec" / "changes" / "add-csv-export"
    plan_dir.mkdir(parents=True)
    (plan_dir / "tasks.md").write_text(PLAN)
    # The owner approves the plan at the plan stage's stop, as the verify tests do. Only then does the tracks stage run.
    visit = 1
    doc = D.read_decision(run_dir, "plan", visit)
    D.record(run_dir, "plan", visit, packet_sha=doc["packet"]["sha"],
             choices={d["id"]: "approve" for d in doc["packet"]["decisions"]}, by="owner", channel="cli")
    eng.run(["bump-q1w2e"])
    started = [c.task_id for c in worker.started]
    assert "contract" in started and "backend" in started


def test_a_tracks_stage_with_no_approved_plan_yet_has_no_tasks_and_does_not_stop_the_run(new_run, engine, repo):
    """Before the plan is approved there is no tasks.md, so the stage has no tasks yet: it is not started, and the run
    waits at its plan stage. It is an error only when the plan exists and is invalid."""
    run_dir = new_run(_request_naming_a_change())
    _runbooks(repo)
    wf = repo / ".factory" / "config" / "workflows"
    wf.mkdir(parents=True, exist_ok=True)
    (wf / "chore.yaml").write_text(WORKFLOW)
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    script = {"rules": [ok(work("rules", "triage.json"))], "plan": [ok(work("plan", "tasks.md"))]}
    writes = {"rules": {"triage.json": TRIAGE_JSON}, "plan": {"tasks.md": PLAN}}
    eng, worker = engine(script, writes)
    result = eng.run(["bump-q1w2e"])
    assert "contract" not in [c.task_id for c in worker.started]
    assert result.runs["bump-q1w2e"] != "failed"
