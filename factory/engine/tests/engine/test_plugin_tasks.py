"""Issue #427: a plugin's cmd, script and Python tasks run through the engine with their plugin's folder and rules, a
plugin hook that fails is logged and changes nothing, and the run's summary names a plugin that is off and why.

The chore workflow is the base. A plugin inserts a stage after `implement`, so `verify` waits for it. Triage and the
chore's own tasks run on FakeWorkerAdapter. The tests marked `needs_srt` hand the plugin's work to the real
CommandAdapter under srt.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import time
from pathlib import Path

import pytest

from factory_engine import plugins, state
from factory_engine.adapters.worker import sandbox
from factory_engine.adapters.worker.base import AttemptResult
from factory_engine.adapters.worker.command import CommandAdapter
from factory_engine.adapters.worker.fake import FakeWorkerAdapter, ok
from factory_engine.engine import Engine

from engine_helpers import chore_script

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "workers"))
from process_gone import gone_within  # noqa: E402

needs_srt = pytest.mark.skipif(shutil.which("srt") is None or sandbox.node_version() is None
                               or sandbox.node_version()[:2] < (22, 12),
                               reason="srt 0.0.83 and Node 22.12+ are required (module 9)")
RUN_ID = "bump-q1w2e"


def plugin_yaml(tasks: str, *, hooks: str = "", on_fail: str = "") -> str:
    return ("name: extra\nversion: 0.1.0\napplies_to: [chore]\nos: [linux, macos]\ninsert:\n  after: implement\n"
            f"  stage:\n    id: extra\n    tasks:\n{tasks}{on_fail}{hooks}")


def add_plugin(repo: Path, text: str, files: dict[str, str] | None = None, *, enable: bool = True, cfg=None) -> Path:
    folder = plugins.plugin_dir(repo, "extra")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "plugin.yaml").write_text(text)
    for rel, body in (files or {}).items():
        (folder / rel).parent.mkdir(parents=True, exist_ok=True)
        (folder / rel).write_text(body)
    if enable:
        plugins.enable_plugin(repo, cfg, "extra")
    return folder


def events(run_dir: Path, kind: str) -> list[dict]:
    return [e.data for e in state.read_events(run_dir) if e.type == kind]


class Router:
    """Triage and the chore's own tasks go to the fake. Every task of the plugin's stage, and every hook, goes to the
    real CommandAdapter under srt."""

    name = "command"

    def __init__(self, fake: FakeWorkerAdapter, real: CommandAdapter, plugin_tasks: set[str]):
        self.fake, self.real, self.plugin_tasks = fake, real, plugin_tasks
        self.capabilities = real.capabilities

    def _real(self, task_id: str) -> bool:
        return task_id in self.plugin_tasks or task_id.startswith("hook-")

    def check(self, conf):
        return self.real.check(conf)

    def start(self, ctx, conf, log):
        return self.real.start(ctx, conf, log) if self._real(ctx.task_id) else self.fake.start(ctx, conf, log)

    def wait(self, handle, timeout_s):
        return self.real.wait(handle, timeout_s) if self._real(handle.task_id) else self.fake.wait(handle, timeout_s)

    def stop(self, handle):
        (self.real if self._real(handle.task_id) else self.fake).stop(handle)


def fake_engine(repo, cfg, tracker, prs, clock, script, writes) -> tuple[Engine, FakeWorkerAdapter]:
    worker = FakeWorkerAdapter(script, writes=writes)
    return Engine(repo, cfg, workers={"fake": worker}, command=worker, tracker=tracker, prs=prs, clock=clock), worker


def real_engine(repo, cfg, tracker, prs, clock, script, writes, plugin_tasks: set[str]) -> Engine:
    router = Router(FakeWorkerAdapter(script, writes=writes), CommandAdapter(dict(os.environ)), plugin_tasks)
    return Engine(repo, cfg, workers={"fake": router.fake}, command=router, tracker=tracker, prs=prs, clock=clock)


def test_a_plugin_task_gets_its_plugins_folder_and_a_workflow_task_gets_none(new_run, repo, cfg, tracker, prs, clock):
    folder = add_plugin(repo, plugin_yaml("      - {id: scan, run: {script: scripts/scan.py}, out: scan.json}\n"),
                        {"scripts/scan.py": "print(1)\n"}, cfg=cfg)
    run_dir = new_run()
    script, writes = chore_script(run_dir, scan=[ok(run_dir / "tasks" / "scan" / "work" / "scan.json")])
    writes["scan"] = {"scan.json": "{}"}
    eng, worker = fake_engine(repo, cfg, tracker, prs, clock, script, writes)
    eng.run([RUN_ID])
    dirs = {c.task_id: c.plugin_dir for c in worker.started}
    assert dirs["scan"] == folder
    assert dirs["change"] is None and dirs["check"] is None


@needs_srt
def test_a_plugin_cmd_task_runs_in_the_engine_and_a_non_zero_exit_routes_through_on_fail(new_run, repo, cfg, tracker,
                                                                                        prs, clock):
    """Criterion 1: the plugin's `cmd` runs under srt through the engine. Exit 3 is a check failure, as for any cmd
    task (D2), so the stage's on_fail sends the run back to implement; the second run exits 0 and the run delivers."""
    marker = "attempt.txt"
    cmd = json.dumps(["sh", "-c", f'n=$(cat "$FACTORY_TASK_DIR/{marker}" 2>/dev/null || echo 0); '
                                  f'echo $((n+1)) > "$FACTORY_TASK_DIR/{marker}"; '
                                  'if [ "$n" = 0 ]; then echo lint failed; exit 3; fi; '
                                  'echo ok > "$FACTORY_TASK_DIR/lint.txt"'])
    add_plugin(repo, plugin_yaml(f"      - {{id: lint, cmd: {cmd}, out: lint.txt}}\n",
                                 on_fail="    on_fail: {goto: implement, max: 2}\n"), cfg=cfg)
    run_dir = new_run()
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    script, writes = chore_script(run_dir, change=[ok(work("change", "change.json"))] * 2)
    eng = real_engine(repo, cfg, tracker, prs, clock, script, writes, {"lint"})
    result = eng.run([RUN_ID])
    assert result.runs == {RUN_ID: "awaiting_approval"}
    run = state.read_run(run_dir)
    assert run.loops.get("extra->implement") == 1, run.loops
    [failed] = [e for e in events(run_dir, "task_gate_failed") if e["task_id"] == "lint"]
    assert failed["exit_code"] == 3
    [record] = [json.loads(p.read_text()) for p in (run_dir / "tasks" / "change" / "feedback").glob("*.json")]
    assert record["exit_code"] == 3 and "lint failed" in record["output_tail"], record


