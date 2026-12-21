"""Issue #426: a stage's MCP servers are the repo file's `mcp.stages.<stage>` names, else `mcp.default`, each defined by
`mcp_servers.<name>` in the machine file (module 9, MCP servers). A `${...}` is not resolved here, so no key reaches
the request; the adapter resolves it when the attempt starts."""

import pytest

from factory_engine.config import Config
from factory_engine.errors import FactoryError
from factory_engine.loadcfg import mcp_servers
from factory_engine.types import McpServer

MACHINE = {"mcp_servers": {
    "tavily": {"url": "https://mcp.tavily.com/mcp/", "headers": {"Authorization": "Bearer ${TAVILY_API_KEY}"}},
    "context7": {"command": "npx", "args": ["-y", "@upstash/context7-mcp"], "env": {"CONTEXT7_API_KEY": "${CTX_KEY}"}},
}}


def _cfg(mcp: dict | None, machine: dict = MACHINE) -> Config:
    return Config(machine=dict(machine), repo={"mcp": mcp} if mcp is not None else {})


def test_a_stage_gets_its_listed_servers_with_references_left_unresolved(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-SECRET")
    got = mcp_servers(_cfg({"stages": {"gather": ["tavily", "context7"]}}), "gather")
    assert got == [McpServer("tavily", "https://mcp.tavily.com/mcp/", None, {"Authorization": "Bearer ${TAVILY_API_KEY}"}, {}),
                   McpServer("context7", None, ["npx", "-y", "@upstash/context7-mcp"], {}, {"CONTEXT7_API_KEY": "${CTX_KEY}"})]
    assert "tvly-SECRET" not in repr(got)


def test_a_stage_with_no_entry_gets_the_default_and_an_empty_entry_gets_none():
    cfg = _cfg({"default": ["tavily"], "stages": {"implement": []}})
    assert [s.name for s in mcp_servers(cfg, "scope")] == ["tavily"]
    assert mcp_servers(cfg, "implement") == []


@pytest.mark.parametrize("mcp", [None, {}, {"stages": {"gather": ["tavily"]}}])
def test_with_no_mcp_for_the_stage_there_are_no_servers(mcp):
    assert mcp_servers(_cfg(mcp), "implement") == []


def test_a_named_server_the_machine_file_does_not_define_is_a_config_error_naming_it():
    with pytest.raises(FactoryError) as e:
        mcp_servers(_cfg({"stages": {"gather": ["tavily", "brave"]}}), "gather")
    assert e.value.code == "config.invalid"
    assert "'brave'" in e.value.message and "gather" in e.value.message
    assert "mcp_servers.brave" in e.value.hint


def test_a_server_with_neither_url_nor_command_is_a_config_error_naming_it():
    with pytest.raises(FactoryError) as e:
        mcp_servers(_cfg({"default": ["half"]}, {"mcp_servers": {"half": {"headers": {}}}}), "scope")
    assert e.value.code == "config.invalid" and "'half'" in e.value.message and "neither url nor command" in e.value.message
