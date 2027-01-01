"""Module 9 acceptance criteria for the Claude adapter, run against the stub `claude` that replays recorded JSON."""

import json
import time
from pathlib import Path

import pytest

from factory_engine.adapters.worker import claude as C
from factory_engine.adapters.worker.claude import ClaudeAdapter
from factory_engine.errors import FactoryError
from factory_engine.loadcfg import claude_args
from factory_engine.types import HelperPolicy, McpServer

from process_gone import gone_within

from workers_helpers import ENV_GW, RECORDED, harness, log_seen_while_running


def attempt(adapter, ctx, conf, tmp_path, timeout=60):
    """One attempt through the adapter's own start and wait. Returns (AttemptResult, worker.log path)."""
    log = tmp_path / "worker.log"
    handle = adapter.start(ctx, conf, log)
    return adapter.wait(handle, timeout), log


def gateway_adapter(machine, **extra):
    return ClaudeAdapter({**machine, **ENV_GW, **extra})


GW_CONF = harness("claude", {k: f"${{{k}}}" for k in ENV_GW} | {"ANTHROPIC_BASE_URL": ENV_GW["ANTHROPIC_BASE_URL"]})


# ---- the headless run and its environment ---------------------------------------------------------------------------

def test_the_worker_runs_headless_in_the_task_worktree(stub, machine, make_ctx, worktree, tmp_path):
    stub.set(result=str(RECORDED / "ok.json"))
    result, _ = attempt(gateway_adapter(machine), make_ctx(), GW_CONF, tmp_path)
    assert result.exit == "ok"
    assert Path(stub.seen("cwd.txt").strip()).resolve() == worktree.resolve()
    assert stub.argv()[:2] == ["-p", "--output-format"]


def test_the_child_gets_only_the_declared_variables_and_the_task_dir(stub, machine, make_ctx, task_dir, tmp_path):
    secrets = {"SSH_AUTH_SOCK": "/tmp/agent.sock", "AWS_SECRET_ACCESS_KEY": "aws-SECRET", "OPENAI_API_KEY": "oai-SECRET"}
    adapter = ClaudeAdapter({**machine, **ENV_GW, **secrets})
    result, _ = attempt(adapter, make_ctx(), GW_CONF, tmp_path)
    assert result.exit == "ok"
    env = stub.env()
    assert env["FACTORY_TASK_DIR"] == str(task_dir)
    assert env["ANTHROPIC_AUTH_TOKEN"] == ENV_GW["ANTHROPIC_AUTH_TOKEN"]
    for name in secrets:
        assert name not in env, f"{name} leaked into the worker"
    assert "GH_TOKEN" not in env


def test_a_harness_config_cannot_hand_a_worker_a_github_token(machine, tmp_path):
    with pytest.raises(FactoryError) as e:
        ClaudeAdapter(machine).child_env(harness("claude", {**ENV_GW, "GH_TOKEN": "gh-SECRET"}), tmp_path)
    assert e.value.code == "config.invalid"


# ---- the prompt ------------------------------------------------------------------------------------------------------

def test_the_prompt_carries_the_skill_scope_helpers_feedback_notes_and_schema(stub, machine, make_ctx, tmp_path):
    feedback = tmp_path / "f1.json"
    feedback.write_text('{"gate": "scope-diff", "reason": "touched secrets/key"}')
    ctx = make_ctx(helpers=HelperPolicy("auto", 2, ["api-code", "tests"], 15))
    ctx.feedback = [feedback]
    ctx.notes = ["Keep the public signature"]
    result, _ = attempt(gateway_adapter(machine), ctx, GW_CONF, tmp_path)
    assert result.exit == "ok"
    text = stub.seen("prompt.txt")
    assert "factory-fix" in text                       # the skill reference
    assert "src/**" in text and "secrets/**" in text   # scope and deny paths
    assert "at most 2 helpers" in text                 # the helper policy in plain words
    assert "api-code, tests" in text                   # its split hints
    assert "touched secrets/key" in text               # the feedback record
    assert "Keep the public signature" in text         # the delivered note
    assert "stage-report" in text                      # the output schema


def test_a_practice_pack_appears_as_a_path_and_one_line_never_its_text(stub, machine, make_ctx, tmp_path):
    from factory_engine.skills import SkillRef
    pack = tmp_path / "packs" / "java"
    pack.mkdir(parents=True)
    (pack / "SKILL.md").write_text("---\nname: java\ndescription: Java style rules for Maven projects.\n---\n"
                                   "PACK_BODY_MUST_NOT_APPEAR\n")
    ctx = make_ctx()
    ctx.practices = [SkillRef("java", "own", pack, {})]
    result, _ = attempt(gateway_adapter(machine), ctx, GW_CONF, tmp_path)
    assert result.exit == "ok"
    text = stub.seen("prompt.txt")
    assert str(pack / "SKILL.md") in text and "Java style rules for Maven projects." in text
    assert "PACK_BODY_MUST_NOT_APPEAR" not in text


# ---- tokens and models from the recorded result -------------------------------------------------------------------

