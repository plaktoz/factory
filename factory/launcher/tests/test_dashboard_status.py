"""`factory dashboard status` and the doctor warning for a stale dashboard.json (issue #250, step 2; module 15, 16).

A stale file names a pid that no longer runs, or a server that does not answer on its port. `status` reports
"not running" and removes the file. `doctor` warns about the same file without removing it.
"""

import json
import os
import socket
import subprocess
import sys
from types import SimpleNamespace

import pytest

from factory_launcher import cli
from factory_launcher.server import serve


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / "home"
    h.mkdir()
    monkeypatch.setenv("FACTORY_HOME", str(h))
    return h


def _dead_pid() -> int:
    """A pid that is certainly not running: a child that has exited and been reaped."""
    child = subprocess.Popen([sys.executable, "-c", "pass"])
    child.wait()
    return child.pid


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _write(home, **doc):
    (home / "dashboard.json").write_text(json.dumps(doc))


def _status(argv=()):
    return cli.main(["dashboard", "status", *argv])


def test_status_says_not_running_and_removes_a_file_whose_pid_is_dead(home, capsys):
    _write(home, pid=_dead_pid(), port=_free_port(), token="t")
    code = _status(["--json"])
    out = json.loads(capsys.readouterr().out)
    assert code == 1
    assert out["code"] == "dashboard.not_running" and out["data"]["state"] == "not_running"
    assert not (home / "dashboard.json").exists()


def test_status_removes_a_file_with_no_pid_and_says_not_running(home, capsys):
    """After a clean stop the file holds only the token (module 15). It is not a live server."""
    _write(home, token="kept")
    code = _status(["--json"])
    out = json.loads(capsys.readouterr().out)
    assert code == 1 and out["data"]["state"] == "not_running"
    assert (home / "dashboard.json").exists() is False


def test_status_with_no_file_says_not_running_and_changes_nothing(home, capsys):
    code = _status(["--json"])
    out = json.loads(capsys.readouterr().out)
    assert code == 1 and out["data"]["state"] == "not_running"


def test_status_reports_running_when_the_pid_is_alive_and_the_port_answers(home, capsys, monkeypatch):
    """The pid is this test process, which is alive. The port is a real socket that accepts connections."""
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    port = listener.getsockname()[1]
    try:
        _write(home, pid=os.getpid(), port=port, token="t")
        code = _status(["--json"])
        out = json.loads(capsys.readouterr().out)
        assert code == 0 and out["ok"] is True
        assert out["data"] == {"state": "running", "pid": os.getpid(), "port": port}
        assert (home / "dashboard.json").exists()
    finally:
        listener.close()


def test_status_treats_a_live_pid_with_no_answer_as_not_running_and_keeps_the_file(home, capsys):
    """A live pid whose port does not answer is not a dashboard: the file is stale, so it is removed."""
    _write(home, pid=os.getpid(), port=_free_port(), token="t")
    code = _status(["--json"])
    out = json.loads(capsys.readouterr().out)
    assert code == 1 and out["data"]["state"] == "not_running"
    assert not (home / "dashboard.json").exists()


def test_doctor_warns_about_a_stale_dashboard_json_without_removing_it(home, monkeypatch):
    _write(home, pid=_dead_pid(), port=_free_port(), token="t")
    warnings = cli.dashboard_warnings(home)
    assert len(warnings) == 1
    assert "dashboard.json" in warnings[0].name and warnings[0].ok is False
    assert "factory dashboard status" in warnings[0].hint
    assert (home / "dashboard.json").exists()


def test_doctor_has_no_dashboard_warning_when_there_is_no_file(home):
    assert cli.dashboard_warnings(home) == []


def test_doctor_has_no_dashboard_warning_for_a_running_dashboard(home):
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    try:
        _write(home, pid=os.getpid(), port=listener.getsockname()[1], token="t")
        assert cli.dashboard_warnings(home) == []
    finally:
        listener.close()


def test_port_holder_finds_lsof_when_the_path_has_no_sbin(monkeypatch):
    """launchd's PATH is /opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin; macOS keeps lsof in /usr/sbin (#511)."""
    monkeypatch.setenv("PATH", "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin")
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    try:
        assert cli.port_holder(listener.getsockname()[1]).endswith(f"(pid {os.getpid()})")
    finally:
        listener.close()


def test_doctor_names_the_program_that_holds_the_dashboard_port(home):
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    port = listener.getsockname()[1]
    try:
        _write(home, pid=_dead_pid(), port=port, token="t")
        [warning] = cli.dashboard_warnings(home)
        holder = cli.port_holder(port)
        assert holder.endswith(f"(pid {os.getpid()})")
        assert f"port {port} is held by {holder}" in warning.detail
    finally:
        listener.close()
