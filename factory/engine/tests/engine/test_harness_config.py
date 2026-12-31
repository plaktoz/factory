"""Issue #355: each skill attempt gets the machine file's `harnesses.<h>` entry resolved (command, model, args, env), and
the model is the task's, then the stage routing entry's, then the harness default (module 9, Connecting to the LLMs)."""

import pytest

from factory_engine import state, usage
from factory_engine.adapters.worker.fake import FakeWorkerAdapter, ok
from factory_engine.config import Config
from factory_engine.engine import Engine
from factory_engine.errors import FactoryError

from engine_helpers import TRIAGE_JSON

ONE_SKILL_TASK = """name: chore
type: chore
sink: pull_request
policy: {{write: true}}
stages:
  - id: implement
    tasks: [{{id: change, skill: implement, scope: ["**"], out: change.json{model}}}]
"""


def _start_change(repo, cfg: Config, new_run, tracker, prs, clock, *, task_model: str | None = None):
    """Runs triage and starts `change`. Returns the HarnessConfig the claude worker got, and the run folder."""
    wf_dir = repo / ".factory" / "config" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    (wf_dir / "chore.yaml").write_text(ONE_SKILL_TASK.format(model=f", model: {task_model}" if task_model else ""))
    run_dir = new_run()
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    command = FakeWorkerAdapter({"rules": [ok(work("rules", "triage.json"))]},
                                writes={"rules": {"triage.json": TRIAGE_JSON}})
    claude = FakeWorkerAdapter({"change": [ok(work("change", "change.json"))]}, writes={"change": {"change.json": "{}"}})
    got: list = []
    real_start = claude.start

    def start(ctx, conf, log):
        got.append(conf)
        return real_start(ctx, conf, log)

    claude.start = start
    eng = Engine(repo, cfg, workers={"claude": claude}, command=command, tracker=tracker, prs=prs, clock=clock)
    for _ in range(4):
        if got:
            break
        eng.tick("bump-q1w2e")
    return (got[0] if got else None), run_dir


def _with(cfg: Config, *, harness: dict | None = None, stage_model: str | None = None) -> Config:
    machine = dict(cfg.machine)
    if harness is not None:
        machine["harnesses"] = {"claude": harness}
    repo = dict(cfg.repo or {})
    if stage_model is not None:
        repo["routing"] = {"default": "claude", "stages": {"implement": {"harness": "claude", "model": stage_model}}}
    return Config(machine=machine, repo=repo)


def test_a_skill_attempt_gets_the_machine_files_command_args_env_and_model(repo, cfg, new_run, tracker, prs, clock,
                                                                           monkeypatch):
    monkeypatch.setenv("PROBE_URL", "https://gw.example")
    harness = {"command": "/opt/probe/claude", "model": "harness-model", "args": ["--verbose"],
               "env": {"ANTHROPIC_BASE_URL": "${PROBE_URL}"}}
    conf, run_dir = _start_change(repo, _with(cfg, harness=harness), new_run, tracker, prs, clock)
    assert (conf.command, conf.model, conf.args, conf.env) == (
        "/opt/probe/claude", "harness-model", ["--verbose"], {"ANTHROPIC_BASE_URL": "https://gw.example"})
    assert [a.model_requested for a in usage.read_usage(run_dir, "change")] == ["harness-model"]


@pytest.mark.parametrize("task_model, stage_model, harness_model, sent", [
    ("task-model", "stage-model", "harness-model", "task-model"),
    (None, "stage-model", "harness-model", "stage-model"),
    (None, None, "harness-model", "harness-model"),
    (None, None, None, None),
])
def test_the_model_is_the_tasks_then_the_stage_routings_then_the_harness_default(
        repo, cfg, new_run, tracker, prs, clock, task_model, stage_model, harness_model, sent):
    harness = {"model": harness_model} if harness_model else {}
    conf, _ = _start_change(repo, _with(cfg, harness=harness, stage_model=stage_model), new_run, tracker, prs, clock,
                            task_model=task_model)
    assert conf.model == sent


def test_a_routing_entry_for_another_harness_does_not_set_the_model(repo, cfg, new_run, tracker, prs, clock):
    c = _with(cfg, harness={"model": "harness-model"})
    c.repo["routing"] = {"default": "claude", "stages": {"implement": {"harness": "codex", "model": "codex-model"}}}
    conf, _ = _start_change(repo, c, new_run, tracker, prs, clock)
    assert conf.model == "harness-model"


def test_with_no_harness_entry_the_attempt_keeps_the_defaults(repo, cfg, new_run, tracker, prs, clock):
    conf, _ = _start_change(repo, cfg, new_run, tracker, prs, clock)
    assert (conf.command, conf.model, conf.args, conf.env) == ("claude", None, [], {})


def test_an_unset_required_variable_stops_the_attempt_before_any_worker_starts(repo, cfg, new_run, tracker, prs, clock,
                                                                              monkeypatch):
    monkeypatch.delenv("MISSING", raising=False)
    c = _with(cfg, harness={"env": {"ANTHROPIC_BASE_URL": "${MISSING:?set it}"}})
    with pytest.raises(FactoryError) as e:
        _start_change(repo, c, new_run, tracker, prs, clock)
    assert e.value.code == "config.invalid" and "MISSING" in str(e.value)
    run_dirs = list(state.factory_home().glob("runs/*/*/bump-q1w2e"))
    assert len(run_dirs) == 1 and (run_dirs[0] / "tasks" / "rules" / "task.json").is_file()
    assert not (run_dirs[0] / "tasks" / "change" / "task.json").exists()