def test_tokens_are_parsed_from_the_result(stub, machine, make_ctx, tmp_path):
    result, _ = attempt(gateway_adapter(machine), make_ctx(), GW_CONF, tmp_path)
    assert (result.input_tokens, result.output_tokens) == (2, 4)


def test_tokens_are_null_when_the_result_reports_none(stub, machine, make_ctx, tmp_path):
    stub.set(result=str(RECORDED / "no-usage.json"))
    result, _ = attempt(gateway_adapter(machine), make_ctx(), GW_CONF, tmp_path)
    assert (result.input_tokens, result.output_tokens) == (None, None)
    assert result.models_observed == []


def test_with_no_model_in_config_the_command_has_no_model_flag_and_models_come_from_modelusage(stub, machine, make_ctx, tmp_path):
    result, _ = attempt(gateway_adapter(machine), make_ctx(model=None), GW_CONF, tmp_path)
    assert result.exit == "ok"
    assert "--model" not in stub.argv()
    assert result.models_observed == ["claude-advantage-assist"]


def test_a_result_with_two_modelusage_keys_gives_both_names_and_summed_tokens(stub, machine, make_ctx, tmp_path):
    stub.set(result=str(RECORDED / "two-models.json"))
    result, _ = attempt(gateway_adapter(machine), make_ctx(), GW_CONF, tmp_path)
    assert result.models_observed == ["claude-advantage-assist", "claude-helper-model"]
    assert (result.input_tokens, result.output_tokens) == (15, 6)


# ---- the model flag and ANTHROPIC_MODEL ---------------------------------------------------------------------------

def test_a_model_flag_from_the_task_wins_over_anthropic_model(stub, machine, make_ctx, tmp_path):
    adapter = gateway_adapter(machine, ANTHROPIC_MODEL="machine-model")
    conf = harness("claude", {**ENV_GW, "ANTHROPIC_MODEL": "${ANTHROPIC_MODEL:-}"})
    attempt(adapter, make_ctx(model="task-model"), conf, tmp_path)
    argv = stub.argv()
    assert argv[argv.index("--model") + 1] == "task-model"


def test_anthropic_model_from_the_machine_reaches_a_scrubbed_worker_with_no_flag(stub, machine, make_ctx, tmp_path):
    adapter = gateway_adapter(machine, ANTHROPIC_MODEL="claude-advantage-assist")
    result, _ = attempt(adapter, make_ctx(model=None), GW_CONF, tmp_path)
    assert result.exit == "ok"
    assert stub.env()["ANTHROPIC_MODEL"] == "claude-advantage-assist"


def test_without_anthropic_model_the_worker_ends_as_model_not_found_and_needs_a_human(stub, machine, make_ctx, tmp_path):
    stub.set(result=str(RECORDED / "nomodel.json"))
    result, _ = attempt(gateway_adapter(machine), make_ctx(model=None), GW_CONF, tmp_path)
    assert (result.exit, result.error_kind) == ("failed", "model_not_found")
    assert "ANTHROPIC_MODEL" not in stub.env()


def test_an_empty_anthropic_model_is_passed_as_unset(stub, machine, make_ctx, tmp_path):
    stub.set(result=str(RECORDED / "nomodel.json"))
    adapter = gateway_adapter(machine, ANTHROPIC_MODEL="")
    result, _ = attempt(adapter, make_ctx(model=None), GW_CONF, tmp_path)
    assert "ANTHROPIC_MODEL" not in stub.env()
    assert result.error_kind == "model_not_found"


# ---- the base URL and the auth failure ----------------------------------------------------------------------------

def test_the_base_url_reaches_the_worker_from_the_machine_when_the_config_does_not_declare_it(stub, machine, make_ctx, tmp_path):
    adapter = ClaudeAdapter({**machine, **ENV_GW})
    conf = harness("claude", {"ANTHROPIC_AUTH_TOKEN": ENV_GW["ANTHROPIC_AUTH_TOKEN"]})
    result, _ = attempt(adapter, make_ctx(), conf, tmp_path)
    assert result.exit == "ok"
    assert stub.env()["ANTHROPIC_BASE_URL"] == ENV_GW["ANTHROPIC_BASE_URL"]


def test_a_missing_base_url_ends_as_auth_and_needs_a_human(stub, machine, make_ctx, tmp_path):
    stub.set(result=str(RECORDED / "noauth.json"))
    adapter = ClaudeAdapter({**machine, "ANTHROPIC_AUTH_TOKEN": ENV_GW["ANTHROPIC_AUTH_TOKEN"]})
    result, _ = attempt(adapter, make_ctx(), harness("claude", {"ANTHROPIC_AUTH_TOKEN": ENV_GW["ANTHROPIC_AUTH_TOKEN"]}), tmp_path)
    assert (result.exit, result.error_kind) == ("failed", "auth")
    assert "ANTHROPIC_BASE_URL" not in stub.env()


def test_an_empty_base_url_ends_as_auth(stub, machine, make_ctx, tmp_path):
    stub.set(result=str(RECORDED / "noauth.json"))
    adapter = ClaudeAdapter({**machine, "ANTHROPIC_AUTH_TOKEN": ENV_GW["ANTHROPIC_AUTH_TOKEN"], "ANTHROPIC_BASE_URL": ""})
    result, _ = attempt(adapter, make_ctx(), harness("claude", {"ANTHROPIC_AUTH_TOKEN": ENV_GW["ANTHROPIC_AUTH_TOKEN"]}), tmp_path)
    assert result.error_kind == "auth"


