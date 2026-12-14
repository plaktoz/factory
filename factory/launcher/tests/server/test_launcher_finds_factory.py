"""The dashboard's launcher finds `factory` without PATH (issue #328): a LaunchAgent starts with almost no PATH."""

import sys
from pathlib import Path

from factory_launcher.server.launcher import SubprocessLauncher, find_factory


def test_the_launcher_runs_factory_when_path_lacks_it(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", "/nonexistent")
    result = SubprocessLauncher(home=tmp_path)(["dashboard", "status", "--json"])
    assert result.returncode is not None, result.stderr
    assert result.doc is not None and result.doc["code"] == "dashboard.not_running"


def test_find_factory_prefers_the_script_beside_the_interpreter(monkeypatch):
    monkeypatch.setenv("PATH", "/nonexistent")
    beside = Path(sys.executable).parent / "factory"
    assert find_factory() == str(beside)
