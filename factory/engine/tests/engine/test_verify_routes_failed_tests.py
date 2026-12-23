"""A failed test in verify goes back through the stage's on_fail (decision D2, `2026-11-14-cmd-task-non-zero-exit-is-a-
check-failure`), and on a `route: owning-tracks` edge only to the track that owns it (G1, issue #396, decision
`g1-wired`). The verify task is the `test-python` cmd task the python profile builds. It is scripted as pytest ends: exit
1, with a JUnit file that names the failed test and its classname."""

import json
import os
import stat

import pytest

from factory_engine import state
from factory_engine.adapters.worker.base import AttemptResult
from factory_engine.adapters.worker.fake import ok, timeout

from engine_helpers import TRIAGE_JSON


@pytest.fixture(autouse=True)
def formatters(tmp_path, monkeypatch):
    """The implement stage formats the worker's files with each profile's formatter (module 17A). A stub `ruff` and
    `npx` that do nothing stand in for the real ones."""
    bins = tmp_path / "bin"
    bins.mkdir()
    for name in ("ruff", "npx"):
        p = bins / name
        p.write_text("#!/bin/sh\nexit 0\n")
        p.chmod(p.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{bins}{os.pathsep}{os.environ['PATH']}")


def junit(classname: str, *, failing: bool, name: str = "test_total") -> str:
    body = '<failure message="boom"/>' if failing else ""
    return (f'<testsuite tests="1" failures="{int(failing)}"><testcase classname="{classname}" name="{name}">'
            f"{body}</testcase></testsuite>")


def pytest_exit_1() -> AttemptResult:
    """What CommandAdapter.wait returns when pytest exits 1 for a failed test: no artifact and no error kind."""
    return AttemptResult("failed", 1, None, None, None, [], None)


def _script_tracks(worker, files_by_task: dict, junits: dict[str, list[str | None]]):
    """Each implementing task writes its product files into its worktree on every start. Each verify task in `junits`
    writes its next JUnit file into its task folder on each start, so attempt 1 can fail and attempt 2 pass. A None
    writes no file, as pytest does when it never ran."""
    real_start = worker.start
    runs = {task: 0 for task in junits}

    def start(ctx, conf, log):
        for rel, text in files_by_task.get(ctx.task_id, {}).items():
            (ctx.worktree / rel).parent.mkdir(parents=True, exist_ok=True)
            (ctx.worktree / rel).write_text(text)
        if ctx.task_id in junits:
            text = junits[ctx.task_id][runs[ctx.task_id]]
            if text is not None:
                (ctx.task_dir / "test.junit.xml").write_text(text)
            runs[ctx.task_id] += 1
        return real_start(ctx, conf, log)

    worker.start = start


def _workflow(tasks: str, route: str) -> str:
    return ("name: chore\ntype: chore\nsink: pull_request\npolicy: {write: true, deny_paths: []}\n"
            "defaults: {retries: 0, timeout_minutes: 5, checkpoint_every_minutes: 10, max_restarts: 0}\n"
            "stages:\n"
            "  - id: implement\n"
            f"    tasks:\n{tasks}"
            "  - id: verify\n"
            "    needs: [implement]\n"
            "    tasks_from: languages\n"
            "    gate: [{schema: test-report}]\n"
            f"    on_fail: {{goto: implement, max: 2{route}}}\n")


def _run(new_run, engine, *, tasks: dict, workflow: str, junits: list[str] | dict[str, list[str]],
         second=None):
    """Runs implement (each task in `tasks` writes its files) then verify. Each verify task fails its first attempt as
    pytest does (exit 1) and passes its second, or ends as `second` when given. A list in `junits` is the JUnit files
    of `test-python`."""
    run_dir, eng, worker = _engine_for(new_run, engine, tasks=tasks, workflow=workflow, junits=junits, second=second)
    eng.run(["bump-q1w2e"])
    return run_dir, worker


def _engine_for(new_run, engine, *, tasks: dict, workflow: str, junits: list[str] | dict[str, list[str]],
                second=None):
    run_dir = new_run()
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    junits = junits if isinstance(junits, dict) else {"test-python": junits}
    script = {"rules": [ok(work("rules", "triage.json"))],
              **{t: [pytest_exit_1(), second or ok(work(t, "test.junit.xml"))] for t in junits}}
    writes = {"rules": {"triage.json": TRIAGE_JSON}}
    for task in tasks:
        script[task] = [ok(work(task, "artifact.json"))] * 2
        writes[task] = {"artifact.json": "{}"}
    eng, worker = engine(script, writes)
    _script_tracks(worker, tasks, junits)
    wf_dir = eng.repo / ".factory" / "config" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    (wf_dir / "chore.yaml").write_text(workflow)
    return run_dir, eng, worker


def _records(run_dir, task):
    return [json.loads(p.read_text()) for p in (run_dir / "tasks" / task / "feedback").glob("*-verify-to-implement.json")]


def _starts(worker, task):
    return [c.task_id for c in worker.started].count(task)


PYPROJECT = {"pyproject.toml": "[project]\nname = 'p'\n"}


def test_a_failed_test_in_verify_routes_back_through_on_fail_and_does_not_block(new_run, engine):
    """(a) D2: pytest's exit 1 is a check failure, not a worker error. On a plain on_fail edge the run goes back to
    implement as loop 1, with the failed test in the feedback record, and the second verify passes."""
    tasks = {"change": {**PYPROJECT, "services/api.py": "x = 2\n"}}
    run_dir, worker = _run(new_run, engine, tasks=tasks, junits=[junit("tests.test_api", failing=True),
                                                                 junit("tests.test_api", failing=False)],
                           workflow=_workflow("      - {id: change, skill: implement, scope: [\"**\"], out: artifact.json}\n", ""))
    run = state.read_run(run_dir)
    assert run.status != "blocked", run.attention and run.attention.summary
    assert run.loops.get("verify->implement") == 1, run.loops
    assert _starts(worker, "change") == 2 and _starts(worker, "test-python") == 2
    [record] = _records(run_dir, "change")
    assert record["failed_tests"] == ["test_total"] and record["exit_code"] == 1, record


TWO_TRACKS = ("      - {id: backend, skill: implement, scope: [\"tests/backend/**\", \"services/**\", \"pyproject.toml\"],"
              " out: artifact.json}\n"
              "      - {id: frontend, skill: implement, scope: [\"web/**\"], out: artifact.json}\n")
TRACK_FILES = {"backend": {**PYPROJECT, "services/api.py": "x = 2\n", "tests/backend/test_api.py": "def test_total(): pass\n"},
               "frontend": {"web/app.py": "y = 1\n"}}
OWNING = ", route: owning-tracks"


def test_on_an_owning_tracks_edge_a_failed_test_reruns_only_the_track_that_owns_its_file(new_run, engine):
    """(b) G1: `tests.backend.test_api` is `tests/backend/test_api.py` by the python profile's rule, which backend's
    scope holds. Only backend reruns and gets the feedback record; frontend keeps its work; the loop is backend's own."""
    run_dir, worker = _run(new_run, engine, tasks=TRACK_FILES, workflow=_workflow(TWO_TRACKS, OWNING),
                           junits=[junit("tests.backend.test_api", failing=True),
                                   junit("tests.backend.test_api", failing=False)])
    run = state.read_run(run_dir)
    assert run.status != "blocked", run.attention and run.attention.summary
    assert run.loops == {"verify->implement:backend": 1}, run.loops
    assert (_starts(worker, "backend"), _starts(worker, "frontend")) == (2, 1)
    assert [r["failed_tests"] for r in _records(run_dir, "backend")] == [["test_total"]]
    assert _records(run_dir, "frontend") == []
    assert (run.worktree / "web" / "app.py").read_text() == "y = 1\n", "frontend's joined work stays on the run branch"
    assert state.read_run(run_dir).stages[-1].status == "done"


def test_a_failed_test_whose_file_no_track_owns_blocks_for_the_owner_and_counts_no_loop(new_run, engine):
    """(c) G4 row 6: `tests.e2e.test_flow` is `tests/e2e/test_flow.py`, in no track's scope, so no track can fix it. The
    run blocks for the owner with the file named, and no loop is counted and no track reruns."""
    run_dir, worker = _run(new_run, engine, tasks=TRACK_FILES, workflow=_workflow(TWO_TRACKS, OWNING),
                           junits=[junit("tests.e2e.test_flow", failing=True)])
    run = state.read_run(run_dir)
    assert run.status == "blocked"
    assert "tests/e2e/test_flow.py" in run.attention.summary, run.attention.summary
    assert run.loops == {}, run.loops
    assert (_starts(worker, "backend"), _starts(worker, "frontend")) == (1, 1)


def test_the_shipped_feature_verify_routes_a_failed_test_to_its_owning_track_only(new_run, engine):
    """(d) The shipped feature.yaml, cut to implement and verify: its verify edge has `route: owning-tracks`, so (b)
    holds with real tracks from an approved plan and their runbooks."""
    from test_verify_languages import _feature_request, _shipped_feature_implement_and_verify
    run_dir = new_run(_feature_request())
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    script = {"rules": [ok(work("rules", "triage.json"))],
              "backend": [ok(work("backend", "artifact.json"))] * 2, "frontend": [ok(work("frontend", "artifact.json"))],
              "test-python": [pytest_exit_1(), ok(work("test-python", "test.junit.xml"))]}
    writes = {"rules": {"triage.json": TRIAGE_JSON}, "backend": {"artifact.json": "{}"}, "frontend": {"artifact.json": "{}"}}
    eng, worker = engine(script, writes)
    _script_tracks(worker, TRACK_FILES, {"test-python": [junit("tests.backend.test_api", failing=True),
                                                         junit("tests.backend.test_api", failing=False)]})
    config = eng.repo / ".factory" / "config"
    (config / "workflows").mkdir(parents=True)
    (config / "workflows" / "chore.yaml").write_text(_shipped_feature_implement_and_verify())
    (config / "runbooks").mkdir()
    (config / "runbooks" / "backend.yaml").write_text(
        'description: "Server work."\nskill: implement\nscope: ["tests/backend/**", "services/**", "pyproject.toml"]\n')
    (config / "runbooks" / "frontend.yaml").write_text('description: "Web work."\nskill: implement\nscope: ["web/**"]\n')
    eng.tick("bump-q1w2e")   # triage only: the run worktree now exists, and the approved plan goes in it (E4)
    plan = state.read_run(run_dir).worktree / "openspec" / "changes" / "add-csv-export" / "tasks.md"
    plan.parent.mkdir(parents=True)
    plan.write_text("## 1. API (runbook: backend)\n- [ ] 1.1 Total (scenario: CSV flag)\n\n"
                    "## 2. Page (runbook: frontend)\n- [ ] 2.1 Page (scenario: CSV flag)\n")
    eng.run(["bump-q1w2e"])
    run = state.read_run(run_dir)
    assert run.status != "blocked", run.attention and run.attention.summary
    assert run.loops == {"verify->implement:backend": 1}, run.loops
    assert (_starts(worker, "backend"), _starts(worker, "frontend")) == (2, 1)
    assert len(_records(run_dir, "backend")) == 1 and _records(run_dir, "frontend") == []


def test_by_language_a_failed_test_goes_to_the_one_track_that_changed_its_language(new_run, engine):
    """G1, step 1: only backend changed Python (frontend changed an HTML page), so backend owns the failed Python test,
    though its test file `tests/e2e/test_flow.py` is in no scope; step 2 alone would block, as (c) does."""
    tasks = {"backend": TRACK_FILES["backend"], "frontend": {"web/index.html": "<p>hi</p>\n"}}
    run_dir, worker = _run(new_run, engine, tasks=tasks, workflow=_workflow(TWO_TRACKS, OWNING),
                           junits=[junit("tests.e2e.test_flow", failing=True), junit("tests.e2e.test_flow", failing=False)])
    run = state.read_run(run_dir)
    assert run.status != "blocked", run.attention and run.attention.summary
    assert run.loops == {"verify->implement:backend": 1}, run.loops
    assert (_starts(worker, "backend"), _starts(worker, "frontend")) == (2, 1)


PY_AND_TS_TRACKS = ("      - {id: backend, skill: implement, scope: [\"services/**\", \"pyproject.toml\"], out: artifact.json}\n"
                    "      - {id: frontend, skill: implement, scope: [\"web/**\", \"package.json\"], out: artifact.json}\n")
PY_AND_TS_FILES = {"backend": {**PYPROJECT, "services/api.py": "x = 2\n"},
                   "frontend": {"package.json": "{}", "web/app.ts": "export const a = 1;\n"}}


def _two_languages_fail(new_run, engine, route: str):
    """backend changed Python and frontend TypeScript, so verify gets `test-python` and `test-typescript`. Both fail
    their first attempt, each with its own failed test, and pass their second."""
    junits = {"test-python": [junit("tests.test_api", failing=True, name="test_api"),
                              junit("tests.test_api", failing=False, name="test_api")],
              "test-typescript": [junit("web.app", failing=True, name="test_app"),
                                  junit("web.app", failing=False, name="test_app")]}
    return _run(new_run, engine, tasks=PY_AND_TS_FILES, workflow=_workflow(PY_AND_TS_TRACKS, route), junits=junits)


def test_two_failed_language_tasks_on_an_owning_tracks_edge_rerun_both_owning_tracks(new_run, engine):
    """G1 with two failed verify tasks: test-python's failure is backend's and test-typescript's is frontend's (by
    language). Both tracks rerun, and each gets a record naming every failed test. Two owners count the edge's loop
    (G6)."""
    run_dir, worker = _two_languages_fail(new_run, engine, OWNING)
    run = state.read_run(run_dir)
    assert run.status != "blocked", run.attention and run.attention.summary
    assert run.loops == {"verify->implement": 1}, run.loops
    assert (_starts(worker, "backend"), _starts(worker, "frontend")) == (2, 2)
    for track in ("backend", "frontend"):
        [record] = _records(run_dir, track)
        assert sorted(record["failed_tests"]) == ["test_api", "test_app"], record
        assert "test-python" in record["output_tail"] and "test-typescript" in record["output_tail"], record


def test_at_concurrency_1_a_pending_verify_task_still_runs_after_the_first_fails_and_both_route_in_one_loop(
        new_run, engine, cfg):
    """#413: with one slot, test-python fails before test-typescript has started. The stage routes through on_fail,
    so test-typescript still runs, and both failures go back in one loop: each track reruns once and each record
    names both failed tests."""
    cfg.repo["concurrency"] = 1
    run_dir, worker = _two_languages_fail(new_run, engine, OWNING)
    run = state.read_run(run_dir)
    assert run.status != "blocked", run.attention and run.attention.summary
    assert run.loops == {"verify->implement": 1}, run.loops
    assert [_starts(worker, t) for t in ("backend", "frontend", "test-python", "test-typescript")] == [2, 2, 2, 2]
    for track in ("backend", "frontend"):
        [record] = _records(run_dir, track)
        assert sorted(record["failed_tests"]) == ["test_api", "test_app"], record


def test_two_failed_language_tasks_on_a_plain_edge_give_every_task_one_record_of_every_failed_test(new_run, engine):
    run_dir, worker = _two_languages_fail(new_run, engine, "")
    run = state.read_run(run_dir)
    assert run.status != "blocked", run.attention and run.attention.summary
    assert run.loops == {"verify->implement": 1}, run.loops
    for track in ("backend", "frontend"):
        [record] = _records(run_dir, track)
        assert sorted(record["failed_tests"]) == ["test_api", "test_app"], record


def test_a_timeout_in_the_next_loop_does_not_reuse_the_last_loops_check_failure(new_run, engine):
    """Loop 1's test-python exits 1 and loop 2's times out. `usage.start_attempt` numbers loop 2's attempt past loop 1's,
    so loop 1's `task_gate_failed` event does not match it: the timeout is a worker error, the run blocks for a person and
    no second loop is counted."""
    tasks = {"change": {**PYPROJECT, "services/api.py": "x = 2\n"}}
    run_dir, worker = _run(new_run, engine, tasks=tasks, second=timeout(),
                           junits=[junit("tests.test_api", failing=True), junit("tests.test_api", failing=True)],
                           workflow=_workflow("      - {id: change, skill: implement, scope: [\"**\"], out: artifact.json}\n", ""))
    run = state.read_run(run_dir)
    assert run.status == "blocked", run.status
    assert run.loops.get("verify->implement") == 1, run.loops
    assert _starts(worker, "change") == 2 and _starts(worker, "test-python") == 2
    assert len(_records(run_dir, "change")) == 1


def test_a_test_task_that_exits_non_zero_with_no_junit_file_blocks_for_a_person(new_run, engine):
    """test-python exits 1 and writes no JUnit file: pytest is missing, collection crashed or srt denied it. No test ran,
    so it is an environment fault, not a check failure (D2), and rerunning implement cannot fix it. The run blocks for a
    person and counts no loop."""
    tasks = {"change": {**PYPROJECT, "services/api.py": "x = 2\n"}}
    run_dir, worker = _run(new_run, engine, tasks=tasks, junits=[None, None],
                           workflow=_workflow("      - {id: change, skill: implement, scope: [\"**\"], out: artifact.json}\n", ""))
    run = state.read_run(run_dir)
    assert run.status == "blocked", run.status
    assert run.loops == {}, run.loops
    assert _starts(worker, "change") == 1 and _starts(worker, "test-python") == 1
    assert _records(run_dir, "change") == []


def test_a_missing_junit_file_in_the_next_loop_is_not_hidden_by_the_last_loops_file(new_run, engine):
    """Loop 1's test-python fails a test, and loop 2's exits 1 with no JUnit file. Loop 1's file is gone before loop 2
    starts, so loop 2 is an environment fault: the run blocks for a person and counts no second loop."""
    tasks = {"change": {**PYPROJECT, "services/api.py": "x = 2\n"}}
    run_dir, worker = _run(new_run, engine, tasks=tasks, second=pytest_exit_1(),
                           junits=[junit("tests.test_api", failing=True), None],
                           workflow=_workflow("      - {id: change, skill: implement, scope: [\"**\"], out: artifact.json}\n", ""))
    run = state.read_run(run_dir)
    assert run.status == "blocked", run.status
    assert run.loops.get("verify->implement") == 1, run.loops
    assert _starts(worker, "change") == 2 and _starts(worker, "test-python") == 2


THREE_TRACKS = TWO_TRACKS + "      - {id: docs, skill: implement, scope: [\"docs/**\"], out: artifact.json}\n"
THREE_TRACK_FILES = {**TRACK_FILES, "docs": {"docs/guide.md": "hi\n"}}


@pytest.mark.parametrize("crash_after", ["frontend", "docs", "branches"])
def test_a_crash_inside_the_owner_reset_converges_on_the_next_run(new_run, engine, monkeypatch, crash_after):
    """#414: the engine dies inside the owner reset, after the kept track `crash_after` is recorded with no branch:
    between the two kept tracks' writes, or between the writes and the branch deletion; `branches` dies after the
    deletion and before run.json is written, so the next reset finds the owner's branch already gone. run.json still has the run at
    verify, so the next run routes the failure again and does the whole reset: only backend reruns, the kept tracks
    keep their joined work and are not joined again from a deleted branch, and one loop is counted."""
    from factory_engine import state as state_mod
    real_write, crashed = state_mod.write_task, []

    def write_then_die(run_dir, task, *, lock):
        real_write(run_dir, task, lock=lock)
        if task.task_id == crash_after and task.status == "done" and task.worktree is None and not crashed:
            crashed.append(task.task_id)
            raise RuntimeError("engine died")

    run_dir, eng, worker = _engine_for(new_run, engine, tasks=THREE_TRACK_FILES, workflow=_workflow(THREE_TRACKS, OWNING),
                                       junits=[junit("tests.backend.test_api", failing=True),
                                               junit("tests.backend.test_api", failing=False)])
    from factory_engine import gitops as gitops_mod
    real_delete = gitops_mod.delete_chained_branches

    def delete_then_die(*a, **kw):
        out = real_delete(*a, **kw)
        if not crashed:
            crashed.append("branches")
            raise RuntimeError("engine died")
        return out

    if crash_after == "branches":
        monkeypatch.setattr(gitops_mod, "delete_chained_branches", delete_then_die)
    else:
        monkeypatch.setattr(state_mod, "write_task", write_then_die)
    with pytest.raises(RuntimeError, match="engine died"):
        eng.run(["bump-q1w2e"])
    monkeypatch.setattr(state_mod, "write_task", real_write)
    monkeypatch.setattr(gitops_mod, "delete_chained_branches", real_delete)
    assert crashed == [crash_after]
    eng.run(["bump-q1w2e"])
    run = state.read_run(run_dir)
    assert run.status != "blocked", run.attention and run.attention.summary
    assert run.loops == {"verify->implement:backend": 1}, run.loops
    assert [_starts(worker, t) for t in ("backend", "frontend", "docs")] == [2, 1, 1]
    assert len(_records(run_dir, "backend")) == 1 and _records(run_dir, "frontend") == []
    assert (run.worktree / "web" / "app.py").read_text() == "y = 1\n"
    assert (run.worktree / "docs" / "guide.md").read_text() == "hi\n"
    assert run.stages[-1].status == "done"