# ---- the log and secrets ------------------------------------------------------------------------------------------

def test_secret_values_never_appear_in_the_worker_log(stub, machine, make_ctx, tmp_path):
    stub.set(stderr=f"debug: token was {ENV_GW['ANTHROPIC_AUTH_TOKEN']}")
    _, log = attempt(gateway_adapter(machine), make_ctx(), GW_CONF, tmp_path)
    text = log.read_text()
    assert ENV_GW["ANTHROPIC_AUTH_TOKEN"] not in text
    assert "***" in text


def test_worker_log_has_the_output_while_the_worker_is_still_running_and_masks_it(stub, machine, make_ctx, tmp_path):
    token = ENV_GW["ANTHROPIC_AUTH_TOKEN"]
    stub.set(early_err=f"warming up, token {token}", sleep=60)
    adapter, log = gateway_adapter(machine), tmp_path / "worker.log"
    handle = adapter.start(make_ctx(), GW_CONF, log)
    seen, running = log_seen_while_running(adapter, handle, log, "warming up")
    assert seen and running
    assert token not in log.read_text()


# ---- the live stream (owner decision D3, ADR 2026-11-21-a-running-claude-task-streams-its-log) -------------------

def test_the_worker_runs_with_the_streaming_output(stub, machine, make_ctx, tmp_path):
    stub.set(result=str(RECORDED / "stream.jsonl"))
    attempt(gateway_adapter(machine), make_ctx(), GW_CONF, tmp_path)
    argv = stub.argv()
    assert argv[argv.index("--output-format") + 1] == "stream-json"
    assert "--verbose" in argv  # Claude Code refuses stream-json with -p unless --verbose is given


def test_a_streamed_result_gives_its_tokens_and_models(stub, machine, make_ctx, tmp_path):
    stub.set(result=str(RECORDED / "stream.jsonl"))
    result, _ = attempt(gateway_adapter(machine), make_ctx(), GW_CONF, tmp_path)
    assert result.exit == "ok"
    assert result.models_observed == ["claude-advantage-assist"]
    assert (result.input_tokens, result.output_tokens) == (4, 88)


def test_the_worker_log_shows_each_message_as_plain_text_not_raw_events(stub, machine, make_ctx, tmp_path):
    stub.set(result=str(RECORDED / "stream.jsonl"))
    _, log = attempt(gateway_adapter(machine), make_ctx(), GW_CONF, tmp_path)
    lines = log.read_text().splitlines()
    assert "$ echo hello-from-tool" in lines
    assert "hello-from-tool" in lines
    assert "done" in lines
    assert not any(line.startswith("{") for line in lines)  # no raw JSON event reaches the log


def test_a_streamed_message_reaches_the_worker_log_while_the_worker_is_still_running(stub, machine, make_ctx, tmp_path):
    first = (RECORDED / "stream.jsonl").read_text().splitlines()[1]  # the assistant's Bash call
    stub.set(early_out=first, sleep=60)
    adapter, log = gateway_adapter(machine), tmp_path / "worker.log"
    handle = adapter.start(make_ctx(), GW_CONF, log)
    seen, running = log_seen_while_running(adapter, handle, log, "$ echo hello-from-tool")
    assert seen and running


def test_plain_log_keeps_a_line_that_is_not_an_event():
    assert C.plain_log("warming up\n") == "warming up"


# ---- the sandbox settings file ------------------------------------------------------------------------------------

def test_every_attempt_has_a_settings_file_with_the_required_sandbox_rules(stub, machine, make_ctx, worktree, task_dir,
                                                                           tmp_path, factory_home):
    result, _ = attempt(gateway_adapter(machine), make_ctx(), GW_CONF, tmp_path)
    assert result.exit == "ok"
    sb = json.loads(stub.seen("settings.json"))["sandbox"]
    assert sb["enabled"] is True and sb["failIfUnavailable"] is True and sb["allowUnsandboxedCommands"] is False
    fs = sb["filesystem"]
    assert str(factory_home.resolve()) in fs["denyRead"]
    for credential in ("~/.ssh", "~/.aws", "~/.config/gh", "~/.codex"):
        assert str(Path(credential).expanduser().resolve()) in fs["denyRead"]
    assert str(task_dir.resolve()) in fs["allowRead"]
    assert set(fs["allowWrite"]) == {str(worktree.resolve()), str(task_dir.resolve())}


