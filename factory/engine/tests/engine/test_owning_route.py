"""E14, the wiring (feature-openspec.md section 4B.4): a failed scope-diff gate on an edge with `route: owning-tracks` routes
the failure to the task that owns it. Shaped exactly like the proven failed-gate test in test_engine.py: one run, the
violation planted in the task worktree, and assertions on the loop counter and the run branch."""

from factory_engine import gitops, state
from factory_engine.adapters.worker.fake import ok

from engine_helpers import TRIAGE_JSON


def test_a_failed_gate_on_an_owning_tracks_edge_routes_to_the_owner_and_counts_its_loop(new_run, engine, repo):
    from test_engine import _plant_in_task_worktree
    run_dir = new_run()
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    script = {"rules": [ok(work("rules", "triage.json"))],
              "backend": [ok(work("backend", "artifact.json"))] * 4,
              "frontend": [ok(work("frontend", "artifact.json"))] * 4}
    writes = {"rules": {"triage.json": TRIAGE_JSON}, "backend": {"artifact.json": "{}"}, "frontend": {"artifact.json": "{}"}}
    wf_dir = repo / ".factory" / "config" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    (wf_dir / "chore.yaml").write_text(
        "name: chore\ntype: chore\nsink: pull_request\npolicy: {write: true, deny_paths: []}\n"
        "stages:\n"
        "  - id: build\n"
        "    tasks:\n"
        "      - {id: backend, skill: implement, scope: [\"services/api/**\"], out: artifact.json}\n"
        "      - {id: frontend, skill: implement, scope: [\"web/**\"], out: artifact.json}\n"
        "    gate: [{check: scope-diff}]\n"
        "    on_fail: {goto: build, max: 2, route: owning-tracks}\n")
    eng, worker = engine(script, writes)
    _plant_in_task_worktree(worker, "backend", "web/rogue.tsx", "outside backend's scope")
    eng.run(["bump-q1w2e"])
    run = state.read_run(run_dir)
    # The failure was the backend's: it is routed to backend, and the loop is counted on the edge.
    # G6: an owning-tracks edge counts the owner's own loop (build->build:backend), not the edge-wide key.
    assert run.loops.get("build->build:backend", 0) >= 1, "the failed scope-diff gate was not routed back"
    assert not (run.worktree / "web" / "rogue.tsx").exists(), "the bad file is not on the run branch"
    # The owner rule: only the failing task starts again. The frontend passed its gate, so it must not rerun.
    starts = [c.task_id for c in worker.started]
    assert starts.count("backend") > starts.count("frontend"), f"the backend failed and reruns; the frontend must not: {starts}"


def test_a_failed_test_with_a_classname_is_owned_by_the_track_whose_scope_holds_its_test_file(new_run, engine, repo):
    """G1 end to end: a stage-level test failure names its JUnit classname. The python profile maps it to a test file, and
    the track whose scope holds that file owns the failure. A test the map cannot place falls back to the whole stage."""
    from types import SimpleNamespace
    from factory_engine.gates import GateResult
    run_dir = new_run()
    eng, _worker = engine({"rules": []}, {})
    stage = SimpleNamespace(id="build", on_fail=None)
    run = state.read_run(run_dir)
    failed = GateResult(passed=False, gate="cmd", code="gate.exit_code", output_tail="",
                        details={"classnames": {"test_total": "tests.backend.test_api"}})
    # tracks: backend owns tests/backend/**, frontend owns web/**
    specs = [SimpleNamespace(id="backend", scope=["tests/backend/**"]), SimpleNamespace(id="frontend", scope=["web/**"])]
    eng._specs = lambda *a, **k: specs
    owners = eng._owning_tasks(run, run_dir, None, stage, "", failed)
    assert owners == ["backend"], owners
