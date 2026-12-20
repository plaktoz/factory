"""Module 8, the worker-error row: an artifact that fails its stage's schema gate is a worker error. The engine retries
the same task as a new attempt, with a feedback record that names the gate's message, up to `retries`, then blocks the
run. Before the fix, the stage gate's `retry_task` routing changed nothing: the done task stayed done and every later
pass ran the same gate on the same file again, without end (1,250 events in 5 minutes on a live run, 2026-11-29)."""

import json

from factory_engine import state
from factory_engine.adapters.worker.fake import ok

from engine_helpers import TRIAGE_JSON

WORKFLOW = """\
name: chore
type: chore
sink: pull_request
policy: {write: true, deny_paths: []}
defaults: {retries: RETRIES, timeout_minutes: 5, checkpoint_every_minutes: 10, max_restarts: 0}
stages:
  - id: root-cause
    tasks: [{id: cause, skill: root-cause, out: cause.json}]
    gate: [{schema: stage-report}]
"""

BAD = json.dumps({"root_cause": "rows[:-1] drops the last row"})  # the shape a live worker wrote: no stage, no summary
GOOD = json.dumps({"schema_version": 1, "stage": "root-cause", "summary": "rows[:-1] drops the last row",
                   "claims": [{"claim": "the slice skips the last row", "file": "services/api.py", "line": 1}]})


def _setup(new_run, engine, repo, retries: int, attempts: int):
    run_dir = new_run()
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    script = {"rules": [ok(work("rules", "triage.json"))], "cause": [ok(work("cause", "cause.json"))] * attempts}
    writes = {"rules": {"triage.json": TRIAGE_JSON}, "cause": {"cause.json": BAD}}
    eng, worker = engine(script, writes)
    wf_dir = repo / ".factory" / "config" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    (wf_dir / "chore.yaml").write_text(WORKFLOW.replace("RETRIES", str(retries)))
    return run_dir, eng, worker, writes


def _events(run_dir, kind):
    return [e for e in state.read_events(run_dir) if e.type == kind]


def test_an_artifact_that_fails_its_schema_gets_a_new_attempt_with_the_gate_message_as_feedback(new_run, engine, repo):
    run_dir, eng, worker, writes = _setup(new_run, engine, repo, retries=2, attempts=2)

    eng.tick("bump-q1w2e")                      # triage
    eng.tick("bump-q1w2e")                      # cause attempt 1 writes BAD; the schema gate fails
    assert [e.data["code"] for e in _events(run_dir, "gate_failed")] == ["gate.schema"]
    cause = state.read_task(run_dir, "cause")
    assert cause.status == "pending" and cause.attempt == 1  # retried as a new attempt, not left done

    feedback = sorted((run_dir / "tasks" / "cause" / "feedback").glob("*-root-cause-to-root-cause.json"))
    assert len(feedback) == 1, "the retry carries one feedback record into the task folder"
    doc = json.loads(feedback[0].read_text())
    assert doc["gate"] == "schema: stage-report" and "is a required property" in doc["output_tail"]
    assert not (run_dir / "tasks" / "cause" / "work" / "cause.json").exists()  # the next attempt cannot pass on it

    writes["cause"]["cause.json"] = GOOD
    result = eng.run(["bump-q1w2e"])
    assert [c.attempt for c in worker.started if c.task_id == "cause"] == [1, 2]
    assert len(_events(run_dir, "gate_failed")) == 1
    assert result.runs["bump-q1w2e"] != "blocked"
    assert next(s for s in state.read_run(run_dir).stages if s.id == "root-cause").status == "done"


def test_a_schema_gate_that_keeps_failing_blocks_the_run_when_retries_run_out(new_run, engine, repo):
    run_dir, eng, worker, _ = _setup(new_run, engine, repo, retries=2, attempts=3)

    result = eng.run(["bump-q1w2e"])

    assert result.runs["bump-q1w2e"] == "blocked"
    assert [c.attempt for c in worker.started if c.task_id == "cause"] == [1, 2, 3]  # 1 attempt + 2 retries
    assert len(_events(run_dir, "gate_failed")) == 3                                  # once per attempt, no loop
    run = state.read_run(run_dir)
    assert run.stage == "root-cause" and run.attention is not None
    assert "schema" in run.attention.summary