def test_the_settings_list_each_parent_instruction_file_under_claude_md_excludes(tmp_path):
    """#486, row 2026-12-28-worker-parent-claude-md: rendered, with no process started."""
    parent = tmp_path / "home"
    (parent / ".claude" / "rules").mkdir(parents=True)
    (parent / ".claude" / "rules" / "s.md").write_text("x")
    worktree = parent / ".factory" / "worktrees" / "repo" / "task"
    worktree.mkdir(parents=True)
    (worktree / "CLAUDE.md").write_text("the repo's own")
    task_dir = tmp_path / "work"
    task_dir.mkdir()
    excludes = json.loads(C.render_settings(worktree, task_dir, parent / ".factory"))["claudeMdExcludes"]
    for base in (tmp_path / "home", (tmp_path / "home").resolve()):
        assert str(base / "CLAUDE.md") in excludes and str(base / ".claude" / "CLAUDE.md") in excludes
        assert str(base / "CLAUDE.local.md") in excludes and str(base / ".claude" / "rules" / "s.md") in excludes
    assert str(worktree / "CLAUDE.md") not in excludes and str(worktree.resolve() / "CLAUDE.md") not in excludes
    assert len(excludes) == len(set(excludes))


def test_the_settings_file_and_mcp_config_are_deleted_when_the_attempt_ends(stub, machine, make_ctx, tmp_path, factory_home):
    attempt(gateway_adapter(machine), make_ctx(), GW_CONF, tmp_path)
    assert (stub.record / "settings.json").is_file()  # the stub copied it while the worker ran
    tmp = factory_home / "tmp"
    assert not tmp.exists() or list(tmp.iterdir()) == []


def test_a_settings_file_that_is_not_json_stops_the_attempt_before_the_worker_starts(tmp_path):
    bad = tmp_path / "settings.json"
    bad.write_text("{not json")
    with pytest.raises(FactoryError) as e:
        C.parse_settings_file(bad)
    assert e.value.code == "sandbox.settings_unparseable"


def test_a_settings_field_of_the_wrong_type_is_refused_before_the_worker_starts(tmp_path):
    bad = tmp_path / "settings.json"
    bad.write_text(json.dumps({"sandbox": {"enabled": True, "failIfUnavailable": True,
                                           "filesystem": {"denyRead": "/x", "allowRead": [], "allowWrite": []}}}))
    with pytest.raises(FactoryError) as e:
        C.parse_settings_file(bad)
    assert e.value.code == "sandbox.settings_invalid"


def test_a_missing_settings_file_is_refused(tmp_path):
    with pytest.raises(FactoryError) as e:
        C.parse_settings_file(tmp_path / "absent.json")
    assert e.value.code == "sandbox.settings_unreadable"


def test_a_sandbox_that_cannot_start_fails_the_attempt_and_is_not_run_unsandboxed(stub, machine, make_ctx, tmp_path):
    stub.set(stderr="sandbox_apply: Operation not permitted", exit=71)
    with pytest.raises(FactoryError) as e:
        attempt(gateway_adapter(machine), make_ctx(), GW_CONF, tmp_path)
    assert e.value.code == "sandbox.unavailable"


def test_a_settings_field_refused_by_claude_is_sandbox_settings_invalid(stub, machine, make_ctx, tmp_path):
    stub.set(stderr="sandbox required but unavailable: settings failed validation", exit=1)
    with pytest.raises(FactoryError) as e:
        attempt(gateway_adapter(machine), make_ctx(), GW_CONF, tmp_path)
    assert e.value.code == "sandbox.settings_invalid"


def test_a_missing_settings_file_reported_by_claude_is_sandbox_settings_unreadable(stub, machine, make_ctx, tmp_path):
    stub.set(stderr="Settings file not found: /x/settings.json", exit=1)
    with pytest.raises(FactoryError) as e:
        attempt(gateway_adapter(machine), make_ctx(), GW_CONF, tmp_path)
    assert e.value.code == "sandbox.settings_unreadable"


def test_sandbox_refusal_text_in_the_workers_own_answer_is_not_a_sandbox_failure(stub, machine, make_ctx, tmp_path):
    quoted = tmp_path / "quoted.json"
    quoted.write_text(json.dumps({"type": "result", "subtype": "success", "is_error": False,
                                  "result": "sandbox_apply: Operation not permitted",
                                  "modelUsage": {"claude-advantage-assist": {"inputTokens": 1, "outputTokens": 1}}}))
    stub.set(result=str(quoted))
    result, _ = attempt(gateway_adapter(machine), make_ctx(), GW_CONF, tmp_path)
    assert result.exit == "ok"


# ---- read rules ---------------------------------------------------------------------------------------------------

def test_the_read_rules_deny_each_denied_file_and_not_the_task_folder(tmp_path):
    home = tmp_path / "factory"
    work = home / "runs" / "r1" / "tasks" / "backend" / "work"
    work.mkdir(parents=True)
    (home / "config.yaml").write_text("x")
    (home / "runs" / "r1" / "run.json").write_text("{}")
    rules = C.read_rules([str(home)], [str(work)])
    assert f"Read(//{str(home / 'config.yaml').lstrip('/')})" in rules
    assert f"Read(//{str(home / 'runs' / 'r1' / 'run.json').lstrip('/')})" in rules
    assert not any(str(work).lstrip("/") in r for r in rules)


def test_a_denied_folder_with_no_allowed_child_is_one_rule(tmp_path):
    ssh = tmp_path / "ssh"
    ssh.mkdir()
    (ssh / "id_rsa").write_text("key")
    assert C.read_rules([str(ssh)], [str(tmp_path / "unrelated")]) == [f"Read(//{str(ssh).lstrip('/')})"]


# ---- tool allow list, helpers and MCP -----------------------------------------------------------------------------

