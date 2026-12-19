"""`factory dashboard install` and `remove` (issue #250, step 3; module 15, module 16).

The LaunchAgent is written to a temporary folder and `launchctl` is replaced by a recording runner, so no agent is
loaded and nothing on this machine changes. Linux is not in scope in phase 1 and must say so.
"""

import plistlib
import subprocess
from pathlib import Path

import pytest

from factory_engine.errors import FactoryError
from factory_launcher import cli, dashboard_agent


@pytest.fixture
def home(tmp_path):
    h = tmp_path / "home"
    h.mkdir()
    return h


class Recorder:
    """Stands in for launchctl. Each call is recorded; `fail_on` names a subcommand that returns non-zero."""

    def __init__(self, fail_on=()):
        self.calls = []
        self.fail_on = set(fail_on)

    def __call__(self, argv):
        self.calls.append(list(argv))
        return SimpleNamespaceRc(1 if argv[1] in self.fail_on else 0)


class SimpleNamespaceRc:
    def __init__(self, returncode):
        self.returncode = returncode
        self.stdout = ""
        self.stderr = ""


def _plist(agents: Path) -> dict:
    return plistlib.loads((agents / f"{dashboard_agent.LABEL}.plist").read_bytes())


def test_the_plist_runs_the_foreground_server_with_run_at_load_and_keep_alive(home, tmp_path):
    agents = tmp_path / "LaunchAgents"
    rec = Recorder()
    path = dashboard_agent.install(home=home, port=8799, target_dir=agents, system="Darwin", runner=rec)
    doc = _plist(agents)
    assert path == agents / f"{dashboard_agent.LABEL}.plist"
    assert doc["Label"] == "com.factory.dashboard"
    assert doc["RunAtLoad"] is True
    assert doc["KeepAlive"] is True
    args = doc["ProgramArguments"]
    assert args[1:] == ["-m", "factory_launcher.server", "--port", "8799"] or args[-2:] == ["--port", "8799"]
    assert "--detach" not in args and "--rotate-token" not in args
    assert doc["EnvironmentVariables"]["FACTORY_HOME"] == str(home)


def test_install_loads_the_agent_with_launchctl(home, tmp_path):
    agents = tmp_path / "LaunchAgents"
    rec = Recorder()
    dashboard_agent.install(home=home, port=8765, target_dir=agents, system="Darwin", runner=rec)
    assert rec.calls[-1][0] == "launchctl" and rec.calls[-1][1] == "bootstrap"
    assert str(agents / f"{dashboard_agent.LABEL}.plist") in rec.calls[-1]


def test_install_twice_replaces_the_agent_rather_than_failing(home, tmp_path):
    """A second install unloads the first, then loads the new file, so a port change takes effect."""
    agents = tmp_path / "LaunchAgents"
    rec = Recorder()
    dashboard_agent.install(home=home, port=8765, target_dir=agents, system="Darwin", runner=rec)
    dashboard_agent.install(home=home, port=8766, target_dir=agents, system="Darwin", runner=rec)
    subcommands = [c[1] for c in rec.calls]
    assert subcommands == ["bootstrap", "bootout", "bootstrap"]
    assert _plist(agents)["ProgramArguments"][-1] == "8766"


def test_remove_unloads_and_deletes_the_agent(home, tmp_path):
    agents = tmp_path / "LaunchAgents"
    rec = Recorder()
    dashboard_agent.install(home=home, port=8765, target_dir=agents, system="Darwin", runner=rec)
    removed = dashboard_agent.remove(target_dir=agents, system="Darwin", runner=rec)
    assert removed is True
    assert not (agents / f"{dashboard_agent.LABEL}.plist").exists()
    assert rec.calls[-1][1] == "bootout"


def test_remove_with_no_agent_says_nothing_to_remove(home, tmp_path):
    rec = Recorder()
    assert dashboard_agent.remove(target_dir=tmp_path / "LaunchAgents", system="Darwin", runner=rec) is False
    assert rec.calls == []


def test_the_agent_runs_the_foreground_server_so_a_taken_port_exits_with_port_in_use(home, tmp_path):
    """The server exits at once with dashboard.port_in_use when its port is taken (serve.start). The agent runs it in
    the foreground, not detached, so launchd sees that exit and its KeepAlive backs off. A detached child would hide it."""
    agents = tmp_path / "LaunchAgents"
    dashboard_agent.install(home=home, port=8765, target_dir=agents, system="Darwin", runner=Recorder())
    doc = _plist(agents)
    assert "--detach" not in doc["ProgramArguments"]
    assert doc["KeepAlive"] is True


