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


def _batch(tmp_path):
    """main, and an integration branch holding a merged item that changed CI; both also as origin/ refs."""
    git = _repo(tmp_path)
    git("checkout", "-q", "-b", "integration-2026-12-20")
    (tmp_path / ".github").mkdir()
    (tmp_path / ".github" / "ci.yml").write_text("x\n"); git("add", "."); git("commit", "-q", "-m", "first item")
    git("update-ref", "refs/remotes/origin/integration-2026-12-20", "HEAD")
    return git


def _commit(tmp_path, git, path, start=None):
    if start:
        git("checkout", "-q", "-b", f"b{len(list(tmp_path.rglob('*')))}", start)
    (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / path).write_text(f"{path}\n"); git("add", "."); git("commit", "-q", "-m", f"change {path}")


def _ci(tmp_path, git):
    """Check out what CI checks out, the pull request merged onto the batch, and run main's check on it."""
    git("branch", "-f", "pr", "HEAD")
    git("checkout", "-q", "--detach", "origin/integration-2026-12-20")
    git("merge", "-q", "--no-ff", "-m", "merge ref", "pr")
    return _run(tmp_path, "--item", "origin/integration-2026-12-20")


def _main_gains(tmp_path, git, path):
    git("checkout", "-q", "main")
    _commit(tmp_path, git, path)
    git("update-ref", "refs/remotes/origin/main", "HEAD")


def test_a_flagged_item_passes_and_names_only_its_own_paths(tmp_path):
    git = _batch(tmp_path)
    _commit(tmp_path, git, "AGENTS.md", start="origin/main")
    p = _ci(tmp_path, git)
    assert p.returncode == 0, p.stdout
    assert "AGENTS.md" in p.stdout and ".github/ci.yml" not in p.stdout


def test_a_low_risk_item_fails_because_it_belongs_on_main(tmp_path):
    git = _batch(tmp_path)
    _commit(tmp_path, git, "x.py", start="origin/main")
    p = _ci(tmp_path, git)
    assert p.returncode == 1, p.stdout
    assert "goes to `main`" in p.stdout
    assert "0 paths need the owner" not in p.stdout  # AGENTS.md step 7 reads that line as low risk


def test_low_risk_work_cut_from_the_batch_fails_though_it_carries_the_batch_s_flagged_paths(tmp_path):
    git = _batch(tmp_path)
    _commit(tmp_path, git, "x.py", start="origin/integration-2026-12-20")
    assert _ci(tmp_path, git).returncode == 1


def test_an_owner_only_path_main_gained_while_the_batch_was_behind_is_not_the_item_s(tmp_path):
    """A stop-trigger ADR goes straight to main, so main can gain an owner-only path the batch lacks."""
    git = _batch(tmp_path)
    _main_gains(tmp_path, git, "docs/adr/2026-12-21-x.md")
    _commit(tmp_path, git, "x.py", start="origin/main")
    p = _ci(tmp_path, git)
    assert p.returncode == 1, p.stdout
    assert "docs/adr" not in p.stdout


def test_a_catch_up_that_only_merges_main_into_the_batch_passes(tmp_path):
    git = _batch(tmp_path)
    _main_gains(tmp_path, git, "docs/adr/2026-12-21-x.md")
    git("checkout", "-q", "-b", "catch-up", "origin/integration-2026-12-20")
    git("merge", "-q", "--no-ff", "-m", "merge origin/main", "origin/main")
    p = _ci(tmp_path, git)
    assert p.returncode == 0, p.stdout
    assert "catch-up" in p.stdout


def test_a_catch_up_that_also_edits_a_file_is_classified_by_that_edit(tmp_path):
    git = _batch(tmp_path)
    _main_gains(tmp_path, git, "docs/adr/2026-12-21-x.md")
    git("checkout", "-q", "-b", "catch-up", "origin/integration-2026-12-20")
    git("merge", "-q", "--no-ff", "-m", "merge origin/main", "origin/main")
    _commit(tmp_path, git, "docs/retro/catch-up.json")
    p = _ci(tmp_path, git)
    assert p.returncode == 1, p.stdout
    assert "catch-up" not in p.stdout


def test_an_unknown_batch_exits_2(tmp_path):
    _batch(tmp_path)
    assert _run(tmp_path, "--item", "origin/nope").returncode == 2