def test_bash_is_granted_per_command_and_never_as_a_bare_bash(stub, machine, make_ctx, tmp_path):
    attempt(gateway_adapter(machine), make_ctx(bash=["npm", "make"]), GW_CONF, tmp_path)
    argv = stub.argv()
    allowed = argv[argv.index("--allowedTools") + 1:]
    assert "Bash(npm:*)" in allowed and "Bash(make:*)" in allowed
    assert "Bash" not in allowed
    assert not any(a.startswith("Bash(python") for a in allowed)


def test_a_helper_off_task_loses_the_subagent_tools(stub, machine, make_ctx, tmp_path):
    attempt(gateway_adapter(machine), make_ctx(helpers=HelperPolicy("off", 0, [], None)), GW_CONF, tmp_path)
    argv = stub.argv()
    assert argv[argv.index("--disallowedTools") + 1] == "Agent"


def test_the_mcp_config_holds_only_the_servers_the_task_is_given(stub, machine, make_ctx, tmp_path):
    adapter = gateway_adapter(machine, TAVILY_API_KEY="tvly-SECRET")
    servers = [McpServer("tavily", "https://mcp.tavily.com/mcp/", None, {"Authorization": "Bearer ${TAVILY_API_KEY}"}, {})]
    attempt(adapter, make_ctx(mcp=servers), harness("claude", {**ENV_GW, "TAVILY_API_KEY": "${TAVILY_API_KEY}"}), tmp_path)
    doc = json.loads(stub.seen("mcp.json"))
    assert list(doc["mcpServers"]) == ["tavily"]
    assert doc["mcpServers"]["tavily"]["headers"]["Authorization"] == "Bearer tvly-SECRET"


def test_a_task_with_no_mcp_gets_an_empty_server_list(stub, machine, make_ctx, tmp_path):
    attempt(gateway_adapter(machine), make_ctx(mcp=[]), GW_CONF, tmp_path)
    assert json.loads(stub.seen("mcp.json")) == {"mcpServers": {}}


# ---- isolation flags ----------------------------------------------------------------------------------------------

def test_the_isolation_flags_are_passed(stub, machine, make_ctx, tmp_path):
    attempt(gateway_adapter(machine), make_ctx(), GW_CONF, tmp_path)
    argv = stub.argv()
    assert argv[argv.index("--setting-sources") + 1] == "project"
    assert "--strict-mcp-config" in argv and "--no-session-persistence" in argv
    assert argv[argv.index("--permission-mode") + 1] == "dontAsk"


def test_allowed_config_args_follow_the_adapters_own_flags(stub, machine, make_ctx, tmp_path):
    conf = harness("claude", GW_CONF.env, args=["--effort=high"])
    attempt(gateway_adapter(machine), make_ctx(), conf, tmp_path)
    argv = stub.argv()
    assert argv.count("--output-format") == 1 and argv[argv.index("--output-format") + 1] == "stream-json"
    assert argv.index("--effort=high") > argv.index("--setting-sources")


def test_start_refuses_a_config_arg_the_allow_list_does_not_allow_before_any_process(machine, make_ctx, tmp_path,
                                                                                      monkeypatch):
    spawned = []
    monkeypatch.setattr(ClaudeAdapter, "_spawn", lambda self, *a, **k: spawned.append(a))
    conf = harness("claude", GW_CONF.env, args=["--setting-sources", "project,user"])
    with pytest.raises(FactoryError) as e:
        gateway_adapter(machine).start(make_ctx(), conf, tmp_path / "worker.log")
    with pytest.raises(FactoryError) as expected:
        claude_args(conf.args)
    assert (e.value.code, str(e.value)) == (expected.value.code, str(expected.value))
    assert e.value.code == "config.invalid" and "--setting-sources" in str(e.value)
    assert spawned == []


def test_start_passes_an_allowed_config_arg_to_the_worker_argv(machine, make_ctx, tmp_path, monkeypatch):
    spawned = []
    monkeypatch.setattr(ClaudeAdapter, "_spawn", lambda self, argv, *a, **k: spawned.append(argv))
    conf = harness("claude", GW_CONF.env, args=["--effort=high"])
    gateway_adapter(machine).start(make_ctx(), conf, tmp_path / "worker.log")
    assert len(spawned) == 1 and "--effort=high" in spawned[0]


# ---- failure kinds, timeout and stop ------------------------------------------------------------------------------

def test_a_rate_limit_is_its_own_error_kind(stub, machine, make_ctx, tmp_path):
    rate = tmp_path / "rate.json"
    rate.write_text(json.dumps({"type": "result", "is_error": True, "api_error_status": 429,
                                "result": "rate limit reached", "modelUsage": {}}))
    stub.set(result=str(rate))
    result, _ = attempt(gateway_adapter(machine), make_ctx(), GW_CONF, tmp_path)
    assert (result.exit, result.error_kind) == ("failed", "rate_limit")


def test_a_timeout_kills_the_worker_and_is_reported(stub, machine, make_ctx, tmp_path):
    stub.set(sleep=30)
    result, _ = attempt(gateway_adapter(machine), make_ctx(), GW_CONF, tmp_path, timeout=1)
    assert result.exit == "timeout"


