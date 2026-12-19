"""Issue #353 (E15): a failure routed to one track on an owning-tracks edge also resets every track that needs it,
through the chain of `needs`, because each starts from its dependency's branch. A track with no `needs` on the owner
keeps its work."""

from factory_engine import gitops, state
from factory_engine.adapters.worker.fake import ok

from engine_helpers import TRIAGE_JSON


def _plant_once(worker, task_id, rel, text):
    """The task's first attempt writes a file outside its scope, so its scope-diff gate fails once; reruns are clean."""
    real_start = worker.start
    seen = []

    def start(ctx, conf, log):
        if ctx.task_id == task_id and not seen:
            seen.append(1)
            (ctx.worktree / rel).parent.mkdir(parents=True, exist_ok=True)
            (ctx.worktree / rel).write_text(text)
        return real_start(ctx, conf, log)

    worker.start = start


def _run(new_run, engine, repo, tasks_yaml, ids, before=None):
    run_dir = new_run()
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    script = {"rules": [ok(work("rules", "triage.json"))], **{t: [ok(work(t, "artifact.json"))] * 4 for t in ids}}
    writes = {"rules": {"triage.json": TRIAGE_JSON}, **{t: {"artifact.json": "{}"} for t in ids}}
    wf_dir = repo / ".factory" / "config" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    (wf_dir / "chore.yaml").write_text(
        "name: chore\ntype: chore\nsink: pull_request\npolicy: {write: true, deny_paths: []}\n"
        "stages:\n  - id: build\n    tasks:\n" + tasks_yaml +
        "    gate: [{check: scope-diff}]\n"
        "    on_fail: {goto: build, max: 2, route: owning-tracks}\n")
    eng, worker = engine(script, writes)
    if before is not None:
        before(worker)
    _plant_once(worker, "contract", "services/rogue.py", "outside contract's scope, inside another track's")
    reset_calls = []
    real_reset = eng._reset_owners

    def spy(run, run_dir_, wf, stage_id, owners):
        before = {t: (run_dir_ / "tasks" / t / "task.json").is_file() for t in ids}
        real_reset(run, run_dir_, wf, stage_id, owners)
        after = {t: (run_dir_ / "tasks" / t / "task.json").is_file() for t in ids}
        reset_calls.append((owners, before, after))

    eng._reset_owners = spy
    eng.run(["bump-q1w2e"])
    return run_dir, worker, reset_calls


def test_a_track_that_needs_the_routed_owner_reruns_with_it_from_the_owners_new_branch(new_run, engine, repo):
    tasks = ('      - {id: contract, skill: implement, scope: ["api/**"], out: artifact.json}\n'
             '      - {id: backend, skill: implement, scope: ["services/**"], needs: [contract], out: artifact.json}\n')
    seen_by_backend = []

    def watch(worker):
        """contract writes its attempt number into api/version.txt; backend records what its worktree holds."""
        real_start = worker.start
        attempts = []

        def start(ctx, conf, log):
            if ctx.task_id == "contract":
                attempts.append(1)
                (ctx.worktree / "api").mkdir(exist_ok=True)
                (ctx.worktree / "api" / "version.txt").write_text(f"contract attempt {len(attempts)}\n")
            if ctx.task_id == "backend":
                v = ctx.worktree / "api" / "version.txt"
                seen_by_backend.append(v.read_text().strip() if v.is_file() else None)
            return real_start(ctx, conf, log)
        worker.start = start

    run_dir, worker, resets = _run(new_run, engine, repo, tasks, ["contract", "backend"], before=watch)
    assert seen_by_backend == ["contract attempt 1", "contract attempt 2"], seen_by_backend
    assert resets and resets[0][0] == ["contract"]
    _, before, after = resets[0]
    assert before == {"contract": True, "backend": True} and after == {"contract": False, "backend": False}
    starts = [c.task_id for c in worker.started]
    assert starts.count("contract") == 2 and starts.count("backend") == 2, starts
    assert starts[-2:] == ["contract", "backend"], "backend reruns after its dependency, in the plan's order"
    assert state.read_run(run_dir).status != "blocked"


def test_a_track_with_no_needs_on_the_owner_keeps_its_work(new_run, engine, repo):
    tasks = ('      - {id: contract, skill: implement, scope: ["api/**"], out: artifact.json}\n'
             '      - {id: docs, skill: implement, scope: ["services/**"], out: artifact.json}\n')
    run_dir, worker, resets = _run(new_run, engine, repo, tasks, ["contract", "docs"])
    _, before, after = resets[0]
    assert after == {"contract": False, "docs": True}
    starts = [c.task_id for c in worker.started]
    assert starts.count("contract") == 2 and starts.count("docs") == 1, starts


def test_a_chain_of_needs_reruns_every_track_after_the_owner_in_the_plans_order(new_run, engine, repo):
    tasks = ('      - {id: contract, skill: implement, scope: ["api/**"], out: artifact.json}\n'
             '      - {id: backend, skill: implement, scope: ["services/**"], needs: [contract], out: artifact.json}\n'
             '      - {id: client, skill: implement, scope: ["clients/**"], needs: [backend], out: artifact.json}\n')
    run_dir, worker, resets = _run(new_run, engine, repo, tasks, ["contract", "backend", "client"])
    _, before, after = resets[0]
    assert after == {"contract": False, "backend": False, "client": False}
    starts = [c.task_id for c in worker.started]
    assert starts[-3:] == ["contract", "backend", "client"], starts
