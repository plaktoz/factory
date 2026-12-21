"""Issue #426: a skill task's worker request carries the MCP servers its stage allows (module 9, MCP servers). The fake
adapter records each request, so the tests read `ctx.mcp` from it."""

import pytest

from factory_engine import state
from factory_engine.adapters.worker.fake import FakeWorkerAdapter, ok
from factory_engine.config import Config
from factory_engine.engine import Engine
from factory_engine.errors import FactoryError
from factory_engine.types import McpServer

from engine_helpers import TRIAGE_JSON

ONE_SKILL_TASK = """name: chore
type: chore
sink: pull_request
policy: {write: true}
stages:
  - id: implement
    tasks: [{id: change, skill: implement, scope: ["**"], out: change.json}]
"""
SERVERS = {"context7": {"command": "npx", "args": ["-y", "@upstash/context7-mcp"]},
           "tavily": {"url": "https://mcp.tavily.com/mcp/", "headers": {"Authorization": "Bearer ${TAVILY_API_KEY}"}}}


def _start_change(repo, cfg: Config, new_run, tracker, prs, clock):
    """Runs triage (a command task) and starts `change`. Returns both fakes and the run folder."""
    wf_dir = repo / ".factory" / "config" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    (wf_dir / "chore.yaml").write_text(ONE_SKILL_TASK)
    run_dir = new_run()
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    command = FakeWorkerAdapter({"rules": [ok(work("rules", "triage.json"))]},
                                writes={"rules": {"triage.json": TRIAGE_JSON}})
    claude = FakeWorkerAdapter({"change": [ok(work("change", "change.json"))]}, writes={"change": {"change.json": "{}"}})
    eng = Engine(repo, cfg, workers={"claude": claude}, command=command, tracker=tracker, prs=prs, clock=clock)
    for _ in range(4):
        if claude.started:
            break
        eng.tick("bump-q1w2e")
    return claude, command, run_dir


def _with(cfg: Config, mcp: dict | None, servers: dict = SERVERS) -> Config:
    repo = dict(cfg.repo or {})
    if mcp is not None:
        repo["mcp"] = mcp
    return Config(machine={**cfg.machine, "mcp_servers": servers}, repo=repo)


def test_a_stage_that_names_a_server_gives_its_worker_that_server(repo, cfg, new_run, tracker, prs, clock, monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-SECRET")
    c = _with(cfg, {"default": ["context7"], "stages": {"implement": ["tavily"]}})
    claude, command, _ = _start_change(repo, c, new_run, tracker, prs, clock)
    assert [ctx.mcp for ctx in claude.started] == [[McpServer(
        "tavily", "https://mcp.tavily.com/mcp/", None, {"Authorization": "Bearer ${TAVILY_API_KEY}"}, {})]]
    assert "tvly-SECRET" not in repr(claude.started[0].mcp), "the key is resolved by the adapter, not put in the request"
    assert [ctx.mcp for ctx in command.started] == [[]], "a deterministic task never gets MCP servers"


def test_a_stage_with_no_entry_uses_the_default_list(repo, cfg, new_run, tracker, prs, clock):
    claude, _, _ = _start_change(repo, _with(cfg, {"default": ["context7"]}), new_run, tracker, prs, clock)
    assert [[s.name for s in ctx.mcp] for ctx in claude.started] == [["context7"]]
    assert claude.started[0].mcp[0].command == ["npx", "-y", "@upstash/context7-mcp"]


@pytest.mark.parametrize("mcp", [None, {"default": [], "stages": {"scope": ["tavily"]}}])
def test_a_stage_with_no_servers_gives_its_worker_none(repo, cfg, new_run, tracker, prs, clock, mcp):
    claude, _, _ = _start_change(repo, _with(cfg, mcp), new_run, tracker, prs, clock)
    assert [ctx.mcp for ctx in claude.started] == [[]]


def test_a_named_server_that_is_not_configured_stops_the_task_with_a_config_error_naming_it(
        repo, cfg, new_run, tracker, prs, clock):
    c = _with(cfg, {"stages": {"implement": ["context7", "brave"]}})
    with pytest.raises(FactoryError) as e:
        _start_change(repo, c, new_run, tracker, prs, clock)
    assert e.value.code == "config.invalid" and "'brave'" in e.value.message and "mcp_servers.brave" in e.value.hint
    run_dirs = list(state.factory_home().glob("runs/*/*/bump-q1w2e"))
    assert len(run_dirs) == 1 and (run_dirs[0] / "tasks" / "rules" / "task.json").is_file()
    assert not (run_dirs[0] / "tasks" / "change" / "task.json").exists(), "the task stops before any state is written"
