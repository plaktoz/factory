"""Temp repos, factory homes and run folders for module 17 tests. Git runs for real, on temp repos with no remote."""

import pytest

from repo_template import seeded_repo

from factory_engine.clock import FakeClock
from factory_engine.config import Config


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def home(tmp_path):
    h = tmp_path / "home"
    h.mkdir()
    return h


@pytest.fixture
def wt_root(tmp_path):
    w = tmp_path / "wt"
    w.mkdir()
    return w


@pytest.fixture
def repo(tmp_path):
    """app.py committed on main; no remote."""
    return seeded_repo(tmp_path, "housekeeping", lambda src: (src / "app.py").write_text("x = 1\n"), remote=False)


@pytest.fixture
def cfg(wt_root):
    return Config(machine={"worktree_root": str(wt_root)}, repo=None)














