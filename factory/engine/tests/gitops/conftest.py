"""Temp repos for module 7 tests. Each test gets a repo with a local bare remote (module 7: 'a local bare remote')."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factory_engine.config import Config  # noqa: E402
from repo_template import seeded_repo  # noqa: E402


def _seed(src):
    (src / "services").mkdir()
    (src / "services" / "api.py").write_text("x = 1\n")
    (src / "web").mkdir()
    (src / "web" / "app.js").write_text("y = 1\n")


@pytest.fixture
def repo(tmp_path):
    """services/api.py and web/app.js committed on main, with origin/main from a bare clone."""
    return seeded_repo(tmp_path, "gitops", _seed)


@pytest.fixture
def cfg(tmp_path):
    return Config(machine={"worktree_root": str(tmp_path / "wt"),
                           "worktree_path": "{root}/{repo}/{run_id}"}, repo={"base_branch": "main"})