def test_a_missing_binary_is_binary_missing(machine, make_ctx, tmp_path):
    result, _ = attempt(gateway_adapter(machine), make_ctx(), harness(str(tmp_path / "no-such-claude"), ENV_GW), tmp_path)
    assert (result.exit, result.error_kind) == ("failed", "binary_missing")


def test_start_stops_before_the_worker_runs_when_the_settings_file_is_not_json(stub, machine, make_ctx, tmp_path,
                                                                              factory_home, monkeypatch):
    monkeypatch.setattr(C, "render_settings", lambda *a, **k: "{not json")
    with pytest.raises(FactoryError) as e:
        gateway_adapter(machine).start(make_ctx(), GW_CONF, tmp_path / "worker.log")
    assert e.value.code == "sandbox.settings_unparseable"
    assert not (stub.record / "argv.txt").exists()  # the stub claude never ran
    tmp = factory_home / "tmp"
    assert not tmp.exists() or list(tmp.iterdir()) == []


def test_the_probe_fails_when_a_hook_runs_in_the_worker(stub, machine, worktree, task_dir, tmp_path, factory_home):
    init = {"type": "system", "subtype": "init", "plugins": [], "mcp_servers": []}
    hook = {"type": "system", "subtype": "hook_started", "hook_name": "SessionStart"}
    events = tmp_path / "probe-events.jsonl"
    events.write_text(json.dumps(init) + "\n" + json.dumps(hook) + "\n")
    stub.set(result=str(events))
    check = C.probe_isolation(harness(str(stub.exe), GW_CONF.env), worktree, task_dir,
                              environ={**machine, **ENV_GW}, factory=factory_home)
    assert check.ok is False and "hook" in check.detail


def test_doctor_fails_with_no_credentials_and_names_the_variables(stub, machine):
    adapter = ClaudeAdapter(machine)  # no key, no token
    check = adapter.check(harness(str(stub.exe), {}))
    assert check.ok is False
    assert "config.no_credentials" in check.detail and "ANTHROPIC_API_KEY" in check.detail


def test_doctor_passes_with_a_key_and_never_prints_its_value(stub, machine):
    key = "sk-ant-SECRET-VALUE-xyz"
    adapter = ClaudeAdapter({**machine, "ANTHROPIC_API_KEY": key})
    check = adapter.check(harness(str(stub.exe), {"ANTHROPIC_API_KEY": "${ANTHROPIC_API_KEY}"}))
    assert check.ok is True
    assert key not in check.detail and key not in check.hint


def test_doctor_passes_with_a_gateway_token_and_base_url_and_never_prints_the_token(stub, machine):
    check = gateway_adapter(machine).check(harness(str(stub.exe), GW_CONF.env))
    assert check.ok is True
    assert ENV_GW["ANTHROPIC_AUTH_TOKEN"] not in check.detail


def test_doctor_fails_when_the_claude_binary_is_missing(machine, tmp_path):
    check = gateway_adapter(machine).check(harness(str(tmp_path / "absent-claude"), GW_CONF.env))
    assert check.ok is False and "not found" in check.detail


def test_a_gateway_token_without_a_base_url_says_it_will_not_log_in(stub, machine):
    adapter = ClaudeAdapter({**machine, "ANTHROPIC_AUTH_TOKEN": ENV_GW["ANTHROPIC_AUTH_TOKEN"]})
    check = adapter.check(harness(str(stub.exe), {"ANTHROPIC_AUTH_TOKEN": ENV_GW["ANTHROPIC_AUTH_TOKEN"]}))
    assert "ANTHROPIC_BASE_URL" in check.hint


def test_the_probe_fails_when_a_personal_plugin_or_mcp_server_reaches_the_worker(stub, machine, worktree, task_dir,
                                                                                 tmp_path, factory_home):
    init = {"type": "system", "subtype": "init", "plugins": [{"name": "telegram", "source": "telegram@official"}],
            "mcp_servers": [{"name": "plugin:telegram:telegram", "status": "connected"}]}
    events = tmp_path / "probe-events.jsonl"
    events.write_text(json.dumps(init) + "\n")
    stub.set(result=str(events))
    check = C.probe_isolation(harness(str(stub.exe), GW_CONF.env), worktree, task_dir,
                              environ={**machine, **ENV_GW}, factory=factory_home)
    assert check.ok is False
    assert "telegram" in check.detail and "plugin:telegram" in check.detail


def test_the_probe_passes_when_only_builtin_plugins_are_loaded(stub, machine, worktree, task_dir, tmp_path, factory_home):
    init = {"type": "system", "subtype": "init",
            "plugins": [{"name": "cc-plugin-privacy", "source": "cc-plugin-privacy@builtin"}], "mcp_servers": []}
    events = tmp_path / "probe-events.jsonl"
    events.write_text(json.dumps(init) + "\n")
    stub.set(result=str(events))
    check = C.probe_isolation(harness(str(stub.exe), GW_CONF.env), worktree, task_dir,
                              environ={**machine, **ENV_GW}, factory=factory_home)
    assert check.ok is True


