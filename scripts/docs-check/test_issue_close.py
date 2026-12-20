"""issue_close.py: a merged pull request whose title names an open issue is a problem. Run: python3 -m pytest scripts/docs-check/test_issue_close.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import issue_close  # noqa: E402
from issue_close import open_issue_problems  # noqa: E402


def pr(number, title, merged="2026-11-22T00:22:26Z"):
    return {"number": number, "title": title, "mergedAt": merged}


def test_a_merged_pr_whose_title_names_an_open_issue_is_reported_with_the_fix():
    problems = open_issue_problems([pr(96, "gc frees worktrees (pilot #86)")], {86})
    assert len(problems) == 1 and "PR #96" in problems[0] and "#86" in problems[0] and "Refs #86" in problems[0]


def test_a_closed_issue_is_not_reported():
    assert open_issue_problems([pr(99, "Stop a task after crashes (#87)")], {12}) == []


def test_an_issue_named_only_in_the_body_is_not_read():
    # the body of PR 96 names #87, which it only touched; the check reads titles, so it has nothing to see
    assert open_issue_problems([pr(96, "gc frees worktrees")], {87}) == []


def test_a_pr_merged_before_the_rule_is_exempt():
    assert open_issue_problems([pr(71, "Stream logs (#56)", merged="2026-11-21T10:57:00Z")], {56}) == []


def test_two_issues_in_one_title_are_each_reported_once():
    problems = open_issue_problems([pr(5, "Fix #3, #4 and #3 again")], {3, 4})
    assert [("#3" in p, "#4" in p) for p in problems] == [(True, False), (False, True)]


def issue(number, created="2026-12-01T09:00:00Z"):
    return {"number": number, "createdAt": created}


def row(number, title, merged="2026-12-05T10:00:00Z", updated=None, base="main", sha="0" * 40):
    """One pull request as the REST list prints it (closed; `merged` None when closed unmerged)."""
    return {"number": number, "title": title, "merged_at": merged, "updated_at": updated or merged or "2026-12-05T10:00:00Z",
            "base": {"ref": base}, "merge_commit_sha": sha}


def fake_gh(issues, pages, asked=None):
    """gh that answers `issue list` with issues and `api ...&page=N` with pages[N-1] (an empty page past the end)."""
    def gh(args, cwd):
        if asked is not None:
            asked.append(args)
        if args[0] == "issue":
            return (issues, None) if issues is not None else (None, "exited 4")
        n = int(args[1].rsplit("page=", 1)[1])
        page = pages[n - 1] if n <= len(pages) else []
        return (page, None) if page is not None else (None, "timed out after 20s")
    return gh


def test_fetch_says_why_it_skipped_when_gh_cannot_answer(monkeypatch):
    monkeypatch.setattr(issue_close, "_gh", fake_gh(None, []))
    assert issue_close.fetch(".") == (None, "gh could not list the open issues (exited 4)")
    monkeypatch.setattr(issue_close, "_gh", fake_gh([issue(2)], [None]))
    assert issue_close.fetch(".") == (None, "gh could not list the merged pull requests (timed out after 20s)")


def test_gh_names_a_timeout_apart_from_a_failed_command(monkeypatch):
    import subprocess
    def slow(*a, **k):
        raise subprocess.TimeoutExpired("gh", 20)
    monkeypatch.setattr(issue_close.subprocess, "run", slow)
    assert issue_close._gh(["issue", "list"], ".") == (None, "timed out after 20s")
    def bad(*a, **k):
        raise subprocess.CalledProcessError(4, "gh")
    monkeypatch.setattr(issue_close.subprocess, "run", bad)
    assert issue_close._gh(["issue", "list"], ".") == (None, "exited 4")


def test_fetch_pairs_the_merged_prs_with_the_open_issue_numbers(monkeypatch):
    monkeypatch.setattr(issue_close, "_gh", fake_gh([issue(2), issue(9)], [[row(1, "x (#2)")]]))
    assert issue_close.fetch(".") == (([pr(1, "x (#2)", merged="2026-12-05T10:00:00Z")], {2, 9}), None)


def test_a_record_with_no_title_is_not_an_error():
    assert open_issue_problems([{"number": 7, "mergedAt": "2026-11-22T01:00:00Z"}], {1}) == []


def test_a_full_issue_list_is_a_skip_that_names_the_cap(monkeypatch):
    monkeypatch.setattr(issue_close, "_gh", fake_gh([issue(n) for n in range(issue_close.LIMIT)], []))
    data, why = issue_close.fetch(".")
    assert data is None and "open issues" in why and "raise LIMIT" in why


def test_more_than_200_merged_pull_requests_are_still_checked(monkeypatch):
    # main had 328 merged pull requests on 2026-12-19, and a cap of 200 skipped the check on every run
    pages = [[row(n, "x") for n in range(p * 100, p * 100 + 100)] for p in range(3)] + [[row(400, "Fix it (#7)")]]
    monkeypatch.setattr(issue_close, "_gh", fake_gh([issue(7)], pages))
    problems = issue_close.open_issue_problems(*issue_close.fetch(".")[0])
    assert len(problems) == 1 and "PR #400" in problems[0]


def test_with_no_open_issue_no_pull_request_is_read(monkeypatch):
    asked = []
    monkeypatch.setattr(issue_close, "_gh", fake_gh([], [[row(1, "x (#2)")]], asked))
    assert issue_close.fetch(".") == (([], set()), None) and [a[0] for a in asked] == ["issue"]


def test_reading_stops_at_the_first_page_that_ends_before_the_oldest_open_issue(monkeypatch):
    asked = []
    new = [row(n, "x", merged="2026-12-12T10:00:00Z") for n in range(100)]
    edge = [row(n, "x", merged="2026-12-12T10:00:00Z") for n in range(100, 199)] + [row(199, "old", merged="2026-11-30T10:00:00Z")]
    never = [row(300, "never read (#3)", merged="2026-11-29T10:00:00Z")]
    monkeypatch.setattr(issue_close, "_gh", fake_gh([issue(3, "2026-12-02T01:00:00Z")], [new, edge, never], asked))
    data, why = issue_close.fetch(".")
    assert why is None and len([a for a in asked if a[0] == "api"]) == 2 and len(data[0]) == 199


def test_the_pull_requests_kept_are_merged_and_updated_on_or_after_the_day_the_oldest_open_issue_was_opened(monkeypatch):
    rows = [row(3, "c (#3)", merged="2026-12-12T10:00:00Z"), row(2, "b (#3)", merged="2026-12-02T00:01:00Z"),
            row(4, "closed unmerged (#3)", merged=None, updated="2026-12-02T00:00:30Z"),
            row(1, "a (#3)", merged="2026-12-01T23:59:00Z")]
    issues = [issue(9, "2026-12-10T23:00:00Z"), issue(3, "2026-12-02T01:00:00Z")]
    monkeypatch.setattr(issue_close, "_gh", fake_gh(issues, [rows]))
    assert [p["number"] for p in issue_close.fetch(".")[0][0]] == [3, 2]


def test_a_title_edited_to_name_an_issue_after_the_merge_is_still_reported(monkeypatch):
    # merged before the issue existed, title edited later to name it: updated_at is new, merged_at is old
    rows = [row(5, "Now names it (#3)", merged="2026-11-25T10:00:00Z", updated="2026-12-15T10:00:00Z")]
    monkeypatch.setattr(issue_close, "_gh", fake_gh([issue(3, "2026-12-02T01:00:00Z")], [rows]))
    problems = open_issue_problems(*issue_close.fetch(".")[0])
    assert len(problems) == 1 and "PR #5" in problems[0]


def test_a_pull_request_seen_on_two_pages_is_reported_once(monkeypatch):
    # updated while the pages were read, it moved up and the next page repeats the row that ended the last one
    first = [row(n, "x", merged="2026-12-12T10:00:00Z") for n in range(99)] + [row(99, "Fix (#3)", merged="2026-12-10T10:00:00Z")]
    second = [row(99, "Fix (#3)", merged="2026-12-10T10:00:00Z")]
    monkeypatch.setattr(issue_close, "_gh", fake_gh([issue(3, "2026-12-02T01:00:00Z")], [first, second]))
    assert len(open_issue_problems(*issue_close.fetch(".")[0])) == 1


def test_a_page_out_of_update_order_is_a_skip_not_a_pass(monkeypatch):
    rows = [row(1, "a", merged="2026-12-05T10:00:00Z"), row(2, "b", merged="2026-12-09T10:00:00Z")]
    monkeypatch.setattr(issue_close, "_gh", fake_gh([issue(3)], [rows]))
    data, why = issue_close.fetch(".")
    assert data is None and "out of update order" in why


def test_reading_past_the_deadline_is_a_skip_that_says_so(monkeypatch):
    clock = iter([0, 0, 1, issue_close.DEADLINE + 1])
    monkeypatch.setattr(issue_close.time, "monotonic", lambda: next(clock))
    full = [row(n, "x", merged="2026-12-12T10:00:00Z") for n in range(100)]
    monkeypatch.setattr(issue_close, "_gh", fake_gh([issue(1)], [full, full]))
    data, why = issue_close.fetch(".")
    assert data is None and f"over {issue_close.DEADLINE}s" in why


def test_the_pull_requests_kept_never_start_before_the_rule(monkeypatch):
    rows = [row(2, "b (#1)", merged="2026-11-22T00:22:26Z"), row(1, "a (#1)", merged="2026-11-21T10:00:00Z")]
    monkeypatch.setattr(issue_close, "_gh", fake_gh([issue(1, "2026-10-01T00:00:00Z")], [rows]))
    assert [p["number"] for p in issue_close.fetch(".")[0][0]] == [2]


def test_a_row_missing_a_field_is_a_skip_not_a_pass(monkeypatch):
    # a missing updated_at could end the read early and pass with pages unread
    monkeypatch.setattr(issue_close, "_gh", fake_gh([{"number": 1}], [[]]))
    assert issue_close.fetch(".") == (None, "GitHub listed an open issue with no createdAt")
    bare = [{"number": 1, "title": "a", "merged_at": "2026-12-05T10:00:00Z"}]
    monkeypatch.setattr(issue_close, "_gh", fake_gh([issue(1)], [bare]))
    assert issue_close.fetch(".") == (None, "GitHub's page 1 of pull requests had an unexpected shape")
    for page in ({"message": "Not Found"}, {}):
        monkeypatch.setattr(issue_close, "_gh", fake_gh([issue(1)], [page]))
        assert issue_close.fetch(".") == (None, "GitHub's page 1 of pull requests had an unexpected shape")


def test_gh_missing_or_printing_non_json_is_a_reason_not_a_crash(monkeypatch):
    def missing(*a, **k):
        raise FileNotFoundError("gh")
    monkeypatch.setattr(issue_close.subprocess, "run", missing)
    assert issue_close._gh(["issue", "list"], ".") == (None, "FileNotFoundError")
    monkeypatch.setattr(issue_close.subprocess, "run", lambda *a, **k: type("R", (), {"stdout": "<html>"})())
    assert issue_close._gh(["issue", "list"], ".") == (None, "JSONDecodeError")


def _main_with_a_batch(tmp_path, merged_into_main):
    """A repo whose origin/main holds an item's merge commit only when the batch was merged; returns (repo, sha)."""
    import subprocess
    def git(*a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=tmp_path, check=True,
                              capture_output=True, text=True).stdout.strip()
    git("init", "-q", "-b", "main"); git("commit", "-q", "--allow-empty", "-m", "base")
    git("checkout", "-q", "-b", "integration-2026-12-20"); git("checkout", "-q", "-b", "item", "main")
    git("commit", "-q", "--allow-empty", "-m", "item")
    git("checkout", "-q", "integration-2026-12-20"); git("merge", "-q", "--no-ff", "-m", "Merge pull request #9", "item")
    sha = git("rev-parse", "HEAD")
    git("checkout", "-q", "main")
    if merged_into_main:
        git("merge", "-q", "--no-ff", "-m", "Merge pull request #10", "integration-2026-12-20")
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    return str(tmp_path), sha


