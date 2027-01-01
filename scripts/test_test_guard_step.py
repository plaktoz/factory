"""#574 review: the `test guard` step in docs-checks.yml runs the workflow's own `run:` text under the shell GitHub uses
for `run:` steps (`bash --noprofile --norc -eo pipefail`). A justified loss must pass there, and a guard crash must fail.
The step is run against a scratch tree with a stub guard, so the real guard and history are not needed.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parent.parent
WORKFLOW = REPO / ".github" / "workflows" / "docs-checks.yml"


def _step_script() -> str:
    steps = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["docs-checks"]["steps"]
    (step,) = [s for s in steps if s.get("name") == "test guard"]
    return step["run"]


def _run_step(tree: Path, branch: str) -> subprocess.CompletedProcess:
    env = {"PATH": "/usr/bin:/bin", "BRANCH": branch, "RUNNER_TEMP": str(tree)}
    return subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", _step_script()],
                          cwd=tree, env=env, capture_output=True, text=True)


def _tree(tmp_path: Path, guard_body: str) -> Path:
    tree = tmp_path / "tree"
    (tree / "scripts").mkdir(parents=True)
    (tree / "docs" / "retro").mkdir(parents=True)
    (tree / "scripts" / "test-guard.py").write_text(guard_body, encoding="utf-8")
    return tree


LOSS = ('import sys\nprint("tests: 2 at b, 1 now; checks: 3 at b, 2 now")\n'
        'print("LOST tests/x.py::test_a: the test is gone")\nsys.exit(1)\n')
CLEAN = 'print("tests: 1 at b, 1 now")\n'
CRASH = 'raise SystemExit("Traceback: boom")\n'
# The #574 review: a crash after a LOST line was waived, and so was any non-1 exit that printed one.
LOSS_THEN_CRASH = ('import sys\nprint("tests: 2 at b, 1 now")\nprint("LOST tests/x.py::test_a: the test is gone")\n'
                   'raise RuntimeError("crash after the report")\n')
LOSS_EXIT_2 = 'import sys\nprint("tests: 2 at b, 1 now")\nprint("LOST tests/x.py::test_a: gone")\nsys.exit(2)\n'
# The #574 review: 10,000 lost tests must not SIGPIPE the reader under pipefail.
LARGE_LOSS = ('import sys\nprint("tests: 10000 at b, 0 now")\n'
              'for i in range(10000):\n    print(f"LOST tests/x.py::test_{i}: the test is gone")\nsys.exit(1)\n')


def _cost(tree: Path, branch: str, record: dict) -> None:
    (tree / "docs" / "retro" / f"{branch.replace('/', '-')}.json").write_text(json.dumps(record), encoding="utf-8")


@pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")
def test_a_clean_guard_passes(tmp_path):
    assert _run_step(_tree(tmp_path, CLEAN), "plaktoz/x").returncode == 0


@pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")
def test_a_loss_with_no_recorded_reason_fails(tmp_path):
    tree = _tree(tmp_path, LOSS)
    r = _run_step(tree, "plaktoz/x")
    assert r.returncode == 1 and "records no reason" in r.stdout


@pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")
def test_a_loss_with_a_recorded_reason_is_waived_under_the_github_shell(tmp_path):
    """The #574 review's high finding: under `-e`, a bare `out=$(...)` that exits 1 ended the step before the waiver."""
    tree = _tree(tmp_path, LOSS)
    _cost(tree, "plaktoz/x", {"test_loss_allowed": "removes dead code"})
    r = _run_step(tree, "plaktoz/x")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "waived" in r.stdout


@pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")
@pytest.mark.parametrize("record", [{"test_loss_allowed": "  "}, {"test_loss_allowed": None}, {}])
def test_an_empty_or_missing_reason_does_not_waive(tmp_path, record):
    tree = _tree(tmp_path, LOSS)
    _cost(tree, "plaktoz/x", record)
    assert _run_step(tree, "plaktoz/x").returncode == 1


@pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")
def test_a_guard_crash_fails_even_when_a_reason_is_recorded(tmp_path):
    tree = _tree(tmp_path, CRASH)
    _cost(tree, "plaktoz/x", {"test_loss_allowed": "x"})
    r = _run_step(tree, "plaktoz/x")
    assert r.returncode == 1 and "failed to run" in r.stdout


@pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")
@pytest.mark.parametrize("guard", [LOSS_THEN_CRASH, LOSS_EXIT_2], ids=["loss-then-traceback", "loss-exit-2"])
def test_a_loss_line_followed_by_a_crash_is_not_waived(tmp_path, guard):
    """The #574 review: a LOST line alone is not a finished run. A crash after it, or an exit other than 1, fails."""
    tree = _tree(tmp_path, guard)
    _cost(tree, "plaktoz/x", {"test_loss_allowed": "a real reason"})
    r = _run_step(tree, "plaktoz/x")
    assert r.returncode == 1 and "failed to run to completion" in r.stdout


@pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")
def test_a_large_loss_report_is_read_without_a_broken_pipe_and_still_waived(tmp_path):
    tree = _tree(tmp_path, LARGE_LOSS)
    _cost(tree, "plaktoz/x", {"test_loss_allowed": "removes dead code"})
    r = _run_step(tree, "plaktoz/x")
    assert r.returncode == 0, r.stderr[-500:]
    assert "waived" in r.stdout
