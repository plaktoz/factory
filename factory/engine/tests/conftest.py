"""A run reads workflows only from its kit snapshot (module 3), and the snapshot holds committed content only.

Many tests write a workflow override into the checkout's `.factory/config/workflows/` after the run's snapshot exists and
never commit it. The fixture below copies the checkout's `.factory/config/` into the snapshot each time the engine loads
a workflow for a run, so such an override is what the run sees. A test that edits the checkout mid-run on purpose
(test_run_keeps_its_config_workflow.py) still sees the run keep the config it had when it loaded the workflow first."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/repo_template.py, shared by every folder

from factory_engine import state
from factory_engine.engine import Engine


@pytest.fixture(autouse=True)
def seed_run_snapshots_with_the_checkout_config(monkeypatch):
    original = Engine._load
    seeded: set[str] = set()

    def load(self, name, run=None):
        config = self.repo / ".factory" / "config"
        if run is not None and run.kit_hash and config.is_dir() and run.kit_hash not in seeded:
            kit = state.factory_home() / "kits" / run.kit_hash
            if kit.is_dir():
                shutil.copytree(config, kit / ".factory" / "config", dirs_exist_ok=True)
            seeded.add(run.kit_hash)
        return original(self, name, run)
    monkeypatch.setattr(Engine, "_load", load)


# ---- markers: which tests a pull request skips and which the daily run reports apart ------------------------------------
# `slow` and `flaky_under_load` come from the two lists beside this file, not from decorators, so one place holds each list.
# `pytest -m "not slow"` is the fast run; `pytest` alone is the full run. A list line that names no test is an error.

from pathlib import Path as _Path

_HERE = _Path(__file__).resolve().parent
_LISTS = {"slow": "slow_tests.txt", "flaky_under_load": "flaky_under_load.txt"}


def _listed(name: str) -> set[str]:
    lines = (_HERE / name).read_text().splitlines()
    return {line.strip() for line in lines if line.strip() and not line.startswith("#")}


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: takes 10 s or more; listed in tests/slow_tests.txt")
    config.addinivalue_line("markers", "flaky_under_load: passes alone, fails under load; listed in tests/flaky_under_load.txt")


def pytest_collection_modifyitems(config, items):
    listed = {mark: _listed(name) for mark, name in _LISTS.items()}
    seen: dict[str, set[str]] = {mark: set() for mark in _LISTS}
    for item in items:
        node = item.nodeid.split("[")[0]  # ids are relative to the engine folder: tests/<folder>/<file>::<test>
        for mark, ids in listed.items():
            if node in ids:
                item.add_marker(getattr(pytest.mark, mark))
                seen[mark].add(node)
    # Only a whole-suite collection can say a listed test is gone: a run of one file sees part of each list.
    if {str(a).rstrip("/") for a in config.args} <= {"tests", str(_HERE)}:
        for mark, name in _LISTS.items():
            missing = sorted(listed[mark] - seen[mark])
            if missing:
                raise pytest.UsageError(f"tests/{name} names tests that do not exist: {missing[:3]}")
