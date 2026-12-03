"""G4 (feature-openspec.md section 6, gap G4): a failure that names a file no track owns blocks the run for the owner,
with the file named. It is never routed back to a stage. Shaped like test_owning_route.py: a scope-diff violation is
planted in a task worktree, here in a path no task's scope covers."""

from factory_engine import state
from factory_engine.adapters.worker.fake import ok

from engine_helpers import TRIAGE_JSON


def test_a_file_no_track_owns_blocks_the_run_and_names_the_file(new_run, engine, repo):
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
    # config/settings.py is in no task's scope, so no track can fix it.
    _plant_in_task_worktree(worker, "backend", "config/settings.py", "SECRET = 'x'\n")
    eng.run(["bump-q1w2e"])
    run = state.read_run(run_dir)
    assert run.status == "blocked", f"an unowned file must block the run, got {run.status!r}"
    assert not run.loops.get("build->build"), "an unowned file must not count a loop back to the stage"
    assert "config/settings.py" in (run.attention.summary or ""), "the block must name the unowned file"
    starts = [c.task_id for c in worker.started]
    assert starts.count("backend") == 1, f"no track reruns for a file it does not own: {starts}"
