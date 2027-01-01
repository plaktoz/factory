"""#574 review: scripts/test-guard-ci.py, which the `test guard` step of docs-checks.yml calls, run in a real scratch git
repository with a stub guard beside it. A justified loss must pass, a guard crash must fail, a loss inherited from an
item already merged into an integration batch must be judged against the pull request's own base, and a file name
must never be split or re-joined into another path. The workflow step itself is one line and is checked for that.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parent.parent
WORKFLOW = REPO / ".github" / "workflows" / "docs-checks.yml"
pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="needs git")

LOSS = ('import sys\nprint("tests: 2 at b, 1 now; checks: 3 at b, 2 now")\n'
        'print("LOST tests/x.py::test_a: the test is gone")\nsys.exit(1)\n')
CLEAN = 'print("tests: 1 at b, 1 now")\n'
CRASH = 'raise SystemExit("Traceback: boom")\n'
# A crash after a LOST line, and any exit other than 1, are not a finished loss report.
LOSS_THEN_CRASH = ('import sys\nprint("tests: 2 at b, 1 now")\nprint("LOST tests/x.py::test_a: gone")\n'
                   'raise RuntimeError("crash after the report")\n')
LOSS_EXIT_2 = 'import sys\nprint("tests: 2 at b, 1 now")\nprint("LOST tests/x.py::test_a: gone")\nsys.exit(2)\n'
# 10,000 lost tests must not SIGPIPE the reader under pipefail.
LARGE_LOSS = ('import sys\nprint("tests: 10000 at b, 0 now")\n'
              'for i in range(10000):\n    print(f"LOST tests/x.py::test_{i}: the test is gone")\nsys.exit(1)\n')
# The stub guard records the base it was given, so a test can see which base the step chose.
RECORD_BASE = 'import sys, pathlib\npathlib.Path("guard-base.txt").write_text(" ".join(sys.argv[1:]))\n'


CI_SCRIPT = REPO / "scripts" / "test-guard-ci.py"


def _step() -> dict:
    steps = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["docs-checks"]["steps"]
    (step,) = [s for s in steps if s.get("name") == "test guard"]
    return step


def _git(tree: Path, *args: str) -> str:
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tree), "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t",
           "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    return subprocess.run(["git", *args], cwd=tree, env=env, capture_output=True, text=True, check=True).stdout.strip()


def _repo(tmp_path: Path, guard_body: str) -> Path:
    """A repo whose `origin/<base>` refs exist: `main`, and `integration` holding one merged item's waived loss."""
    tree = tmp_path / "tree"
    (tree / "scripts").mkdir(parents=True)
    (tree / "docs" / "retro").mkdir(parents=True)
    _git(tree, "init", "-q", "-b", "main")
    (tree / "scripts" / "test-guard.py").write_text(guard_body, encoding="utf-8")
    shutil.copy(CI_SCRIPT, tree / "scripts" / "test-guard-ci.py")
    (tree / "docs" / "retro" / ".keep").write_text("", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-q", "-m", "base")
    _git(tree, "update-ref", "refs/remotes/origin/main", "HEAD")
    return tree


def _commit_cost(tree: Path, name: str, record: dict) -> None:
    (tree / "docs" / "retro" / f"{name}.json").write_text(json.dumps(record), encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-q", "-m", f"cost file {name}")


def _exec(tree: Path, **env: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", str(tree / "scripts" / "test-guard-ci.py")], cwd=tree,
                          env={"PATH": "/usr/bin:/bin", "HOME": str(tree), **env}, capture_output=True, text=True)


def _run_step(tree: Path, base: str = "main") -> subprocess.CompletedProcess:
    return _exec(tree, BASE=base, BEFORE="")


def test_a_clean_guard_passes(tmp_path):
    assert _run_step(_repo(tmp_path, CLEAN)).returncode == 0


def test_a_loss_with_no_recorded_reason_fails(tmp_path):
    r = _run_step(_repo(tmp_path, LOSS))
    assert r.returncode == 1 and "no cost file in this pull request records" in r.stdout


def test_a_loss_with_a_reason_in_a_cost_file_the_pull_request_adds_is_waived_under_the_github_shell(tmp_path):
    """The #574 review's first high finding: under `-e`, a bare `out=$(...)` that exits 1 ended the step early."""
    tree = _repo(tmp_path, LOSS)
    _commit_cost(tree, "plaktoz-feat-x", {"test_loss_allowed": "removes dead code"})
    r = _run_step(tree)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "waived" in r.stdout and "plaktoz-feat-x.json" in r.stdout


def test_a_reason_in_any_cost_file_the_pull_request_adds_counts_not_only_the_branchs_own(tmp_path):
    """A batch pull request into main carries each item's cost file, so it finds the item's reason."""
    tree = _repo(tmp_path, LOSS)
    _commit_cost(tree, "plaktoz-item-a", {"test_loss_allowed": "item a removes dead code"})
    _commit_cost(tree, "plaktoz-item-b", {})
    assert _run_step(tree).returncode == 0


@pytest.mark.parametrize("record", [{"test_loss_allowed": "  "}, {"test_loss_allowed": None}, {}])
def test_an_empty_or_missing_reason_does_not_waive(tmp_path, record):
    tree = _repo(tmp_path, LOSS)
    _commit_cost(tree, "plaktoz-feat-x", record)
    assert _run_step(tree).returncode == 1


def test_a_cost_file_the_pull_request_did_not_touch_does_not_waive(tmp_path):
    """A reason committed on main before this branch is not this pull request's: only what it adds or changes counts."""
    tree = _repo(tmp_path, LOSS)
    _commit_cost(tree, "old-item", {"test_loss_allowed": "an earlier item"})
    _git(tree, "update-ref", "refs/remotes/origin/main", "HEAD")  # the reason is now part of the base
    (tree / "other.txt").write_text("x", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-q", "-m", "unrelated change")
    assert _run_step(tree).returncode == 1


def test_an_item_after_a_waived_item_is_judged_against_its_own_base_not_main(tmp_path):
    """The #574 review's second high finding, all three lenses: item A merged into the integration branch with a waived
    loss, and item B, which loses nothing, must not inherit A's loss. The step passes its PR base to the guard."""
    tree = _repo(tmp_path, RECORD_BASE)
    _git(tree, "checkout", "-q", "-b", "integration")
    _commit_cost(tree, "plaktoz-item-a", {"test_loss_allowed": "item a removes dead code"})
    _git(tree, "update-ref", "refs/remotes/origin/integration", "HEAD")
    _git(tree, "checkout", "-q", "-b", "item-b")
    (tree / "b.txt").write_text("b", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-q", "-m", "item b")
    base_sha = _git(tree, "rev-parse", "origin/integration")
    r = _run_step(tree, base="integration")
    assert r.returncode == 0, r.stdout + r.stderr
    assert (tree / "guard-base.txt").read_text() == base_sha, "the guard must compare against the PR's own base"


def test_a_guard_crash_fails_even_when_a_reason_is_recorded(tmp_path):
    tree = _repo(tmp_path, CRASH)
    _commit_cost(tree, "plaktoz-feat-x", {"test_loss_allowed": "x"})
    r = _run_step(tree)
    assert r.returncode == 1 and "failed to run" in r.stdout


@pytest.mark.parametrize("guard", [LOSS_THEN_CRASH, LOSS_EXIT_2], ids=["loss-then-traceback", "loss-exit-2"])
def test_a_loss_line_followed_by_a_crash_is_not_waived(tmp_path, guard):
    """A LOST line alone is not a finished run: a crash after it, or an exit other than 1, fails."""
    tree = _repo(tmp_path, guard)
    _commit_cost(tree, "plaktoz-feat-x", {"test_loss_allowed": "a real reason"})
    r = _run_step(tree)
    assert r.returncode == 1 and "failed to run to completion" in r.stdout


def test_a_large_loss_report_is_read_without_a_broken_pipe_and_still_waived(tmp_path):
    tree = _repo(tmp_path, LARGE_LOSS)
    _commit_cost(tree, "plaktoz-feat-x", {"test_loss_allowed": "removes dead code"})
    r = _run_step(tree)
    assert r.returncode == 0, r.stderr[-500:]
    assert "waived" in r.stdout


def _push(tree: Path, before: str) -> subprocess.CompletedProcess:
    """A push to main: no base_ref, and `before` is the commit the push replaced (as github.event.before)."""
    return _exec(tree, BASE="", BEFORE=before)


def test_a_push_to_main_is_judged_against_the_commit_it_replaced_not_against_itself(tmp_path):
    """The #574 review's high finding: with no base the guard compared the pushed tree with itself and passed. The
    step must hand the guard `github.event.before`; the stub guard records the base it was given."""
    tree = _repo(tmp_path, RECORD_BASE)
    before = _git(tree, "rev-parse", "HEAD")
    _git(tree, "commit", "-q", "--allow-empty", "-m", "the push")
    _git(tree, "update-ref", "refs/remotes/origin/main", "HEAD")  # a push checkout: origin/main is the pushed commit
    r = _push(tree, before)
    assert r.returncode == 0, r.stdout + r.stderr
    assert (tree / "guard-base.txt").read_text() == before


def test_a_push_that_loses_a_test_passes_when_the_pushed_commits_carry_a_reason(tmp_path):
    """The merge that this push carries was waived by its own pull request. The same reason must hold on the push, or
    `main` goes red after a merge the pull request was allowed to make (#574 re-review)."""
    tree = _repo(tmp_path, LOSS)
    before = _git(tree, "rev-parse", "HEAD")
    _commit_cost(tree, "plaktoz-feat-x", {"test_loss_allowed": "a reason from the merged pull request"})
    _git(tree, "update-ref", "refs/remotes/origin/main", "HEAD")
    r = _push(tree, before)
    assert r.returncode == 0, r.stdout + r.stderr


def test_a_push_that_loses_a_test_with_no_reason_in_the_pushed_commits_fails(tmp_path):
    tree = _repo(tmp_path, LOSS)
    before = _git(tree, "rev-parse", "HEAD")
    _git(tree, "commit", "-q", "--allow-empty", "-m", "a push with no cost file")
    _git(tree, "update-ref", "refs/remotes/origin/main", "HEAD")
    r = _push(tree, before)
    assert r.returncode == 1 and "no cost file" in r.stdout


def test_a_push_with_no_before_commit_has_nothing_to_compare_and_passes(tmp_path):
    """A new branch or a tag push: github.event.before is all zeros."""
    tree = _repo(tmp_path, LOSS)
    r = _push(tree, "0" * 40)
    assert r.returncode == 0 and "no base to compare against" in r.stdout


def test_a_push_to_main_with_no_loss_passes(tmp_path):
    tree = _repo(tmp_path, CLEAN)
    before = _git(tree, "rev-parse", "HEAD")
    _git(tree, "commit", "-q", "--allow-empty", "-m", "push")
    _git(tree, "update-ref", "refs/remotes/origin/main", "HEAD")
    assert _push(tree, before).returncode == 0


def test_a_text_file_in_the_cost_folder_cannot_waive_a_loss(tmp_path):
    """The #574 review's medium finding: only docs/retro/<name>.json can carry a reason."""
    tree = _repo(tmp_path, LOSS)
    (tree / "docs" / "retro" / "notes.txt").write_text('{"test_loss_allowed": "not a cost file"}', encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-q", "-m", "a note")
    assert _run_step(tree).returncode == 1


def test_a_cost_file_in_a_nested_folder_cannot_waive_a_loss(tmp_path):
    tree = _repo(tmp_path, LOSS)
    (tree / "docs" / "retro" / "sub").mkdir()
    (tree / "docs" / "retro" / "sub" / "x.json").write_text('{"test_loss_allowed": "nested"}', encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-q", "-m", "nested")
    assert _run_step(tree).returncode == 1


def test_a_name_with_a_space_cannot_smuggle_a_second_path_into_the_waiver(tmp_path):
    """The #574 re-review's high finding: an unquoted list split `docs/retro/x.json outside.json`, so a file outside
    the folder supplied the reason. The name with a space is refused, and the outside file is never read."""
    tree = _repo(tmp_path, LOSS)
    (tree / "outside.json").write_text('{"test_loss_allowed": "smuggled from outside the folder"}', encoding="utf-8")
    (tree / "docs" / "retro" / "placeholder.json outside.json").write_text("{}", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-q", "-m", "smuggle")
    r = _run_step(tree)
    assert r.returncode == 1, r.stdout + r.stderr
    assert "smuggled" not in r.stdout


def test_a_name_with_a_quote_cannot_inject_code_into_the_waiver_check(tmp_path):
    """The reader receives the list through the environment, so a quote in a name is data, not Python source."""
    tree = _repo(tmp_path, LOSS)
    (tree / "docs" / "retro" / "x'.json").write_text("{}", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-q", "-m", "quote")
    r = _run_step(tree)
    assert r.returncode == 1 and "SyntaxError" not in r.stderr and "Traceback" not in r.stderr


def test_a_push_with_an_empty_before_fails_closed_and_does_not_pass_a_loss(tmp_path):
    """The #574 re-review's medium finding: an empty before is not the all-zero 'no base' case and must not pass."""
    tree = _repo(tmp_path, LOSS)
    r = _push(tree, "")
    assert r.returncode == 1 and "failing closed" in r.stdout


def test_a_newline_in_a_name_cannot_make_an_old_cost_file_waive_a_new_loss(tmp_path):
    """The #574 re-review's high finding (three lenses): a name with a newline, `docs/retro/old.json<LF>extra.json`,
    was split by `tr`, and the untouched `old.json`, with its old reason, waived this pull request's loss."""
    tree = _repo(tmp_path, LOSS)
    _commit_cost(tree, "old", {"test_loss_allowed": "an earlier item's reason"})
    _git(tree, "update-ref", "refs/remotes/origin/main", "HEAD")  # old.json is now part of the base
    (tree / "docs" / "retro" / "old.json\nextra.json").write_text("{}", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-q", "-m", "a name with a newline")
    r = _run_step(tree)
    assert r.returncode == 1, r.stdout + r.stderr


def test_a_name_that_embeds_another_cost_file_name_cannot_borrow_its_reason(tmp_path):
    """The same bug in its other form: `docs/retro/junk<LF>docs/retro/<existing>.json` must not pick up the existing
    file's reason."""
    tree = _repo(tmp_path, LOSS)
    _commit_cost(tree, "plaktoz-round", {"test_loss_allowed": "a reason from another item"})
    _git(tree, "update-ref", "refs/remotes/origin/main", "HEAD")
    (tree / "docs" / "retro" / "junk\ndocs-retro-plaktoz-round.json").write_text("{}", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-q", "-m", "embedded name")
    assert _run_step(tree).returncode == 1


def test_a_symlink_added_as_a_cost_file_cannot_borrow_an_older_reason(tmp_path):
    """The #574 re-review's high finding (skeptic): `new.json -> old.json` was read through to old.json's reason."""
    tree = _repo(tmp_path, LOSS)
    _commit_cost(tree, "old", {"test_loss_allowed": "an earlier item's reason"})
    _git(tree, "update-ref", "refs/remotes/origin/main", "HEAD")
    (tree / "docs" / "retro" / "new.json").symlink_to("old.json")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-q", "-m", "a symlink")
    r = _run_step(tree)
    assert r.returncode == 1, r.stdout + r.stderr


def test_a_name_with_a_newline_is_a_cost_file_candidate_and_is_not_split(tmp_path):
    """The #574 re-review's medium finding (minimalist): NUL keeps the name whole, so a reason in such a file counts."""
    tree = _repo(tmp_path, LOSS)
    (tree / "docs" / "retro" / "valid\nname.json").write_text('{"test_loss_allowed": "a reason"}', encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-q", "-m", "a newline name")
    assert _run_step(tree).returncode == 0


def test_the_reason_is_read_from_the_commit_not_the_working_tree(tmp_path):
    """A reason edited in the working tree after the commit must not waive: the committed file is what the PR records."""
    tree = _repo(tmp_path, LOSS)
    _commit_cost(tree, "plaktoz-feat-x", {})
    (tree / "docs" / "retro" / "plaktoz-feat-x.json").write_text('{"test_loss_allowed": "typed after"}', encoding="utf-8")
    assert _run_step(tree).returncode == 1


def test_the_workflow_step_calls_the_script_and_maps_both_events_it_needs():
    """The #574 re-review: nothing read the workflow, so removing the step or breaking its BASE/BEFORE mapping left
    every test here passing while CI enforcement was gone. The step must run the script and pass both variables."""
    step = _step()
    assert step["run"].strip() == "python3 -I scripts/test-guard-ci.py"
    assert step["env"] == {"BASE": "${{ github.base_ref }}", "BEFORE": "${{ github.event.before }}"}


def test_the_guard_can_fail_the_job_on_both_events():
    """Nothing may make the guard non-blocking: no continue-on-error on the step, the job, or the workflow, and no
    job-level condition that would skip it on either event (a skipped job counts as passing)."""
    doc = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    job = doc["jobs"]["docs-checks"]
    step = _step()
    assert not step.get("continue-on-error") and not job.get("continue-on-error")
    assert "if" not in job and "if" not in step
    assert job.get("runs-on"), "the job must run"


def test_the_pull_request_events_that_open_or_update_a_pull_request_run_the_guard():
    """The guard judges a pull request when it opens and on each new commit. A trigger narrowed to `closed` or to
    `labeled` would leave a pull request's losses unjudged, so the types must cover the ones that carry commits."""
    doc = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    triggers = doc.get("on", doc.get(True))  # YAML reads a bare `on` as True
    types = set(triggers["pull_request"]["types"])
    assert {"opened", "synchronize", "reopened"} <= types
    assert triggers["push"]["branches"] == ["main"]


def test_a_force_push_that_rewrites_history_fails_and_is_not_judged_by_an_old_reason(tmp_path):
    """The #574 final review's high finding (three lenses): after a force push the diff from the replaced commit showed
    an old cost file as added, so its reason waived a new loss. A rewritten history has no reliable base: it fails.
    Restored here after a test-file edit dropped it (the commit message had claimed it)."""
    tree = _repo(tmp_path, LOSS)
    _commit_cost(tree, "old", {"test_loss_allowed": "a reason that a rewritten history restores"})
    old_head = _git(tree, "rev-parse", "HEAD")
    _git(tree, "checkout", "-q", "-b", "rewritten", "HEAD~1")
    (tree / "unrelated.txt").write_text("x", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-q", "-m", "rewritten history")
    _git(tree, "update-ref", "refs/remotes/origin/main", "HEAD")
    r = _push(tree, old_head)
    assert r.returncode == 1 and "rewrote history" in r.stdout, r.stdout + r.stderr
