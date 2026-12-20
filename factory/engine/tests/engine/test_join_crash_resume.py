"""#431: the engine dies after a stage's join committed on the run branch: in the stage's gates, just before
`housekeeping.cleanup_after_join`, or just after it. The next run must not block: it joins again to the same end state,
or finds the stage done, and goes on."""

import pytest

from factory_engine import gates, gitops, housekeeping, state
from factory_engine.types import GateResult

from engine_helpers import chore_script


def _chore(new_run, engine, change_attempts: int = 1):
    """A chore run whose `change` task writes services/api.py on each start, so its join makes a real commit."""
    run_dir = new_run()
    work = run_dir / "tasks" / "change" / "work" / "change.json"
    from factory_engine.adapters.worker.fake import ok
    script, writes = chore_script(run_dir, change=[ok(work)] * change_attempts)
    eng, worker = engine(script, writes)
    real_start = worker.start

    def start(ctx, conf, log):
        if ctx.task_id == "change":
            (ctx.worktree / "services" / "api.py").write_text("x = 2\n")
        return real_start(ctx, conf, log)

    worker.start = start
    return run_dir, eng, worker


def _die_once(monkeypatch, module, name, *, after: bool):
    """The first call in the implement stage dies. Triage runs its gates too, so its calls pass through."""
    real, crashed = getattr(module, name), []

    def die(*args, **kwargs):
        ctx = args[1] if len(args) > 1 else None
        if crashed or getattr(ctx, "stage", "implement") != "implement":
            return real(*args, **kwargs)
        crashed.append(name)
        if after:
            real(*args, **kwargs)
        raise RuntimeError("engine died")

    monkeypatch.setattr(module, name, die)
    return crashed


def _joins(run):
    return [c.task_id for c in gitops.join_commits(run.worktree, "HEAD")]


@pytest.mark.parametrize("point", ["gates", "before cleanup", "after cleanup"])
def test_a_crash_after_the_join_converges_on_the_next_run(new_run, engine, prs, monkeypatch, point):
    run_dir, eng, worker = _chore(new_run, engine)
    module, name = (gates, "run_gates") if point == "gates" else (housekeeping, "cleanup_after_join")
    crashed = _die_once(monkeypatch, module, name, after=point == "after cleanup")
    with pytest.raises(RuntimeError, match="engine died"):
        eng.run(["bump-q1w2e"])
    assert crashed == [name]
    assert _joins(state.read_run(run_dir)) == ["change"]

    result = eng.run(["bump-q1w2e"])
    run = state.read_run(run_dir)
    assert run.status != "blocked", run.attention and run.attention.summary
    assert result.runs == {"bump-q1w2e": "awaiting_approval"}
    assert [s.status for s in run.stages] == ["done", "done", "done"]
    assert [c.task_id for c in worker.started].count("change") == 1
    assert _joins(run) == ["change"]
    assert (run.worktree / "services" / "api.py").read_text() == "x = 2\n"
    # A crash between run.json's write and the cleanup leaves the task worktree to gc, which removes it once the run ends.
    left = [] if point != "before cleanup" else [run.worktree.parent / "bump-q1w2e--change"]
    assert gitops._worktrees_on(eng.repo, "bump-q1w2e--change") == left
    assert len(prs.prs) == 1


def test_a_gate_that_fails_after_a_crash_resets_the_run_branch_to_before_the_join(new_run, engine, repo, monkeypatch):
    """The resumed join finds its commit already made. The gate then fails, so the run branch goes back to the commit
    before that join, not to the commit the resumed engine started at, and the rework joins its new attempt once."""
    run_dir, eng, worker = _chore(new_run, engine, change_attempts=2)
    real_gates, calls = gates.run_gates, []

    def die_then_fail_then_pass(specs, ctx):
        if ctx.stage == "implement":
            calls.append(ctx.stage)
        if ctx.stage == "implement" and len(calls) == 1:
            raise RuntimeError("engine died")
        if ctx.stage == "implement" and len(calls) == 2:
            return [GateResult(passed=False, gate="lint-clean", code="gate.lint_failed", output_tail="E501",
                               details={})]
        return real_gates(specs, ctx)

    monkeypatch.setattr(gates, "run_gates", die_then_fail_then_pass)
    with pytest.raises(RuntimeError, match="engine died"):
        eng.run(["bump-q1w2e"])
    before = gitops.git(repo, "rev-parse", "main").stdout.strip()
    assert gitops.git(state.read_run(run_dir).worktree, "rev-parse", "HEAD~1").stdout.strip() == before

    eng.run(["bump-q1w2e"])
    run = state.read_run(run_dir)
    assert run.status != "blocked", run.attention and run.attention.summary
    assert run.loops == {"implement->implement": 1}, run.loops
    assert [c.task_id for c in worker.started].count("change") == 2
    assert _joins(run) == ["change"]
    assert gitops.git(run.worktree, "rev-parse", "HEAD~1").stdout.strip() == before