@needs_srt
def test_a_plugin_script_runs_from_its_plugin_folder_and_writes_its_artifact(new_run, repo, cfg, tracker, prs, clock):
    folder = add_plugin(repo, plugin_yaml("      - {id: scan, run: {script: scripts/scan.py, args: [licenses.json]}, "
                                          "out: licenses.json}\n"),
                        {"scripts/scan.py": "import os, pathlib, sys\n"
                                            "here = pathlib.Path(__file__).resolve().parent.parent\n"
                                            "pathlib.Path(os.environ['FACTORY_TASK_DIR'], sys.argv[1]).write_text("
                                            "'{\"from\": \"%s\"}' % here)\n"
                                            "print('scanned', os.getcwd())\n"}, cfg=cfg)
    run_dir = new_run()
    script, writes = chore_script(run_dir)
    result = real_engine(repo, cfg, tracker, prs, clock, script, writes, {"scan"}).run([RUN_ID])
    assert result.runs == {RUN_ID: "awaiting_approval"}
    artifact = json.loads((run_dir / "tasks" / "scan" / "work" / "licenses.json").read_text())
    assert Path(artifact["from"]) == folder.resolve()
    log = (run_dir / "tasks" / "scan" / "worker.log").read_text()
    assert "scanned" in log and str(state.read_task(run_dir, "scan").worktree) in log


@needs_srt
def test_a_plugin_function_runs_from_its_plugin_folder_through_the_engine(new_run, repo, cfg, tracker, prs, clock):
    add_plugin(repo, plugin_yaml("      - {id: audit, run: {python: 'checks.audit:scan'}, out: audit.json}\n"),
               {"checks/__init__.py": "",
                "checks/audit.py": "import json, pathlib\n\ndef scan(ctx):\n"
                                   "    pathlib.Path(ctx['FACTORY_TASK_DIR'], 'audit.json').write_text('{}')\n"
                                   "    return {'status': 'passed', 'task': ctx['FACTORY_TASK_ID']}\n"}, cfg=cfg)
    run_dir = new_run()
    script, writes = chore_script(run_dir)
    result = real_engine(repo, cfg, tracker, prs, clock, script, writes, {"audit"}).run([RUN_ID])
    assert result.runs == {RUN_ID: "awaiting_approval"}
    assert '"task": "audit"' in (run_dir / "tasks" / "audit" / "worker.log").read_text()


def test_a_plugin_script_exit_1_routes_through_on_fail_and_exit_2_blocks_as_a_task_error(new_run, repo, cfg, tracker,
                                                                                        prs, clock):
    """Module 5's script contract: 1 is a check failure, so on_fail applies; 2 is a task error, retried up to
    `retries` (0 by default), after which the run blocks for a person."""
    add_plugin(repo, plugin_yaml("      - {id: scan, run: {script: scripts/scan.py}, out: scan.json}\n",
                                 on_fail="    on_fail: {goto: implement, max: 2}\n"),
               {"scripts/scan.py": "print(1)\n"}, cfg=cfg)
    run_dir = new_run()
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    exit_with = lambda code: AttemptResult("failed", code, None, None, None, [], None)  # noqa: E731
    script, writes = chore_script(run_dir, change=[ok(work("change", "change.json"))] * 2,
                                  scan=[exit_with(1), exit_with(2)])
    eng, _ = fake_engine(repo, cfg, tracker, prs, clock, script, writes)
    result = eng.run([RUN_ID])
    run = state.read_run(run_dir)
    assert run.loops.get("extra->implement") == 1, run.loops
    assert result.runs == {RUN_ID: "blocked"}
    assert [e["exit_code"] for e in events(run_dir, "task_gate_failed") if e["task_id"] == "scan"] == [1]


