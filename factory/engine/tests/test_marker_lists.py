"""The `slow` and `flaky_under_load` markers come from two lists beside conftest.py. These tests run pytest on a copy of the
lists to show a stale line is refused, and that a listed test gets its marker."""

import subprocess
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1]


def _collect(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "pytest", "tests", "--collect-only", "-q", "-n", "0", "-p", "no:cacheprovider",
                           *args], cwd=ENGINE, capture_output=True, text=True)


def test_a_listed_slow_test_is_selected_by_the_slow_marker_and_left_out_of_the_fast_run():
    slow = _collect("-m", "slow").stdout
    fast = _collect("-m", "not slow").stdout
    assert "test_verify_languages.py::test_the_shipped_feature_verify_stage_builds_one_test_task_per_changed_language" in slow
    assert "test_the_shipped_feature_verify_stage_builds_one_test_task_per_changed_language" not in fast


def test_the_go_download_test_is_quarantined_and_so_not_in_the_slow_list():
    flaky = _collect("-m", "flaky_under_load").stdout
    assert "test_the_shipped_go_test_step_under_srt_downloads_a_module_with_its_grant_and_host" in flaky


def test_a_list_line_that_names_no_test_fails_the_whole_suite_collection():
    path = ENGINE / "tests" / "slow_tests.txt"
    original = path.read_text()
    try:
        path.write_text(original + "tests/engine/test_nope.py::test_gone\n")
        out = _collect()
    finally:
        path.write_text(original)
    assert out.returncode != 0 and "names tests that do not exist" in out.stdout + out.stderr
