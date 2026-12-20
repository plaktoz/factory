"""E14, the wiring (feature-openspec.md section 4B.4): a failed scope-diff gate on an edge with `route: owning-tracks` routes
the failure to the task that owns it. Shaped exactly like the proven failed-gate test in test_engine.py: one run, the
violation planted in the task worktree, and assertions on the loop counter and the run branch."""

import json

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


def test_a_failed_test_in_verify_reruns_every_track_of_the_stage_it_goes_back_to(new_run, engine, repo):
    """An edge with no `route` sends a failed test to every task of the stage it goes back to, even when its JUnit
    classname maps into one track's scope: G1 routes by owner only on `route: owning-tracks` (decision `g1-wired`).
    Both tracks rerun; neither keeps its work."""
    from factory_engine import gates
    run_dir = new_run()
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    junit = ('<testsuite tests="1" failures="1"><testcase classname="tests.backend.test_api" name="test_total">'
             '<failure message="boom"/></testcase></testsuite>')
    script = {"rules": [ok(work("rules", "triage.json"))],
              "backend": [ok(work("backend", "artifact.json"))] * 2,
              "frontend": [ok(work("frontend", "artifact.json"))] * 2,
              "check": [ok(work("check", "check.junit.xml"))] * 2}
    writes = {"rules": {"triage.json": TRIAGE_JSON}, "backend": {"artifact.json": "{}"},
              "frontend": {"artifact.json": "{}"}, "check": {"check.junit.xml": junit}}
    wf_dir = repo / ".factory" / "config" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    (wf_dir / "chore.yaml").write_text(
        "name: chore\ntype: chore\nsink: pull_request\npolicy: {write: true, deny_paths: []}\n"
        "stages:\n"
        "  - id: build\n"
        "    tasks:\n"
        "      - {id: backend, skill: implement, scope: [\"tests/backend/**\"], out: artifact.json}\n"
        "      - {id: frontend, skill: implement, scope: [\"web/**\"], out: artifact.json}\n"
        "  - id: verify\n"
        "    needs: [build]\n"
        "    tasks:\n"
        "      - {id: check, skill: implement, scope: [\"**\"], out: check.junit.xml}\n"
        "    gate: [{cmd: [run-tests]}]\n"
        "    on_fail: {goto: build, max: 2}\n")
    eng, worker = engine(script, writes)
    calls = []

    def fails_once(argv, ctx):
        calls.append(argv)
        return (1, "1 failed") if len(calls) == 1 else (0, "ok")

    with gates.use_command_runner(fails_once):
        eng.run(["bump-q1w2e"])
    starts = [c.task_id for c in worker.started]
    assert starts.count("backend") == 2 and starts.count("frontend") == 2, starts
    assert state.read_run(run_dir).loops.get("verify->build", 0) == 1
    # Both tracks got the feedback record. Its failed test comes from the JUnit report (the command printed only
    # "1 failed"), the report whose classname maps into backend's scope: with no `route` it went to the whole stage.
    for track in ("backend", "frontend"):
        records = list((run_dir / "tasks" / track / "feedback").glob("*-verify-to-build.json"))
        assert len(records) == 1, (track, records)
        assert json.loads(records[0].read_text())["failed_tests"] == ["test_total"], track
