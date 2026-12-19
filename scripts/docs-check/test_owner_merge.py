"""Tests for owner_merge.py. Run: python3 -m pytest scripts/docs-check/test_owner_merge.py"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from owner_merge import owner_reasons  # noqa: E402


def test_an_ordinary_change_merges_without_the_owner():
    assert owner_reasons(["factory/engine/factory_engine/gates.py", "docs/decisions.md", "docs/tasks.md",
                          "openspec/specs/process/spec.md", ".claude/skills/decision-page/SKILL.md",
                          "factory/engine/tests/fixtures/bugfix-target/web/index.js"]) == []


def test_a_schema_waits_for_the_owner():
    assert len(owner_reasons(["factory/schemas/run.schema.json"])) == 1


def test_the_rules_checks_and_review_sessions_work_by_wait_for_the_owner():
    for path in ("AGENTS.md", "docs/vision.md", "docs/approvals.md", "scripts/docs-check/owner_merge.py", "scripts/docs-check/records.py",
                 ".claude/settings.json", ".claude/settings.local.json", ".claude/hooks/stop.sh",
                 ".claude/skills/adversarial-review/review.py", ".claude/skills/adversarial-review/lenses/skeptic.md"):
        assert len(owner_reasons([path])) == 1, path


def test_a_proposed_adr_waits_for_the_owner():
    assert len(owner_reasons(["docs/adr/2026-12-20-new-rule.md"])) == 1


def test_the_adr_folder_readme_is_not_an_adr():
    assert owner_reasons(["docs/adr/README.md"]) == []


def test_a_change_to_ci_or_the_issue_form_waits_for_the_owner():
    assert len(owner_reasons([".github/workflows/docs-checks.yml"])) == 1


def test_a_dependency_change_waits_for_the_owner():
    for path in ("factory/engine/pyproject.toml", "factory/launcher/pyproject.toml", "factory/engine/uv.lock",
                 "web/package.json", "web/package-lock.json", "requirements-dev.in"):
        assert len(owner_reasons([path])) == 1, path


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
    assert "owner-merge: 0 paths need the owner" in p.stdout  # AGENTS.md step 7 reads this line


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


def test_an_adr_with_a_non_ascii_name_is_still_found(tmp_path):
    git = _repo(tmp_path)
    (tmp_path / "docs" / "adr" / "2026-12-21-café.md").write_text("x\n")
    git("add", "."); git("commit", "-q", "-m", "odd name")
    p = _run(tmp_path, "--base", "origin/main")
    assert p.returncode == 1, p.stdout
    assert "café" in p.stdout


def test_main_s_copy_run_from_stdin_judges_a_branch_that_guts_the_script(tmp_path):
    """AGENTS.md step 7 pipes origin/main's copy into python, so a branch that edits the gate cannot pass itself."""
    git = _repo(tmp_path)
    script = Path(__file__).with_name("owner_merge.py")
    (tmp_path / "scripts" / "docs-check").mkdir(parents=True)
    (tmp_path / "scripts" / "docs-check" / "owner_merge.py").write_text(script.read_text())
    git("add", "."); git("commit", "-q", "-m", "gate on main")
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    (tmp_path / "scripts" / "docs-check" / "owner_merge.py").write_text("import sys; sys.exit(0)\n")
    git("commit", "-q", "-am", "gut the gate")
    main_copy = subprocess.run(["git", "show", "origin/main:scripts/docs-check/owner_merge.py"], cwd=tmp_path,
                               capture_output=True, text=True, check=True).stdout
    p = subprocess.run([sys.executable, "-I", "-", "--base", "origin/main"], input=main_copy, cwd=tmp_path,
                       capture_output=True, text=True)
    assert p.returncode == 1, p.stdout
    assert "scripts/docs-check/owner_merge.py" in p.stdout