def test_an_unreadable_hash_file_puts_the_plugin_and_the_reason_in_the_run_summary(new_run, repo, cfg, tracker, prs,
                                                                                   clock):
    """Criterion 2: the plugin is enabled, then plugin-hashes.json is broken. The run goes on without the plugin's
    stage, and summary.md names the plugin and the file that could not be read."""
    add_plugin(repo, plugin_yaml("      - {id: scan, run: {script: scripts/scan.py}, out: scan.json}\n"),
               {"scripts/scan.py": "print(1)\n"}, cfg=cfg)
    (state.factory_home() / "plugin-hashes.json").write_text("{not json")
    run_dir = new_run()
    script, writes = chore_script(run_dir)
    eng, worker = fake_engine(repo, cfg, tracker, prs, clock, script, writes)
    assert eng.run([RUN_ID]).runs == {RUN_ID: "awaiting_approval"}
    assert "scan" not in [c.task_id for c in worker.started]
    text = (run_dir / "summary.md").read_text()
    section = text.split("## Plugins off\n", 1)[1]
    assert section.startswith("- extra: plugin extra is off: plugin-hashes.json cannot be read"), section


def test_a_plugin_changed_after_enable_is_named_in_the_summary_and_one_never_enabled_is_not(new_run, repo, cfg,
                                                                                             tracker, prs, clock):
    folder = add_plugin(repo, plugin_yaml("      - {id: scan, run: {script: scripts/scan.py}, out: scan.json}\n"),
                        {"scripts/scan.py": "print(1)\n"}, cfg=cfg)
    (folder / "scripts" / "scan.py").write_text("print(2)\n")
    other = plugins.plugin_dir(repo, "unused")
    other.mkdir(parents=True)
    (other / "plugin.yaml").write_text(plugin_yaml("      - {id: x, cmd: [echo, ok], out: x.txt}\n").replace("extra", "unused"))
    run_dir = new_run()
    script, writes = chore_script(run_dir)
    eng, _ = fake_engine(repo, cfg, tracker, prs, clock, script, writes)
    eng.run([RUN_ID])
    text = (run_dir / "summary.md").read_text()
    assert "- extra: plugin extra is off: scripts/scan.py changed after enable" in text
    assert "unused" not in text


def test_a_run_with_every_plugin_on_has_no_plugins_off_section(new_run, repo, cfg, tracker, prs, clock):
    run_dir = new_run()
    script, writes = chore_script(run_dir)
    eng, _ = fake_engine(repo, cfg, tracker, prs, clock, script, writes)
    eng.run([RUN_ID])
    assert "## Plugins off" not in (run_dir / "summary.md").read_text()
    assert events(run_dir, "plugin_off") == []


HOOK_PLUGIN = plugin_yaml("      - {id: lint, cmd: [echo, ok], out: lint.txt}\n",
                          hooks="hooks:\n  - on: [stage_done]\n    run: {script: hooks/notify.py}\n")


def _drive_with_hook(new_run, repo, cfg, tracker, prs, clock, hook_result: AttemptResult):
    add_plugin(repo, HOOK_PLUGIN, {"hooks/notify.py": "print(1)\n"}, cfg=cfg)
    run_dir = new_run()
    script, writes = chore_script(run_dir, lint=[ok(run_dir / "tasks" / "lint" / "work" / "lint.txt")])
    writes["lint"] = {"lint.txt": "ok"}
    worker = FakeWorkerAdapter(script, writes=writes)
    hook_ids: list[str] = []
    real_start = worker.start

    def start(ctx, conf, log):
        if ctx.task_id.startswith("hook-"):
            hook_ids.append(ctx.task_id)
            worker.script.setdefault(ctx.task_id, []).append(hook_result)
        return real_start(ctx, conf, log)

    worker.start = start
    eng = Engine(repo, cfg, workers={"fake": worker}, command=worker, tracker=tracker, prs=prs, clock=clock)
    return eng.run([RUN_ID]), run_dir, worker, hook_ids


def test_a_hook_that_exits_non_zero_is_an_event_and_the_run_goes_on_unchanged(new_run, repo, cfg, tracker, prs, clock):
    """Criterion 3: a stage_done hook that exits 1 after each of the three stages is logged as `hook_failed` each
    time, and the run reaches its merge review with the same stages and loops as with no hook."""
    result, run_dir, worker, hooks = _drive_with_hook(new_run, repo, cfg, tracker, prs, clock,
                                                      AttemptResult("failed", 1, None, None, None, [], None))
    assert result.runs == {RUN_ID: "awaiting_approval"}
    run = state.read_run(run_dir)
    assert [(s.id, s.status) for s in run.stages] == [("triage", "done"), ("implement", "done"), ("extra", "done"),
                                                      ("verify", "done")]
    assert run.loops == {} and run.attention is not None and run.attention.kind != "blocked"
    failed = events(run_dir, "hook_failed")
    stage_done = [e.seq for e in state.read_events(run_dir) if e.type == "stage_done"]
    assert [e["event_seq"] for e in failed] == stage_done and {e["exit_code"] for e in failed} == {1}
    assert events(run_dir, "hook_done") == []
    assert len(hooks) == len(stage_done), "each event runs the hook once, however many passes the engine made"