def test_launchctl_failing_on_install_is_reported_not_swallowed(home, tmp_path):
    agents = tmp_path / "LaunchAgents"
    rec = Recorder(fail_on={"bootstrap"})
    with pytest.raises(FactoryError) as err:
        dashboard_agent.install(home=home, port=8765, target_dir=agents, system="Darwin", runner=rec)
    assert err.value.code == "config.invalid" and "launchctl" in err.value.message


def test_linux_is_not_in_scope_and_the_command_says_so(home):
    with pytest.raises(FactoryError) as err:
        dashboard_agent.install(home=home, port=8765, system="Linux", runner=Recorder())
    assert err.value.code == "config.invalid"
    assert "phase 1" in err.value.hint or "Linux" in err.value.message
    with pytest.raises(FactoryError):
        dashboard_agent.remove(system="Linux", runner=Recorder())


def test_the_cli_install_and_remove_print_the_shared_shape(home, tmp_path, monkeypatch, capsys):
    agents = tmp_path / "LaunchAgents"
    monkeypatch.setattr(dashboard_agent, "_default_agents", lambda: agents)
    monkeypatch.setattr(dashboard_agent, "_default_runner", lambda: Recorder())
    monkeypatch.setattr(dashboard_agent, "_system", lambda: "Darwin")
    assert cli.main(["dashboard", "install", "--json"]) == 0
    assert cli.main(["dashboard", "remove", "--json"]) == 0
    out = capsys.readouterr().out
    assert '"code": "ok"' in out and out.count('"ok": true') == 2


def test_the_plist_carries_the_installers_path_so_the_engine_finds_claude(home, tmp_path, monkeypatch):
    """launchd starts an agent with a bare PATH. A run the dashboard resumed failed at its first Claude task with
    `claude: binary 'claude' not found` (live check 2026-12-15), so the agent gets the PATH it was installed from."""
    monkeypatch.setenv("PATH", "/opt/homebrew/bin:/usr/bin:/bin")
    agents = tmp_path / "LaunchAgents"
    dashboard_agent.install(home=home, port=8799, target_dir=agents, system="Darwin", runner=Recorder())
    assert _plist(agents)["EnvironmentVariables"]["PATH"] == "/opt/homebrew/bin:/usr/bin:/bin"


def test_the_agent_starts_through_a_launch_script_that_loads_the_env_file(home, tmp_path):
    """Decision 2026-12-15-dashboard-agent-login (D1): launchd never reads ~/.zshrc, so the agent's workers saw no
    ANTHROPIC_* login. The plist runs a small script that loads ~/.config/env.sh and then starts the server."""
    agents = tmp_path / "LaunchAgents"
    dashboard_agent.install(home=home, port=8799, target_dir=agents, system="Darwin", runner=Recorder())
    args = _plist(agents)["ProgramArguments"]
    script = Path(args[0])
    assert script == home / "bin" / "dashboard-launch" and script.stat().st_mode & 0o100
    assert args[-3:] == ["dashboard", "--port", "8799"]


def test_the_launch_script_exports_the_env_file_to_the_command_it_starts(tmp_path):
    fake_home = tmp_path / "me"
    (fake_home / ".config").mkdir(parents=True)
    (fake_home / ".config" / "env.sh").write_text("ANTHROPIC_MODEL=m1\nexport ANTHROPIC_BASE_URL=http://gw\n")
    script = tmp_path / "launch"
    script.write_text(dashboard_agent.LAUNCH_SCRIPT)
    script.chmod(0o755)
    out = subprocess.run([str(script), "sh", "-c", 'echo "$ANTHROPIC_MODEL $ANTHROPIC_BASE_URL"'],
                         env={"HOME": str(fake_home), "PATH": "/usr/bin:/bin"}, capture_output=True, text=True)
    assert out.stdout.strip() == "m1 http://gw"


def test_the_launch_script_still_starts_the_command_and_says_so_when_the_env_file_is_missing(tmp_path):
    script = tmp_path / "launch"
    script.write_text(dashboard_agent.LAUNCH_SCRIPT)
    script.chmod(0o755)
    out = subprocess.run([str(script), "echo", "started"], env={"HOME": str(tmp_path / "none"), "PATH": "/usr/bin:/bin"},
                         capture_output=True, text=True)
    assert out.stdout.strip() == "started" and "env.sh" in out.stderr
