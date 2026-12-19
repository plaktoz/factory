"""Tests for owner_merge.py. Run: python3 -m pytest scripts/docs-check/test_owner_merge.py"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from owner_merge import owner_reasons  # noqa: E402


def test_an_ordinary_change_merges_without_the_owner():
    assert owner_reasons(["factory/engine/factory_engine/gates.py", "docs/decisions.md", "AGENTS.md"]) == []


def test_a_proposed_adr_waits_for_the_owner():
    assert owner_reasons(["docs/adr/2026-12-20-new-rule.md"]) == [
        "docs/adr/2026-12-20-new-rule.md: a proposed ADR is a question for the owner"]


def test_the_adr_folder_readme_is_not_an_adr():
    assert owner_reasons(["docs/adr/README.md"]) == []


def test_a_change_to_ci_or_the_issue_form_waits_for_the_owner():
    reasons = owner_reasons([".github/workflows/docs-checks.yml"])
    assert reasons == [".github/workflows/docs-checks.yml: CI, the issue form and repo settings are the owner's"]


def test_a_dependency_change_waits_for_the_owner():
    for path in ("factory/engine/pyproject.toml", "factory/engine/uv.lock", "factory/launcher/package.json",
                 "factory/launcher/package-lock.json", "factory/engine/requirements.txt"):
        assert owner_reasons([path]) == [f"{path}: a dependency change is a stop trigger"], path


def test_every_reason_is_reported_not_only_the_first():
    assert len(owner_reasons(["docs/adr/2026-12-20-a.md", ".github/x.yml", "a/pyproject.toml"])) == 3


def test_the_command_exits_1_and_names_the_paths_when_the_owner_must_merge():
    script = Path(__file__).with_name("owner_merge.py")
    p = subprocess.run([sys.executable, "-I", str(script), "--paths", "docs/adr/2026-12-20-a.md", "src/x.py"],
                       capture_output=True, text=True)
    assert p.returncode == 1
    assert "docs/adr/2026-12-20-a.md" in p.stdout
    p = subprocess.run([sys.executable, "-I", str(script), "--paths", "src/x.py"], capture_output=True, text=True)
    assert p.returncode == 0, p.stdout