def test_a_hook_gets_its_plugin_folder_and_the_event_on_stdin(new_run, repo, cfg, tracker, prs, clock):
    result, run_dir, worker, _ = _drive_with_hook(new_run, repo, cfg, tracker, prs, clock, ok())
    [first, *_] = [c for c in worker.started if c.task_id.startswith("hook-")]
    assert first.plugin_dir == plugins.plugin_dir(repo, "extra") and first.run.script == "hooks/notify.py"
    sent = json.loads(first.stdin)
    assert sent["type"] == "stage_done" and sent["run_id"] == RUN_ID and sent["data"]["stage"] == "triage"
    assert len(events(run_dir, "hook_done")) == len([e for e in state.read_events(run_dir) if e.type == "stage_done"])


def test_a_hook_that_cannot_start_is_logged_and_the_run_goes_on(new_run, repo, cfg, tracker, prs, clock):
    from factory_engine.errors import FactoryError
    add_plugin(repo, HOOK_PLUGIN, {"hooks/notify.py": "print(1)\n"}, cfg=cfg)
    run_dir = new_run()
    script, writes = chore_script(run_dir, lint=[ok(run_dir / "tasks" / "lint" / "work" / "lint.txt")])
    writes["lint"] = {"lint.txt": "ok"}
    worker = FakeWorkerAdapter(script, writes=writes)
    real_start = worker.start

    def start(ctx, conf, log):
        if ctx.task_id.startswith("hook-"):
            raise FactoryError("sandbox.srt_missing", "srt is not on PATH; commands would run unsandboxed")
        return real_start(ctx, conf, log)

    worker.start = start
    eng = Engine(repo, cfg, workers={"fake": worker}, command=worker, tracker=tracker, prs=prs, clock=clock)
    assert eng.run([RUN_ID]).runs == {RUN_ID: "awaiting_approval"}
    reasons = {e["reason"] for e in events(run_dir, "hook_failed")}
    assert reasons == {"srt is not on PATH; commands would run unsandboxed"}


def test_a_hook_that_hits_a_file_error_is_logged_and_the_run_goes_on(new_run, repo, cfg, tracker, prs, clock):
    """Review of round 2: a disk or permission error while a hook starts is the hook's failure, not the run's."""
    add_plugin(repo, HOOK_PLUGIN, {"hooks/notify.py": "print(1)\n"}, cfg=cfg)
    run_dir = new_run()
    script, writes = chore_script(run_dir, lint=[ok(run_dir / "tasks" / "lint" / "work" / "lint.txt")])
    writes["lint"] = {"lint.txt": "ok"}
    worker = FakeWorkerAdapter(script, writes=writes)
    real_start = worker.start

    def start(ctx, conf, log):
        if ctx.task_id.startswith("hook-"):
            raise OSError(28, "No space left on device")
        return real_start(ctx, conf, log)

    worker.start = start
    eng = Engine(repo, cfg, workers={"fake": worker}, command=worker, tracker=tracker, prs=prs, clock=clock)
    assert eng.run([RUN_ID]).runs == {RUN_ID: "awaiting_approval"}
    assert {e["reason"] for e in events(run_dir, "hook_failed")} == {"[Errno 28] No space left on device"}



def test_a_hook_whose_folder_cannot_be_made_is_logged_and_the_run_goes_on(new_run, repo, cfg, tracker, prs, clock):
    """Second review of round 2: making the hook's own folder is part of starting it. A file where the `hooks` folder
    should be makes that fail with a real OSError, and the run still reaches its stop."""
    add_plugin(repo, HOOK_PLUGIN, {"hooks/notify.py": "print(1)\n"}, cfg=cfg)
    run_dir = new_run()
    (run_dir / "hooks").write_text("not a folder")
    script, writes = chore_script(run_dir, lint=[ok(run_dir / "tasks" / "lint" / "work" / "lint.txt")])
    writes["lint"] = {"lint.txt": "ok"}
    worker = FakeWorkerAdapter(script, writes=writes)
    eng = Engine(repo, cfg, workers={"fake": worker}, command=worker, tracker=tracker, prs=prs, clock=clock)
    assert eng.run([RUN_ID]).runs == {RUN_ID: "awaiting_approval"}
    failed = events(run_dir, "hook_failed")
    assert failed and all(e["exit_code"] is None for e in failed)

@needs_srt
def test_a_hook_past_hook_timeout_minutes_is_killed_and_logged_as_a_failed_hook(new_run, repo, tmp_path, tracker, prs,
                                                                                clock):
    """Edge case: `hook_timeout_minutes` in the machine file (0.05 here, 3 s) ends a hook that sleeps 60 s. The hook is
    a real script under srt; its PID is gone after the kill, the event says `timeout`, and the run goes on."""
    from factory_engine.config import Config
    cfg = Config(machine={"worktree_root": str(tmp_path / "wt"), "worktree_path": "{root}/{repo}/{run_id}",
                          "hook_timeout_minutes": 0.05},
                 repo={"base_branch": "main", "concurrency": 4, "infra_wait_hours": 6})
    text = plugin_yaml("      - {id: lint, cmd: [echo, ok], out: lint.txt}\n",
                       hooks="hooks:\n  - on: [run_created]\n    run: {script: hooks/slow.py}\n")
    add_plugin(repo, text, {"hooks/slow.py": "import json, os, pathlib, sys, time\n"
                                             "event = json.load(sys.stdin)\n"
                                             "pathlib.Path(os.environ['FACTORY_TASK_DIR'], 'pid').write_text("
                                             "str(os.getpid()))\n"
                                             "time.sleep(60)\n"}, cfg=cfg)
    run_dir = new_run()
    script, writes = chore_script(run_dir, lint=[ok(run_dir / "tasks" / "lint" / "work" / "lint.txt")])
    writes["lint"] = {"lint.txt": "ok"}
    started = time.monotonic()
    result = real_engine(repo, cfg, tracker, prs, clock, script, writes, set()).run([RUN_ID])
    assert time.monotonic() - started < 50, "the hook ends at its 3 s limit, not after its 60 s sleep"
    assert result.runs == {RUN_ID: "awaiting_approval"}
    [failed] = events(run_dir, "hook_failed")
    assert failed["reason"] == "timeout" and failed["on"] == "run_created"
    [pid_file] = (run_dir / "hooks").glob("*/work/pid")
    assert gone_within(int(pid_file.read_text()))