def test_low_risk_work_cut_from_a_batch_behind_main_is_not_flagged_for_lacking_main_s_paths(tmp_path):
    git = _batch(tmp_path)
    _main_gains(tmp_path, git, "docs/adr/2026-12-21-x.md")
    _commit(tmp_path, git, "x.py", start="origin/integration-2026-12-20")
    p = _ci(tmp_path, git)
    assert p.returncode == 1, p.stdout
    assert "docs/adr" not in p.stdout


def test_an_item_run_on_a_branch_that_is_not_a_merge_onto_the_batch_fails_closed(tmp_path):
    """A stale merge ref, or a local run on the item branch: the batch's paths would read as the item's, and pass."""
    git = _batch(tmp_path)
    _commit(tmp_path, git, "x.py", start="origin/main")
    p = _run(tmp_path, "--item", "origin/integration-2026-12-20")
    assert p.returncode == 2, p.stdout
    assert "not a merge onto" in p.stdout


def test_a_batch_that_moved_after_ci_built_the_merge_ref_still_classifies_the_item_alone(tmp_path):
    """CI checks out the event's merge ref but fetches the batch as it is later; a rerun keeps the old ref."""
    git = _batch(tmp_path)
    _commit(tmp_path, git, "x.py", start="origin/main")
    git("branch", "-f", "pr", "HEAD")
    git("checkout", "-q", "--detach", "origin/integration-2026-12-20")
    git("merge", "-q", "--no-ff", "-m", "merge ref", "pr")
    ref = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tmp_path, capture_output=True, text=True).stdout.strip()
    _commit(tmp_path, git, "AGENTS.md", start="origin/integration-2026-12-20")
    git("update-ref", "refs/remotes/origin/integration-2026-12-20", "HEAD")
    git("checkout", "-q", "--detach", ref)
    p = _run(tmp_path, "--item", "origin/integration-2026-12-20")
    assert p.returncode == 1, p.stdout
    assert "AGENTS.md" not in p.stdout


def _batch_conflicting_with_main(tmp_path):
    """The batch and main both changed a low-risk file the same place, so they no longer merge."""
    git = _batch(tmp_path)
    git("checkout", "-q", "integration-2026-12-20")
    (tmp_path / "spec.md").write_text("batch\n"); git("add", "."); git("commit", "-q", "-m", "batch edits spec")
    git("update-ref", "refs/remotes/origin/integration-2026-12-20", "HEAD")
    git("checkout", "-q", "main")
    (tmp_path / "spec.md").write_text("main\n"); git("add", "."); git("commit", "-q", "-m", "main edits spec")
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    git("checkout", "-q", "-b", "catch-up", "origin/integration-2026-12-20")
    # It conflicts, so it is run without check; the identity is still needed, or a runner with none refuses the merge
    # before it records MERGE_HEAD and the commit below has no merge to finish.
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "merge", "-q", "origin/main"], cwd=tmp_path,
                   capture_output=True)
    (tmp_path / "spec.md").write_text("batch and main\n")
    git("add", "."); git("commit", "-q", "--no-edit")
    return git


def test_a_catch_up_that_resolves_a_conflict_between_the_batch_and_main_passes(tmp_path):
    git = _batch_conflicting_with_main(tmp_path)
    p = _ci(tmp_path, git)
    assert p.returncode == 0, p.stdout
    assert "catch-up" in p.stdout


def test_a_resolving_catch_up_that_also_edits_another_file_is_classified_by_that_edit(tmp_path):
    git = _batch_conflicting_with_main(tmp_path)
    _commit(tmp_path, git, "x.py")
    p = _ci(tmp_path, git)
    assert p.returncode == 1, p.stdout


def test_an_item_onto_a_batch_that_conflicts_with_main_exits_2(tmp_path):
    """Its owner resolves the batch first (the catch-up above); until then the item cannot be told apart."""
    git = _batch_conflicting_with_main(tmp_path)
    base = subprocess.run(["git", "merge-base", "origin/main", "origin/integration-2026-12-20"], cwd=tmp_path,
                          capture_output=True, text=True).stdout.strip()
    _commit(tmp_path, git, "AGENTS.md", start=base)
    assert _ci(tmp_path, git).returncode == 2