def test_an_item_into_an_integration_branch_counts_once_its_batch_is_in_main(tmp_path, monkeypatch):
    root, sha = _main_with_a_batch(tmp_path, merged_into_main=True)
    rows = [row(9, "Change the gate (#3)", base="integration-2026-12-20", sha=sha)]
    monkeypatch.setattr(issue_close, "_gh", fake_gh([issue(3)], [rows]))
    merged, open_issues = issue_close.fetch(root)[0]
    assert [p["number"] for p in merged] == [9]
    assert issue_close.open_issue_problems(merged, open_issues)


def test_an_item_whose_batch_is_still_open_is_not_yet_merged_into_main(tmp_path, monkeypatch):
    root, sha = _main_with_a_batch(tmp_path, merged_into_main=False)
    rows = [row(9, "Change the gate (#3)", base="integration-2026-12-20", sha=sha)]
    monkeypatch.setattr(issue_close, "_gh", fake_gh([issue(3)], [rows]))
    assert issue_close.fetch(root)[0][0] == []


def test_an_item_whose_merge_commit_is_not_in_the_clone_is_not_merged_and_not_an_error(tmp_path, monkeypatch):
    root, _ = _main_with_a_batch(tmp_path, merged_into_main=True)
    rows = [row(9, "Change the gate (#3)", base="integration-2026-12-20", sha="f" * 40)]
    monkeypatch.setattr(issue_close, "_gh", fake_gh([issue(3)], [rows]))
    assert issue_close.fetch(root) == (([], {3}), None)