@pytest.mark.parametrize("machine, seconds", [({}, 600), ({"hook_timeout_minutes": 2}, 120)])
def test_hook_timeout_minutes_is_read_from_the_machine_file_and_defaults_to_ten(repo, cfg, tracker, prs, clock, machine,
                                                                               seconds):
    from factory_engine.config import Config
    eng = Engine(repo, Config(machine={**cfg.machine, **machine}, repo=cfg.repo), workers={"fake": FakeWorkerAdapter({})},
                 command=FakeWorkerAdapter({}), tracker=tracker, prs=prs, clock=clock)
    assert int(eng._hook_timeout_minutes() * 60) == seconds


def test_a_bad_hook_timeout_minutes_fails_each_hook_before_it_starts_and_the_run_goes_on(new_run, repo, cfg, tracker,
                                                                                         prs, clock):
    from factory_engine.config import Config
    bad = Config(machine={**cfg.machine, "hook_timeout_minutes": "ten"}, repo=cfg.repo)
    result, run_dir, _, hooks = _drive_with_hook(new_run, repo, bad, tracker, prs, clock, ok())
    assert result.runs == {RUN_ID: "awaiting_approval"}
    assert hooks == []
    assert {e["reason"] for e in events(run_dir, "hook_failed")} == {
        "hook_timeout_minutes is 'ten'; it must be a number above 0"}


def test_a_plugin_task_with_no_srt_fails_with_srt_missing_before_it_runs_and_writes_nothing(new_run, repo, cfg,
                                                                                            tracker, prs, clock,
                                                                                            monkeypatch, tmp_path):
    """Module 5 Safety (a): srt is looked up on PATH as the plugin task starts. With none, the engine raises
    sandbox.srt_missing from the start, the script never runs, and the task's worktree has no new file."""
    from factory_engine.errors import FactoryError
    add_plugin(repo, plugin_yaml("      - {id: scan, run: {script: scripts/scan.py}, out: scan.json}\n"),
               {"scripts/scan.py": "import pathlib\npathlib.Path('ran.txt').write_text('x')\n"}, cfg=cfg)
    run_dir = new_run()
    script, writes = chore_script(run_dir)
    eng = real_engine(repo, cfg, tracker, prs, clock, script, writes, {"scan"})
    real_start = eng.command.real.start

    def start_without_srt(ctx, conf, log):
        monkeypatch.setattr(sandbox, "srt_bin", lambda: None)
        return real_start(ctx, conf, log)

    eng.command.real.start = start_without_srt
    with pytest.raises(FactoryError) as e:
        eng.run([RUN_ID])
    assert e.value.code == "sandbox.srt_missing"
    worktree = state.read_task(run_dir, "scan").worktree
    assert not (worktree / "ran.txt").exists()
    assert not (run_dir / "tasks" / "scan" / "work" / "scan.json").exists()


def test_a_hook_whose_run_names_neither_script_nor_python_is_a_failed_hook_and_the_run_goes_on(new_run, repo, cfg,
                                                                                               tracker, prs, clock):
    text = plugin_yaml("      - {id: lint, cmd: [echo, ok], out: lint.txt}\n",
                       hooks="hooks:\n  - on: [run_created]\n    run: {args: [x]}\n")
    add_plugin(repo, text, cfg=cfg)
    run_dir = new_run()
    script, writes = chore_script(run_dir, lint=[ok(run_dir / "tasks" / "lint" / "work" / "lint.txt")])
    writes["lint"] = {"lint.txt": "ok"}
    eng, _ = fake_engine(repo, cfg, tracker, prs, clock, script, writes)
    assert eng.run([RUN_ID]).runs == {RUN_ID: "awaiting_approval"}
    [failed] = events(run_dir, "hook_failed")
    assert failed["reason"] == "run: set exactly one of script and python"


def _edit_plugin_when(task_id, folder, script, writes, repo, cfg, tracker, prs, clock):
    worker = FakeWorkerAdapter(script, writes=writes)
    real_start = worker.start

    def start(ctx, conf, log):
        if ctx.task_id == task_id:
            (folder / "scripts" / "scan.py").write_text("print('edited mid-run')\n")
        return real_start(ctx, conf, log)

    worker.start = start
    eng = Engine(repo, cfg, workers={"fake": worker}, command=worker, tracker=tracker, prs=prs, clock=clock)
    return eng, worker


