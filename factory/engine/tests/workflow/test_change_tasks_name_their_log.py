"""A `cmd` task is done only when it writes its `out` file (module 9), so the `factory change` tasks must name the log
that `change_cli` writes. Without `out:` the engine looks for `artifact.json`, and a passing `openspec validate` still
fails the attempt (found in the live feature run, 2026-12-15)."""

import subprocess
from pathlib import Path

import pytest

from factory_engine import change_cli, skills
from factory_engine.config import Config
from factory_engine.workflow import load_workflow

KIT = Path(__file__).resolve().parents[3]  # factory/
CFG = Config(machine={}, repo={})
LOGS = {"validate": change_cli.LOG_FILE, "archive": change_cli.ARCHIVE_LOG_FILE}


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("FACTORY_HOME", str(tmp_path / "home"))
    skills.use_kit(KIT)
    yield
    skills.use_kit(Path(skills.__file__).resolve().parents[2])


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(r)], check=True)
    return r


@pytest.mark.parametrize("name", ["feature", "feature-oneshot"])
def test_each_factory_change_task_declares_the_log_change_cli_writes(repo, name):
    wf = load_workflow(repo, CFG, name)
    seen = {}
    for stage in wf.stages:
        for t in stage.tasks:
            if t.cmd and t.cmd[:2] == ["factory", "change"]:
                seen[t.cmd[2]] = t.out
    assert seen == LOGS
