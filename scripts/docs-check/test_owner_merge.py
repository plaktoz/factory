"""Tests for owner_merge.py. Run: python3 -m pytest scripts/docs-check/test_owner_merge.py"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from owner_merge import owner_reasons  # noqa: E402


def test_an_ordinary_change_merges_without_the_owner():
    assert owner_reasons(["factory/engine/factory_engine/gates.py", "docs/decisions.md", "docs/tasks.md",
                          "openspec/specs/process/spec.md", ".claude/skills/x/SKILL.md"]) == []


def test_a_schema_waits_for_the_owner():
    assert owner_reasons(["factory/schemas/run.schema.json"]) == [
        "factory/schemas/run.schema.json: a state file's schema is a data format other work reads"]


def test_the_rules_sessions_work_by_wait_for_the_owner():
    for path in ("AGENTS.md", "docs/vision.md", "scripts/docs-check/owner_merge.py", ".claude/settings.json",
                 ".claude/settings.local.json"):
        assert owner_reasons([path]) == [
            f"{path}: a rule or setting sessions work by; a session does not merge its own change to it"], path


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
                 "factory/launcher/package-lock.json", "factory/engine/requirements.txt", "requirements-dev.in",
                 "web/pnpm-lock.yaml", "go.mod", "Cargo.lock", "poetry.lock"):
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


def _repo(tmp_path):
    def git(*a):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=tmp_path, check=True,
                       capture_output=True)
    git("init", "-q", "-b", "main")
    (tmp_path / "docs" / "adr").mkdir(parents=True)
    (tmp_path / "docs" / "adr" / "2026-12-20-a.md").write_text("x\n")
    git("add", "."); git("commit", "-q", "-m", "base")
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    return git


def _run(tmp_path, *args):
    script = Path(__file__).with_name("owner_merge.py")
    return subprocess.run([sys.executable, "-I", str(script), *args], cwd=tmp_path, capture_output=True, text=True)


def test_moving_an_adr_out_of_its_folder_still_waits_for_the_owner(tmp_path):
    git = _repo(tmp_path)
    (tmp_path / "notes").mkdir()
    git("mv", "docs/adr/2026-12-20-a.md", "notes/a.md"); git("commit", "-q", "-m", "move")
    p = _run(tmp_path, "--base", "origin/main")
    assert p.returncode == 1, p.stdout
    assert "docs/adr/2026-12-20-a.md" in p.stdout


def test_an_ordinary_branch_exits_0_against_its_base(tmp_path):
    git = _repo(tmp_path)
    (tmp_path / "x.py").write_text("x = 1\n"); git("add", "x.py"); git("commit", "-q", "-m", "x")
    assert _run(tmp_path, "--base", "origin/main").returncode == 0


def test_a_base_git_cannot_find_exits_2_not_1(tmp_path):
    _repo(tmp_path)
    p = _run(tmp_path, "--base", "origin/nope")
    assert p.returncode == 2
    assert "git could not list" in p.stdout