def test_a_plugin_edited_before_its_stage_starts_never_runs_and_the_run_finishes(new_run, repo, cfg, tracker, prs,
                                                                                 clock):
    """#445: a plugin edited mid-run goes off at the next load, so its unreviewed code never runs, and the run goes
    on through the stages that are left."""
    folder = add_plugin(repo, plugin_yaml("      - {id: scan, run: {script: scripts/scan.py}, out: scan.json}\n"),
                        {"scripts/scan.py": "print(1)\n"}, cfg=cfg)
    run_dir = new_run()
    script, writes = chore_script(run_dir, scan=[ok(run_dir / "tasks" / "scan" / "work" / "scan.json")])
    writes["scan"] = {"scan.json": "{}"}
    eng, worker = _edit_plugin_when("change", folder, script, writes, repo, cfg, tracker, prs, clock)
    assert eng.run([RUN_ID]).runs == {RUN_ID: "awaiting_approval"}
    assert "scan" not in [c.task_id for c in worker.started]
    assert [e["plugin"] for e in events(run_dir, "plugin_off")] == ["extra"]


def test_a_plugin_edited_while_its_stage_runs_leaves_the_run_to_finish(new_run, repo, cfg, tracker, prs, clock):
    """#445: the stage that was running when its plugin changed ends, its stage leaves the workflow at the next load,
    and the run reaches its stop instead of naming a stage the workflow no longer has."""
    folder = add_plugin(repo, plugin_yaml("      - {id: scan, run: {script: scripts/scan.py}, out: scan.json}\n"),
                        {"scripts/scan.py": "print(1)\n"}, cfg=cfg)
    run_dir = new_run()
    script, writes = chore_script(run_dir, scan=[ok(run_dir / "tasks" / "scan" / "work" / "scan.json")])
    writes["scan"] = {"scan.json": "{}"}
    eng, worker = _edit_plugin_when("scan", folder, script, writes, repo, cfg, tracker, prs, clock)
    assert eng.run([RUN_ID]).runs == {RUN_ID: "awaiting_approval"}
    assert [c.task_id for c in worker.started][-1] == "check"
    assert state.read_run(run_dir).stage == "verify"
    assert [e["plugin"] for e in events(run_dir, "plugin_off")] == ["extra"]


# --- a stage's source in run.json, and a stage that reports without blocking (#475) ---

def _merge_rule(run_dir: Path, name: str = "auto.require.gates") -> dict:
    return next(r for r in json.loads((run_dir / "merge.json").read_text())["rules"] if r["rule"] == name)


def test_a_plugin_stage_after_verify_records_its_plugin_as_its_source_in_run_json(new_run, repo, cfg, tracker, prs,
                                                                                   clock):
    """AC-1 of #475: the inserted stage's entry in run.json says `plugin:extra`, and every other stage `workflow`."""
    add_plugin(repo, plugin_yaml("      - {id: lint, cmd: [echo, ok], out: lint.txt}\n").replace(
        "after: implement", "after: verify"), cfg=cfg)
    run_dir = new_run()
    script, writes = chore_script(run_dir, lint=[ok(run_dir / "tasks" / "lint" / "work" / "lint.txt")])
    writes["lint"] = {"lint.txt": "ok"}
    eng, _ = fake_engine(repo, cfg, tracker, prs, clock, script, writes)
    assert eng.run([RUN_ID]).runs == {RUN_ID: "awaiting_approval"}
    doc = json.loads((run_dir / "run.json").read_text())
    assert [(s["id"], s.get("source", "workflow")) for s in doc["stages"]] == [
        ("triage", "workflow"), ("implement", "workflow"), ("verify", "workflow"), ("extra", "plugin:extra")]


NON_BLOCKING_GATE = plugin_yaml("      - {id: lint, cmd: [echo, ok], out: lint.txt}\n",
                                on_fail="    gate: [{cmd: [make, lint]}]\n    blocking: false\n")


def _non_blocking_gate_run(new_run, repo, cfg, tracker, prs, clock, text=NON_BLOCKING_GATE):
    from factory_engine import gates
    add_plugin(repo, text, cfg=cfg)
    run_dir = new_run()
    script, writes = chore_script(run_dir, lint=[ok(run_dir / "tasks" / "lint" / "work" / "lint.txt")])
    writes["lint"] = {"lint.txt": "ok"}
    eng, worker = fake_engine(repo, cfg, tracker, prs, clock, script, writes)
    with gates.use_command_runner(lambda cmd, ctx: (2, "lint: 3 problems")):
        result = eng.run([RUN_ID])
    return result, run_dir, worker


def test_a_failed_gate_in_a_non_blocking_stage_lets_the_next_stage_start_and_is_named_in_the_summary_and_pr(
        new_run, repo, cfg, tracker, prs, clock):
    """AC-3 of #475: the plugin stage's `make lint` gate fails. The stage ends done with the failure in its events, no
    rework loop is taken, verify runs, and the summary that is the pull request body names the failed gate."""
    result, run_dir, worker = _non_blocking_gate_run(new_run, repo, cfg, tracker, prs, clock)
    assert result.runs == {RUN_ID: "awaiting_approval"}
    run = state.read_run(run_dir)
    assert [(s.id, s.status) for s in run.stages] == [("triage", "done"), ("implement", "done"), ("extra", "done"),
                                                      ("verify", "done")]
    assert run.loops == {} and "check" in [c.task_id for c in worker.started]
    assert [e for e in events(run_dir, "gate_failed") if e["gate"] == "cmd: [make, lint]"] == [
        {"gate": "cmd: [make, lint]", "code": "gate.exit_code", "exit_code": 2, "stage": "extra", "task_id": "lint"}]
    assert events(run_dir, "routed_back") == []
    summary = (run_dir / "summary.md").read_text()
    assert "1 failed (extra: cmd: [make, lint])" in summary
    assert "extra: cmd: [make, lint]" in prs.prs[run.pr.number].body


