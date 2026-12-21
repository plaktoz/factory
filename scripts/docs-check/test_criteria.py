"""criteria.py reads openspec/specs and counts the criteria it reads.

A converted criterion is a requirement with a `**Test:**` path, or with a reason on its `none` line.
"""
import pathlib, re, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
CRIT = HERE / "criteria.py"


def run(root):
    out = subprocess.run([sys.executable, "-I", str(CRIT), str(root)], capture_output=True, text=True)
    return out.returncode, out.stdout


def spec(root, name, body):
    d = root / "openspec" / "specs" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "spec.md").write_text(body)


def test_a_requirement_with_a_test_path_is_ticked():
    with tempfile.TemporaryDirectory() as t:
        root = pathlib.Path(t)
        spec(root, "x", "## Requirements\n\n### Requirement: A\nSHALL.\n\n#### Scenario: S\n- **Test:** factory/engine/tests/a.py::test_a\n")
        code, out = run(root)
        assert "ticked 1" in out and "open 0" in out, out


def test_a_skill_test_file_is_a_test_path():
    """A skill's own test file (`.claude/skills/<skill>/test_*.py`) is evidence, as CI runs every one of them."""
    with tempfile.TemporaryDirectory() as t:
        root = pathlib.Path(t)
        spec(root, "x", "## Requirements\n\n### Requirement: A\nSHALL.\n\n#### Scenario: S\n"
                        "- **Test:** .claude/skills/winston-wolf/test_run.py::test_a\n")
        code, out = run(root)
        assert "ticked 1" in out and "open 0" in out and code == 0, out


def test_an_open_criterion_that_gives_its_reason_passes_the_check():
    """The source's rule: a criterion that cannot be ticked says why (`none, because ...`), and that passes."""
    with tempfile.TemporaryDirectory() as t:
        root = pathlib.Path(t)
        spec(root, "x", "## Requirements\n\n### Requirement: A\nSHALL.\n\n#### Scenario: S\n- **Test:** none, because later\n")
        code, out = run(root)
        assert "open 1" in out and "0 open without a reason" in out and code == 0, out


def test_an_open_criterion_with_no_reason_fails_the_check():
    with tempfile.TemporaryDirectory() as t:
        root = pathlib.Path(t)
        spec(root, "x", "## Requirements\n\n### Requirement: A\nSHALL.\n\n#### Scenario: S\n- **WHEN** w\n")
        code, out = run(root)
        assert code == 1 and "1 open without a reason" in out, out