def test_a_pull_request_into_another_branch_is_not_read_as_merged_into_main(tmp_path, monkeypatch):
    root, sha = _main_with_a_batch(tmp_path, merged_into_main=True)
    rows = [row(9, "Release work (#3)", base="release-1", sha=sha)]
    monkeypatch.setattr(issue_close, "_gh", fake_gh([issue(3)], [rows]))
    assert issue_close.fetch(root)[0][0] == []


def test_the_pull_requests_are_read_from_the_live_list_not_the_search_index(monkeypatch):
    asked = []
    monkeypatch.setattr(issue_close, "_gh", fake_gh([issue(1)], [[]], asked))
    issue_close.fetch(".")
    api = [a for a in asked if a[0] == "api"]
    assert api and "/pulls?" in api[0][1] and "sort=updated" in api[0][1] and "base=" not in api[0][1]


def test_a_pull_request_merged_before_the_rule_stays_exempt_when_it_is_updated_later(monkeypatch):
    rows = [row(8, "Old work (#3)", merged="2026-11-20T10:00:00Z", updated="2026-12-04T10:00:00Z")]
    monkeypatch.setattr(issue_close, "_gh", fake_gh([issue(3, "2026-12-02T01:00:00Z")], [rows]))
    assert issue_close.fetch(".")[0][0] == []


def _records_with_a_broken_gh(tmp_path, actions):
    """Run records.py on this repo with a `gh` that always fails, as CI (`GITHUB_ACTIONS=true`) or not."""
    import os, subprocess
    fake = tmp_path / "gh"
    fake.write_text("#!/bin/sh\nexit 1\n")
    fake.chmod(0o755)
    env = {**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}"}
    env.pop("GITHUB_ACTIONS", None)
    if actions:
        env["GITHUB_ACTIONS"] = "true"
    here = Path(__file__).resolve().parent
    return subprocess.run([sys.executable, "-I", str(here / "records.py"), str(here.parent.parent)],
                          capture_output=True, text=True, env=env, timeout=120)


def test_in_ci_a_skipped_check_9_is_a_problem(tmp_path):
    out = _records_with_a_broken_gh(tmp_path, actions=True)
    assert "the issue-close check (9) could not run in CI" in out.stdout


def test_on_a_laptop_a_skipped_check_9_is_only_a_note(tmp_path):
    out = _records_with_a_broken_gh(tmp_path, actions=False)
    assert "skipped the issue-close check (9)" in out.stdout and "could not run in CI" not in out.stdout