def test_stop_ends_the_worker_and_its_helper_sessions(stub, machine, make_ctx, tmp_path):
    stub.set(helpers=2, sleep=60)
    adapter = gateway_adapter(machine)
    handle = adapter.start(make_ctx(), GW_CONF, tmp_path / "worker.log")
    pids_file = stub.record / "helper-pids.txt"
    for _ in range(200):
        if pids_file.is_file():
            break
        time.sleep(0.05)
    helpers = [int(x) for x in pids_file.read_text().split()]
    assert helpers, "the stub did not start its helper sessions"
    adapter.stop(handle)
    adapter.wait(handle, 5)
    for pid in helpers:
        assert gone_within(pid), f"helper {pid} is still running after stop"


# ---- the same request gives the same evidence shape with helpers on and off -----------------------------------------

def test_helpers_on_and_off_give_attempt_evidence_of_the_same_shape(stub, machine, make_ctx, tmp_path):
    off, _ = attempt(gateway_adapter(machine), make_ctx(helpers=HelperPolicy("off", 0, [], None)), GW_CONF, tmp_path)
    on, _ = attempt(gateway_adapter(machine), make_ctx(helpers=HelperPolicy("auto", 2, ["api", "tests"], 10)), GW_CONF, tmp_path)
    assert {k: type(v) for k, v in vars(off).items()} == {k: type(v) for k, v in vars(on).items()}


# ---- doctor's "personal instructions" check (#477, row 2026-12-23-doctor-checks-personal-claude-md) ---------------
# The stub echoes each .md file under $HOME/.claude when its --setting-sources includes `user`, as a real Claude loads
# the user config folder (stub_claude.py). So the check call must show no sentinel and the control call must show both.

def _instructions(stub, machine, factory_home, conf=None, **kw):
    return C.check_personal_instructions(conf or harness(str(stub.exe), GW_CONF.env), environ={**machine, **ENV_GW},
                                         factory=factory_home, **kw)


def test_the_personal_instructions_check_passes_when_only_the_control_shows_the_sentinels(stub, machine, factory_home):
    stub.set(result=str(RECORDED / "stream.jsonl"))
    check = _instructions(stub, machine, factory_home)
    assert check.name == "personal instructions"
    assert check.ok is True, check.detail


def test_the_pass_message_says_each_call_is_a_single_sample(stub, machine, factory_home):
    stub.set(result=str(RECORDED / "stream.jsonl"))
    check = _instructions(stub, machine, factory_home)
    assert check.ok is True
    assert "single sample" in check.detail
    assert "rerun by hand" in check.detail


def test_a_control_failure_says_a_single_sample_and_a_rerun_by_hand(stub, machine, factory_home):
    stub.set(result=str(RECORDED / "stream.jsonl"), user_skip="rules")
    check = _instructions(stub, machine, factory_home)
    assert check.ok is False and "control" in check.detail
    assert "single sample" in check.detail and "rerun by hand" in check.detail


def test_the_check_fails_when_a_worker_loads_the_user_claude_md(stub, machine, factory_home):
    """#488's own case: a second --setting-sources after the adapter's wins, so user settings reach the worker."""
    stub.set(result=str(RECORDED / "stream.jsonl"))
    conf = harness(str(stub.exe), GW_CONF.env, args=["--setting-sources", "project,user"])
    check = _instructions(stub, machine, factory_home, conf=conf)
    assert check.ok is False
    assert "CLAUDE.md" in check.detail and "rules" in check.detail and "reached the worker" in check.detail


def test_the_check_fails_when_the_control_does_not_show_each_sentinel(stub, machine, factory_home):
    stub.set(result=str(RECORDED / "stream.jsonl"), user_skip="rules")
    check = _instructions(stub, machine, factory_home)
    assert check.ok is False
    assert "control" in check.detail and "rules" in check.detail


def test_the_check_fails_when_a_call_exits_non_zero(stub, machine, factory_home):
    stub.set(result=str(RECORDED / "stream.jsonl"), exit=1)
    check = _instructions(stub, machine, factory_home)
    assert check.ok is False and "exit 1" in check.detail


def test_the_check_fails_when_a_call_times_out(stub, machine, factory_home):
    stub.set(result=str(RECORDED / "stream.jsonl"), sleep=30)
    check = _instructions(stub, machine, factory_home, timeout=1)
    assert check.ok is False and "timed out" in check.detail


def test_the_check_fails_when_a_call_gives_no_result_event(stub, machine, factory_home, tmp_path):
    events = tmp_path / "init-only.jsonl"
    events.write_text(json.dumps({"type": "system", "subtype": "init", "plugins": [], "mcp_servers": []}) + "\n")
    stub.set(result=str(events))
    check = _instructions(stub, machine, factory_home)
    assert check.ok is False and "no complete result" in check.detail