def test_with_no_retries_one_bad_artifact_blocks_the_run_at_once(new_run, engine, repo):
    run_dir, eng, worker, _ = _setup(new_run, engine, repo, retries=0, attempts=1)

    result = eng.run(["bump-q1w2e"])

    assert result.runs["bump-q1w2e"] == "blocked"
    assert len(_events(run_dir, "gate_failed")) == 1


def test_a_skill_task_is_told_its_gates_schema_and_its_task_worktree_has_the_skill_link(new_run, engine, repo):
    """The two causes of the live run's bad artifact (2026-11-29): the prompt named no schema (the context said none),
    and the worker's own worktree had no `.claude/skills/factory-<skill>` link, so it could not read the skill."""
    run_dir, eng, worker, _ = _setup(new_run, engine, repo, retries=0, attempts=1)

    eng.run(["bump-q1w2e"])

    ctx = next(c for c in worker.started if c.task_id == "cause")
    assert ctx.output_schema == "stage-report"
    assert (ctx.worktree / ".claude" / "skills" / "factory-root-cause" / "SKILL.md").is_file()


def test_a_skipped_task_in_a_schema_gated_stage_is_not_gated_and_does_not_crash_the_run(new_run, engine, repo):
    """A task skipped by `when` wrote no artifact on purpose. Gating it gave gate.no_artifact, and the retry path then
    built a feedback record with loop 0, which the feedback schema refuses (found in review, 2026-11-30)."""
    run_dir = new_run()
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    script = {"rules": [ok(work("rules", "triage.json"))], "cause": [ok(work("cause", "cause.json"))]}
    writes = {"rules": {"triage.json": TRIAGE_JSON}, "cause": {"cause.json": GOOD}}
    eng, worker = engine(script, writes)
    wf_dir = repo / ".factory" / "config" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    (wf_dir / "chore.yaml").write_text(WORKFLOW.replace("RETRIES", "2").replace(
        "tasks: [{id: cause, skill: root-cause, out: cause.json}]",
        "tasks: [{id: cause, skill: root-cause, out: cause.json},\n"
        "            {id: extra, skill: root-cause, out: extra.json, when: {artifact: triage.json, confidence_below: 0.5}}]"))

    result = eng.run(["bump-q1w2e"])

    assert [c.task_id for c in worker.started] == ["rules", "cause"]   # `extra` was skipped: confidence is 1.0
    assert result.runs["bump-q1w2e"] != "blocked"
    assert not _events(run_dir, "gate_failed")
    assert next(s for s in state.read_run(run_dir).stages if s.id == "root-cause").status == "done"


def test_on_an_owning_tracks_edge_a_bad_artifact_is_still_retried_not_routed_to_an_owner(new_run, engine, repo):
    """A schema failure is the task's own worker error, so a later stage's `route: owning-tracks` edge does not look
    for an owning track (it would find none and block); the task gets a new attempt."""
    run_dir, eng, worker, writes = _setup(new_run, engine, repo, retries=2, attempts=2)
    (repo / ".factory" / "config" / "workflows" / "chore.yaml").write_text(
        WORKFLOW.replace("RETRIES", "2").replace("  - id: root-cause\n", "  - id: build\n"
            "    tasks: [{id: a, skill: implement, scope: [\"services/**\"], out: a.json}]\n  - id: root-cause\n    needs: [build]\n")
        + "    on_fail: {goto: build, max: 1, route: owning-tracks}\n")
    worker.script["a"] = [ok(run_dir / "tasks" / "a" / "work" / "a.json")]
    writes["a"] = {"a.json": "{}"}
    eng.tick("bump-q1w2e")                      # triage
    eng.tick("bump-q1w2e")                      # build, then cause attempt 1 writes BAD
    eng.tick("bump-q1w2e")
    assert state.read_run(run_dir).status != "blocked", state.read_run(run_dir).attention
    assert state.read_task(run_dir, "cause").status == "pending"
