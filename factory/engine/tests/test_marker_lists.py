"""The `slow` and `flaky_under_load` markers come from two lists beside conftest.py. These tests run pytest on a copy of the
lists to show a stale line is refused, and that a listed test gets its marker."""

import subprocess
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ENGINE / "tests"))
from tiers import FAST_RUN  # noqa: E402


def _ids(path: Path) -> set[str]:
    return {line.strip() for line in path.read_text().splitlines() if line.strip() and not line.startswith("#")}


def _collect(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "pytest", "tests", "--collect-only", "-q", "-n", "0", "-p", "no:cacheprovider",
                           *args], cwd=ENGINE, capture_output=True, text=True)


def test_a_listed_slow_test_is_selected_by_the_slow_marker_and_left_out_of_the_fast_run():
    slow = _collect("-m", "slow").stdout
    fast = _collect("-m", FAST_RUN).stdout
    assert "test_verify_languages.py::test_the_shipped_feature_verify_stage_builds_one_test_task_per_changed_language" in slow
    assert "test_the_shipped_feature_verify_stage_builds_one_test_task_per_changed_language" not in fast


def test_the_fast_run_leaves_out_every_quarantined_test():
    """#381: the documented fast run must not select a test that times out under load."""
    fast = set(_collect("-m", FAST_RUN).stdout.split())
    listed = _ids(ENGINE / "tests" / "flaky_under_load.txt")
    assert listed and not listed & fast
    for doc in (ENGINE / "tests" / "slow_tests.txt", ENGINE.parents[1] / ".claude/skills/winston-wolf/SKILL.md"):
        assert FAST_RUN in doc.read_text(), f"{doc.name} names another fast run"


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


def test_a_unit_test_that_starts_a_process_fails_and_names_the_list_to_add_it_to(tmp_path):
    """The tier guard: a test in neither list is `unit`, and starting any process in it is an error, so the split
    cannot go stale. Run on a scratch suite whose conftest is the real tiers module."""
    suite = tmp_path / "suite"
    (suite / "tests").mkdir(parents=True)
    for name in ("slow_tests.txt", "flaky_under_load.txt", "e2e_tests.txt"):
        (suite / "tests" / name).write_text("# none\n")
    (suite / "tests" / "integration_tests.txt").write_text("tests/test_x.py::test_listed_may_spawn\n")
    (suite / "tests" / "conftest.py").write_text(
        f"import sys\nsys.path.insert(0, {str(ENGINE / 'tests')!r})\n"
        "from tiers import pytest_collection_modifyitems, pytest_configure, unit_tests_start_no_process  # noqa\n")
    (suite / "tests" / "test_x.py").write_text(
        "import subprocess\n\n"
        "def test_listed_may_spawn():\n    subprocess.run(['/usr/bin/true'], check=True)\n\n"
        "def test_unlisted_spawns():\n    subprocess.run(['/usr/bin/true'], check=True)\n\n"
        "def test_unlisted_pure():\n    assert 1 + 1 == 2\n")
    r = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q", "-n", "0", "-p", "no:cacheprovider", "-rf"],
                       cwd=suite, capture_output=True, text=True)
    out = r.stdout + r.stderr
    assert r.returncode == 1, out
    assert "1 failed, 2 passed" in out
    assert "test_unlisted_spawns is a unit test but starts a process" in out and "integration_tests.txt" in out


def test_no_test_is_listed_in_two_tiers():
    """A test in neither list is `unit` by construction, so the only way to put a test in two tiers is to list it
    in both integration_tests.txt and e2e_tests.txt, in either suite."""
    for tests in (ENGINE / "tests", ENGINE.parent / "launcher" / "tests"):
        integration, e2e = (_ids(tests / name) for name in ("integration_tests.txt", "e2e_tests.txt"))
        assert integration, tests
        assert not integration & e2e, sorted(integration & e2e)
