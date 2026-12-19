"""Markers from list files, and the unit / integration / e2e tiers, for the engine and the launcher test suites.

A conftest imports the three names below; each suite keeps its own lists in its own tests/ folder (`lists_dir`).
"""

from __future__ import annotations

import pytest

# ---- markers: which tests a pull request skips and which the daily run reports apart ------------------------------------
# `slow` and `flaky_under_load` come from list files in each suite's tests/ folder, not from decorators, so one place holds each list.
# `pytest -m "not slow and not flaky_under_load"` is the fast run (#381: `not slow` alone selects the quarantined tests); `pytest` alone is the full run. A list line that names no test is an error.

from pathlib import Path as _Path

FAST_RUN = "not slow and not flaky_under_load"  # the -m filter a pull request runs; the docs name this string (#381)

_LISTS = {"slow": "slow_tests.txt", "flaky_under_load": "flaky_under_load.txt",
          "integration": "integration_tests.txt", "e2e": "e2e_tests.txt"}

# ---- tiers: unit, integration, e2e ---------------------------------------------------------------------------------
# A test is `integration` when it starts a process (git, srt, node, Chrome, a stub CLI); `e2e` when it drives a whole
# run through the CLI. Every other test is `unit`, and a unit test whose own thread builds a `subprocess.Popen` fails,
# so the split cannot go stale. Threads the test starts and `os.system` / `os.posix_spawn` are not checked.
# `pytest -m unit` runs only the unit tier; a pull request's run is still FAST_RUN. FACTORY_TIER_RECORD=<file> records
# each unit test that starts a process instead of failing it, which is how integration_tests.txt is regenerated.

import os as _os
import subprocess as _subprocess
import threading as _threading

_tier = _threading.local()
_popen_init = _subprocess.Popen.__init__


def _guarded_popen_init(self, args, *a, **kw):
    node = getattr(_tier, "unit_node", None)
    if node is not None and _threading.current_thread() is _tier.owner:
        record = _os.environ.get("FACTORY_TIER_RECORD")
        if record:
            with open(record, "a") as f:
                f.write(node + "\n")
        else:
            raise AssertionError(f"{node} is a unit test but starts a process ({args!r:.80}); "
                                 "add it to tests/integration_tests.txt")
    _popen_init(self, args, *a, **kw)


_subprocess.Popen.__init__ = _guarded_popen_init


@pytest.fixture(autouse=True)
def unit_tests_start_no_process(request):
    if request.node.get_closest_marker("unit") is None:
        yield
        return
    _tier.unit_node, _tier.owner = request.node.nodeid.split("[")[0], _threading.current_thread()
    try:
        yield
    finally:
        _tier.unit_node = None


def _listed(name: str) -> set[str]:
    lines = (_lists_dir / name).read_text().splitlines()
    return {line.strip() for line in lines if line.strip() and not line.startswith("#")}


def pytest_configure(config):
    global _lists_dir
    _lists_dir = _Path(str(config.rootpath)) / "tests"
    config.addinivalue_line("markers", "slow: takes 10 s or more; listed in tests/slow_tests.txt")
    config.addinivalue_line("markers", "flaky_under_load: passes alone, fails under load; listed in tests/flaky_under_load.txt")
    config.addinivalue_line("markers", "integration: starts a process; listed in tests/integration_tests.txt")
    config.addinivalue_line("markers", "e2e: drives a whole run through the CLI; listed in tests/e2e_tests.txt")
    config.addinivalue_line("markers", "unit: starts no process (every test in neither list); checked at run time")


def pytest_collection_modifyitems(config, items):
    listed = {mark: _listed(name) for mark, name in _LISTS.items()}
    seen: dict[str, set[str]] = {mark: set() for mark in _LISTS}
    for item in items:
        node = item.nodeid.split("[")[0]  # ids are relative to the suite folder: tests/<folder>/<file>::<test>
        for mark, ids in listed.items():
            if node in ids:
                item.add_marker(getattr(pytest.mark, mark))
                seen[mark].add(node)
        if node not in listed["integration"] and node not in listed["e2e"]:
            item.add_marker(pytest.mark.unit)
    # Only a whole-suite collection can say a listed test is gone: a run of one file sees part of each list.
    if {str(a).rstrip("/") for a in config.args} <= {"tests", str(_lists_dir)}:
        for mark, name in _LISTS.items():
            missing = sorted(listed[mark] - seen[mark])
            if missing:
                raise pytest.UsageError(f"tests/{name} names tests that do not exist: {missing[:3]}")
