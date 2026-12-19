"""The launcher suite's markers and tiers come from the engine's tests/tiers.py, with this folder's own lists."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engine" / "tests"))
from tiers import pytest_collection_modifyitems, pytest_configure, unit_tests_start_no_process  # noqa: E402,F401
