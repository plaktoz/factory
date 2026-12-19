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


# ---- markers and tiers: tests/tiers.py, shared with the launcher's tests ----------------------------------------------

from tiers import pytest_collection_modifyitems, pytest_configure, unit_tests_start_no_process  # noqa: E402,F401