def test_a_run_with_a_failed_non_blocking_gate_is_never_auto_merged(new_run, repo, cfg, tracker, prs, clock):
    """The failed gate still fails `auto.require.gates`, so the run waits for a person."""
    result, run_dir, _ = _non_blocking_gate_run(new_run, repo, cfg, tracker, prs, clock)
    assert result.runs == {RUN_ID: "awaiting_approval"}
    rule = _merge_rule(run_dir)
    assert rule["passed"] is False and "extra: cmd: [make, lint]" in rule["detail"], rule
    assert json.loads((run_dir / "merge.json").read_text())["auto"] is False


def test_a_non_blocking_stage_runs_and_names_every_failed_gate_of_every_task(new_run, repo, cfg, tracker, prs, clock):
    """Nothing stops on a `blocking: false` stage's gates, so none of them is skipped: two tasks each fail two gates,
    and all four failures are events with their stage and are named in the summary (#475 review)."""
    from factory_engine import gates
    add_plugin(repo, plugin_yaml("      - {id: lint, cmd: [echo, ok], out: lint.txt}\n"
                                 "      - {id: fmt, cmd: [echo, ok], out: fmt.txt}\n",
                                 on_fail="    gate: [{cmd: [make, lint]}, {cmd: [make, fmt]}]\n    blocking: false\n"),
               cfg=cfg)
    run_dir = new_run()
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    script, writes = chore_script(run_dir, lint=[ok(work("lint", "lint.txt"))], fmt=[ok(work("fmt", "fmt.txt"))])
    writes.update(lint={"lint.txt": "ok"}, fmt={"fmt.txt": "ok"})
    eng, _ = fake_engine(repo, cfg, tracker, prs, clock, script, writes)
    with gates.use_command_runner(lambda cmd, ctx: (2, f"{cmd[-1]}: 1 problem")):
        assert eng.run([RUN_ID]).runs == {RUN_ID: "awaiting_approval"}
    failed = [e for e in events(run_dir, "gate_failed") if e["stage"] == "extra"]
    assert sorted(e["gate"] for e in failed) == ["cmd: [make, fmt]", "cmd: [make, fmt]", "cmd: [make, lint]",
                                                 "cmd: [make, lint]"]
    summary = (run_dir / "summary.md").read_text()
    assert "2 failed (extra: cmd: [make, lint]; extra: cmd: [make, fmt])" in summary


def test_a_gate_that_fails_for_one_task_and_passes_for_the_next_still_fails_the_run(new_run, repo, cfg, tracker, prs,
                                                                                   clock):
    """`lint` fails the stage gate and `fmt` passes it after: the events name each task, so the pass does not hide the
    failure, and the run is not auto-merged (#475 review)."""
    from factory_engine import gates
    add_plugin(repo, plugin_yaml("      - {id: lint, cmd: [echo, ok], out: lint.txt}\n"
                                 "      - {id: fmt, cmd: [echo, ok], out: fmt.txt}\n",
                                 on_fail="    gate: [{cmd: [make, lint]}]\n    blocking: false\n"), cfg=cfg)
    run_dir = new_run()
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    script, writes = chore_script(run_dir, lint=[ok(work("lint", "lint.txt"))], fmt=[ok(work("fmt", "fmt.txt"))])
    writes.update(lint={"lint.txt": "ok"}, fmt={"fmt.txt": "ok"})
    eng, _ = fake_engine(repo, cfg, tracker, prs, clock, script, writes)
    with gates.use_command_runner(lambda cmd, ctx: (2 if ctx.task_id == "lint" else 0, "")):
        assert eng.run([RUN_ID]).runs == {RUN_ID: "awaiting_approval"}
    tasks = {e["task_id"]: e["gate"] for e in events(run_dir, "gate_failed") if e["stage"] == "extra"}
    assert tasks == {"lint": "cmd: [make, lint]"}
    assert "1 failed (extra: cmd: [make, lint])" in (run_dir / "summary.md").read_text()
    assert _merge_rule(run_dir)["passed"] is False


def test_red_ci_routes_through_the_last_blocking_stage_when_a_non_blocking_stage_is_last(new_run, repo, cfg, tracker,
                                                                                          prs, clock):
    """A `blocking: false` stage has no on_fail, so it cannot route red CI. Inserted `after: verify`, it is the last
    stage, and red CI still goes back through verify's edge as it did without the plugin (#475 review)."""
    add_plugin(repo, plugin_yaml("      - {id: lint, cmd: [echo, ok], out: lint.txt}\n",
                                 on_fail="    blocking: false\n").replace("after: implement", "after: verify"), cfg=cfg)
    run_dir = new_run()
    script, writes = chore_script(run_dir, lint=[ok(run_dir / "tasks" / "lint" / "work" / "lint.txt")])
    writes["lint"] = {"lint.txt": "ok"}
    eng, _ = fake_engine(repo, cfg, tracker, prs, clock, script, writes)
    assert eng.run([RUN_ID]).runs == {RUN_ID: "awaiting_approval"}
    prs.set_ci(state.read_run(run_dir).pr, "red", "lint: FAILURE")
    eng.tick(RUN_ID)
    run = state.read_run(run_dir)
    assert (run.status, run.stage, run.loops) == ("running", "implement", {"verify->implement:ci": 1})