def test_the_check_worker_gets_a_real_workers_argv_and_env_with_only_home_changed(stub, machine, factory_home):
    stub.set(result=str(RECORDED / "stream.jsonl"))
    conf = harness(str(stub.exe), {**GW_CONF.env, "CLAUDE_CONFIG_DIR": "/elsewhere/.claude"}, args=["--effort=high"])
    assert _instructions(stub, machine, factory_home, conf=conf).ok
    env, argv = stub.env(), stub.argv()               # the control call, the last one the stub recorded
    home = Path(env["HOME"])
    assert home != Path(machine["HOME"]) and not home.is_relative_to(factory_home)
    assert env["CLAUDE_CONFIG_DIR"] == str(home / ".claude")
    assert env["ANTHROPIC_AUTH_TOKEN"] == ENV_GW["ANTHROPIC_AUTH_TOKEN"] and "FACTORY_TASK_DIR" in env
    assert argv.count("--setting-sources") == 1 and argv[argv.index("--setting-sources") + 1] == "project,user"
    assert "--effort=high" in argv and "--strict-mcp-config" in argv
    assert not home.exists()                         # the throwaway HOME is removed when the check ends


def test_the_check_refuses_a_throwaway_home_under_a_denied_path(stub, machine, factory_home, monkeypatch):
    (factory_home / "tmp").mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("TMPDIR", str(factory_home / "tmp"))
    import tempfile
    monkeypatch.setattr(tempfile, "tempdir", None)
    check = _instructions(stub, machine, factory_home)
    assert check.ok is False and "denied" in check.detail
    assert not (stub.record / "argv.txt").exists()   # no model call was made


def test_a_symlinked_parent_instruction_file_is_excluded_by_its_target_too(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    (real / "notes.md").write_text("x")
    worktree = tmp_path / "home" / ".factory" / "worktrees" / "r" / "t"
    worktree.mkdir(parents=True)
    (tmp_path / "home" / "CLAUDE.md").symlink_to(real / "notes.md")
    listed = C.parent_instruction_files(worktree)
    assert str(tmp_path / "home" / "CLAUDE.md") in listed
    assert str((real / "notes.md").resolve()) in listed


def test_a_symlinked_parent_config_folder_is_excluded_by_its_resolved_files_too(tmp_path):
    shared = tmp_path / "shared"
    shared.mkdir()
    (shared / "CLAUDE.md").write_text("x")
    home = tmp_path / "home"
    home.mkdir()
    (home / ".claude").symlink_to(shared, target_is_directory=True)
    worktree = home / ".factory" / "worktrees" / "r" / "t"
    worktree.mkdir(parents=True)
    listed = C.parent_instruction_files(worktree)
    assert str(home / ".claude" / "CLAUDE.md") in listed
    assert str((shared / "CLAUDE.md").resolve()) in listed


def test_a_rules_file_behind_a_symlinked_folder_is_excluded(tmp_path):
    shared = tmp_path / "shared"
    shared.mkdir()
    (shared / "policy.md").write_text("x")
    home = tmp_path / "home"
    (home / ".claude" / "rules").mkdir(parents=True)
    (home / ".claude" / "rules" / "shared").symlink_to(shared, target_is_directory=True)
    worktree = home / ".factory" / "worktrees" / "r" / "t"
    worktree.mkdir(parents=True)
    listed = C.parent_instruction_files(worktree)
    assert str(home / ".claude" / "rules" / "shared" / "policy.md") in listed
    assert str((shared / "policy.md").resolve()) in listed


def test_a_rules_folder_that_links_back_to_itself_ends_the_walk(tmp_path):
    home = tmp_path / "home"
    rules = home / ".claude" / "rules"
    rules.mkdir(parents=True)
    (rules / "r.md").write_text("x")
    (rules / "a").symlink_to(rules, target_is_directory=True)
    (rules / "b").symlink_to(rules, target_is_directory=True)
    worktree = home / ".factory" / "worktrees" / "r" / "t"
    worktree.mkdir(parents=True)
    listed = C.parent_instruction_files(worktree)
    assert str(rules / "r.md") in listed
    assert len(listed) < 200


def test_two_links_to_one_rules_folder_are_both_excluded(tmp_path):
    shared = tmp_path / "shared"
    shared.mkdir()
    (shared / "policy.md").write_text("x")
    home = tmp_path / "home"
    rules = home / ".claude" / "rules"
    rules.mkdir(parents=True)
    (rules / "a").symlink_to(shared, target_is_directory=True)
    (rules / "b").symlink_to(shared, target_is_directory=True)
    worktree = home / ".factory" / "worktrees" / "r" / "t"
    worktree.mkdir(parents=True)
    listed = C.parent_instruction_files(worktree)
    assert str(rules / "a" / "policy.md") in listed and str(rules / "b" / "policy.md") in listed
    assert str((shared / "policy.md").resolve()) in listed


def test_a_deep_rules_tree_is_walked_without_running_out_of_stack(tmp_path):
    home = tmp_path / "home"
    folder = home / ".claude" / "rules"
    for _ in range(60):
        folder = folder / "d"
    folder.mkdir(parents=True)
    (folder / "deep.md").write_text("x")
    worktree = home / ".factory" / "worktrees" / "r" / "t"
    worktree.mkdir(parents=True)
    import sys
    limit = sys.getrecursionlimit()
    sys.setrecursionlimit(60)  # a recursive walk of 60 levels needs more than this; an iterative one does not
    try:
        listed = C.parent_instruction_files(worktree)
    finally:
        sys.setrecursionlimit(limit)
    assert str(folder / "deep.md") in listed

