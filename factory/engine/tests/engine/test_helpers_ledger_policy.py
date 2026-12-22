"""Issue #455: the `helpers-ledger` gate judges a task by that task's own `helpers:` block. The workflow loader builds
every gate with empty args, so before the fix the gate always saw `mode: off, max: 0` and failed any ledger with a
helper in it, even on a task whose policy allowed two."""

import json

from factory_engine import state
from factory_engine.adapters.worker.fake import ok

from engine_helpers import TRIAGE_JSON

WORKFLOW = """\
name: chore
type: chore
sink: pull_request
policy: {write: true, deny_paths: []}
defaults: {retries: 0, timeout_minutes: 5, checkpoint_every_minutes: 10, max_restarts: 0}
stages:
  - id: root-cause
    tasks:
      - {id: cause, skill: root-cause, out: cause.json, helpers: {mode: auto, max: 2}}
    gate: [{check: helpers-ledger}]
"""


def _ledger(n: int) -> str:
    return "".join(json.dumps({"name": f"helper-{i}", "purpose": "split the work", "started": "2026-12-22T00:00:00Z"})
                   + "\n" for i in range(n))


TWO_TASKS = WORKFLOW.replace(
    "      - {id: cause, skill: root-cause, out: cause.json, helpers: {mode: auto, max: 2}}\n",
    "      - {id: cause, skill: root-cause, out: cause.json, helpers: {mode: auto, max: 2}}\n"
    "      - {id: other, skill: root-cause, out: other.json}\n")


def _run_with_ledger(new_run, engine, repo, helpers: int, workflow: str = WORKFLOW, other_helpers: int = 0):
    run_dir = new_run()
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    script = {"rules": [ok(work("rules", "triage.json"))], "cause": [ok(work("cause", "cause.json"))],
              "other": [ok(work("other", "other.json"))]}
    writes = {"rules": {"triage.json": TRIAGE_JSON}, "cause": {"cause.json": "{}", "helpers.jsonl": _ledger(helpers)},
              "other": {"other.json": "{}", "helpers.jsonl": _ledger(other_helpers)}}
    eng, _ = engine(script, writes)
    wf_dir = repo / ".factory" / "config" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    (wf_dir / "chore.yaml").write_text(workflow)
    eng.tick("bump-q1w2e")  # triage
    result = eng.tick("bump-q1w2e")  # cause runs, joins, and its stage gates run
    return run_dir, [g for g in result.gates if g.gate == "helpers-ledger"]


def test_the_ledger_gate_passes_a_ledger_within_the_tasks_helper_maximum(new_run, engine, repo):
    run_dir, ledger_gates = _run_with_ledger(new_run, engine, repo, helpers=2)

    assert [(g.passed, g.code) for g in ledger_gates] == [(True, "ok")]
    assert ledger_gates[0].details["mode"] == "auto" and ledger_gates[0].details["max"] == 2
    assert next(s for s in state.read_run(run_dir).stages if s.id == "root-cause").status == "done"


def test_the_ledger_gate_fails_a_ledger_over_the_tasks_helper_maximum(new_run, engine, repo):
    _, ledger_gates = _run_with_ledger(new_run, engine, repo, helpers=3)

    assert [(g.passed, g.code) for g in ledger_gates] == [(False, "gate.ledger_over_max")]
    assert "the maximum is 2" in ledger_gates[0].output_tail


def test_one_stage_gate_judges_each_task_by_its_own_policy(new_run, engine, repo):
    """bug-fix.yaml's shape: one stage gate over a task allowed two helpers and a task left at the default (off).
    A gate given one policy for the whole stage would judge both tasks alike."""
    _, ledger_gates = _run_with_ledger(new_run, engine, repo, helpers=1, workflow=TWO_TASKS, other_helpers=1)

    assert sorted((g.details["mode"], g.details["max"], g.passed) for g in ledger_gates) == [
        ("auto", 2, True), ("off", 0, False)]