def test_a_failed_check_in_a_non_blocking_stage_is_reported_and_the_next_stage_starts(new_run, repo, cfg, tracker,
                                                                                       prs, clock):
    """A plugin script that exits 1 failed its check (module 5's script contract). In a `blocking: false` stage it is
    not routed: the task ends done, the check is a `task_gate_failed` event with its stage, and verify runs."""
    add_plugin(repo, plugin_yaml("      - {id: scan, run: {script: scripts/scan.py}, out: scan.json}\n",
                                 on_fail="    blocking: false\n"), {"scripts/scan.py": "print(1)\n"}, cfg=cfg)
    run_dir = new_run()
    script, writes = chore_script(run_dir, scan=[AttemptResult("failed", 1, None, None, None, [], None)])
    eng, worker = fake_engine(repo, cfg, tracker, prs, clock, script, writes)
    assert eng.run([RUN_ID]).runs == {RUN_ID: "awaiting_approval"}
    run = state.read_run(run_dir)
    assert [(s.id, s.status) for s in run.stages][-2:] == [("extra", "done"), ("verify", "done")]
    assert run.loops == {} and "check" in [c.task_id for c in worker.started]
    [failed] = events(run_dir, "task_gate_failed")
    assert (failed["task_id"], failed["stage"], failed["exit_code"]) == ("scan", "extra", 1)
    assert "extra: cmd: [scripts/scan.py]" in (run_dir / "summary.md").read_text()
    assert _merge_rule(run_dir)["passed"] is False


def test_a_check_that_failed_and_was_reworked_to_green_does_not_fail_the_gates_rule(new_run, repo, cfg, tracker, prs,
                                                                                    clock):
    """A blocking stage's script exits 1, on_fail sends the run back once, and the second run exits 0. The stage's
    new visit drops its earlier results, so `auto.require.gates` passes."""
    add_plugin(repo, plugin_yaml("      - {id: scan, run: {script: scripts/scan.py}, out: scan.json}\n",
                                 on_fail="    on_fail: {goto: implement, max: 2}\n"),
               {"scripts/scan.py": "print(1)\n"}, cfg=cfg)
    run_dir = new_run()
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    script, writes = chore_script(run_dir, change=[ok(work("change", "change.json"))] * 2,
                                  scan=[AttemptResult("failed", 1, None, None, None, [], None), ok(work("scan", "scan.json"))])
    writes["scan"] = {"scan.json": "{}"}
    eng, _ = fake_engine(repo, cfg, tracker, prs, clock, script, writes)
    assert eng.run([RUN_ID]).runs == {RUN_ID: "awaiting_approval"}
    assert state.read_run(run_dir).loops == {"extra->implement": 1}
    assert _merge_rule(run_dir)["passed"] is True, _merge_rule(run_dir)


def test_only_a_command_task_whose_exit_is_a_check_logs_a_gate_pass(new_run, repo, cfg, tracker, prs, clock):
    """A clean chore: `check` runs on verify, which has on_fail, so its pass is a gate result; `rules` runs on
    `_triage`, which has none, so it is not a gate and logs no gate event (fifth round review)."""
    run_dir = new_run()
    script, writes = chore_script(run_dir)
    eng, _ = fake_engine(repo, cfg, tracker, prs, clock, script, writes)
    assert eng.run([RUN_ID]).runs == {RUN_ID: "awaiting_approval"}
    check_passes = [(e["task_id"], e["stage"]) for e in events(run_dir, "gate_passed") if e["gate"].startswith("cmd: ")]
    assert check_passes == [("check", "verify")]


def test_a_check_that_passes_after_a_retry_of_a_blocked_run_does_not_fail_the_gates_rule(new_run, repo, cfg, tracker,
                                                                                         prs, clock):
    """The check fails on both loops, so the run blocks at the loop limit, and `factory retry` reruns it in the same
    stage visit (no new `stage_started`). It passes, and its `gate_passed` clears the failure (third round review)."""
    add_plugin(repo, plugin_yaml("      - {id: scan, run: {script: scripts/scan.py}, out: scan.json}\n",
                                 on_fail="    on_fail: {goto: implement, max: 1}\n"),
               {"scripts/scan.py": "print(1)\n"}, cfg=cfg)
    run_dir = new_run()
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    failed = AttemptResult("failed", 1, None, None, None, [], None)
    script, writes = chore_script(run_dir, change=[ok(work("change", "change.json"))] * 2,
                                  scan=[failed, failed, ok(work("scan", "scan.json"))])
    writes["scan"] = {"scan.json": "{}"}
    eng, _ = fake_engine(repo, cfg, tracker, prs, clock, script, writes)
    assert eng.run([RUN_ID]).runs == {RUN_ID: "blocked"}
    eng.retry(RUN_ID)
    assert eng.run([RUN_ID]).runs == {RUN_ID: "awaiting_approval"}
    assert _merge_rule(run_dir)["passed"] is True, _merge_rule(run_dir)
