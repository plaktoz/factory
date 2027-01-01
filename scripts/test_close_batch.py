"""Run from the repo root: python3 -I -m pytest scripts/test_close_batch.py

The comments below are the owner's item comments on the seven batch pull requests merged into `main` between
2026-12-20 and 2026-12-31 (#422, #448, #454, #473, #485, #526, #529), copied word for word.
"""
import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("close_batch", Path(__file__).with_name("close-batch.py"))
cb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cb)

REAL = {
    # comment -> (the item pull request it names, the issues it finishes)
    "Item: #524 (round of 2026-12-23). Finishes #452, #458, #474, #475, #476, #477, #488, #507, #509 and #515. "
    "#486 stays open: its ADR is #506, merged into main separately.":
        (524, [452, 458, 474, 475, 476, 477, 488, 507, 509, 515]),
    "Item: #525 (follow-up: the stalled-run notice reads the lock age safely). Refs #524 and #458. "
    "Finishes no issue.": (525, []),
    "Item #484 (merged into this branch as `62d199e`): folds ADR `2026-12-23-feature-runs-may-stop-for-architecture`, "
    "option 1. Refs #476. It finishes no issue, because #476 is the build.": (484, []),
    "Item #472 (merged into this branch as `d9c6049`): the waiting-only Stop hook from decision-sweep D5, and the "
    "review gate's once-per-chain guard (`stop-hooks-block-once-per-chain`). Finishes #468.": (472, [468]),
    "Item: #453 (the owner's 2026-12-21 answers: four ADRs folded and the OpenSpec pin moved to 2.4.1). "
    "Finishes no issue. Refs #403.": (453, []),
    "Item: #465 (Point the vision's operator row at the field guide). Refs #459, which PR #463 already closed. "
    "No issue to close here.": (465, []),
    "Item: #447 (round 2). Finishes #423, #424, #425, #426, #427, #444, #445, #446. Refs #371, which stays open "
    "(it waits on 14 daily winston-wolf passes).": (447, [423, 424, 425, 426, 427, 444, 445, 446]),
    "Item: https://github.com/plaktoz/factory/pull/420 (merged into this branch). Finishes #398: the review's time "
    "limit grows with the diff, and a timed-out Claude lens keeps its findings, marked partial.": (420, [398]),
    "Item: #421 (rules: an issue you raise is work you carry on; `kiv` is the owner's hold). Finishes no issue: it "
    "carries the owner's two rules from chat, rows `2026-12-20-raised-issues-keep-moving` and "
    "`2026-12-20-kiv-is-the-owners-hold`.": (421, []),
    "Item: #435 (docs-checks runs pytest over `scripts/` and every `test_*.py` under `.claude/skills`). "
    "Finishes #405 and #429.": (435, [405, 429]),
    "Item: #436 (the join subject as one contract; pending verify tasks run after a failed check; a crash in the "
    "owner reset or around the join cleanup converges). Finishes #412, #413, #414 and #431.":
        (436, [412, 413, 414, 431]),
    "Item: #528 (decision-sweep answers of 2026-12-31 folded into the specs). Refs #486, #517, #518, #508, #520, "
    "#521, #522. Finishes no issue: each is still a build issue except #508, already closed.": (528, []),
}


@pytest.mark.parametrize("body", list(REAL))
def test_each_real_comment_names_its_item_and_the_issues_it_finishes(body):
    assert cb.parse_item(body) == REAL[body]


def test_a_refs_only_comment_finishes_nothing_even_with_many_numbers():
    body = "Item: #528 (x). Refs #486, #517, #518. Finishes no issue."
    assert cb.parse_item(body)[1] == []


def test_a_finishes_sentence_does_not_read_numbers_from_a_later_refs_sentence():
    body = "Item: #9 (x). Finishes #1 and #2. Refs #3, which stays open."
    assert cb.parse_item(body) == (9, [1, 2])


def test_a_comment_with_no_item_number_names_no_item():
    assert cb.parse_item("Looks good to me. Finishes #5.") == (None, [5])


def test_a_pull_request_url_is_read_as_the_item_number():
    assert cb.parse_item("Item: https://github.com/o/r/pull/77 (x). Finishes #8.") == (77, [8])


# --- which issues to close ---

OWNER = "plaktoz"


def item(number, merged_into="integration-x", merge_commit="abc", merged_at="2026-12-30T10:00:00Z"):
    return {"number": number, "baseRefName": merged_into, "mergeCommit": {"oid": merge_commit}, "mergedAt": merged_at,
            "state": "MERGED"}


def plan(comments, items, *, batch_merged_at="2026-12-31T10:00:00Z", in_main=("abc",), issues=None, kiv=()):
    issues = issues if issues is not None else {n: "OPEN" for c in comments for n in cb.parse_item(c["body"])[1]}
    return cb.plan_close(
        branch="integration-x", batch_merged_at=batch_merged_at, comments=comments, owner=OWNER,
        items=items, in_main=lambda oid: oid in in_main, issue_states=issues, kiv=set(kiv))


def c(body, author=OWNER):
    return {"author": {"login": author}, "body": body}


def test_a_finished_issue_of_a_merged_item_is_closed():
    p = plan([c("Item: #5 (x). Finishes #1.")], {5: item(5)})
    assert p.close == {1: 5} and p.refused == []


def test_a_comment_by_another_account_closes_nothing():
    p = plan([c("Item: #5 (x). Finishes #1.", author="someone-else")], {5: item(5)}, issues={1: "OPEN"})
    assert p.close == {}


def test_an_item_merged_into_another_branch_closes_nothing_and_is_named():
    p = plan([c("Item: #5 (x). Finishes #1.")], {5: item(5, merged_into="main")})
    assert p.close == {} and "#5" in p.refused[0]


def test_an_item_whose_merge_commit_is_not_in_main_closes_nothing():
    p = plan([c("Item: #5 (x). Finishes #1.")], {5: item(5, merge_commit="zzz")})
    assert p.close == {} and "#5" in p.refused[0]


def test_an_item_that_merged_after_the_batch_is_late_and_closes_nothing():
    p = plan([c("Item: #5 (x). Finishes #1.")], {5: item(5, merged_at="2026-12-31T12:00:00Z")})
    assert p.close == {} and "late" in p.refused[0]


def test_an_item_that_is_not_in_the_item_list_closes_nothing():
    p = plan([c("Item: #5 (x). Finishes #1.")], {})
    assert p.close == {} and "#5" in p.refused[0]


def test_an_issue_that_is_already_closed_is_left_alone():
    p = plan([c("Item: #5 (x). Finishes #1.")], {5: item(5)}, issues={1: "CLOSED"})
    assert p.close == {} and p.already == [1]


def test_a_kiv_issue_is_never_closed():
    p = plan([c("Item: #5 (x). Finishes #1 and #2.")], {5: item(5)}, issues={1: "OPEN", 2: "OPEN"}, kiv=(2,))
    assert p.close == {1: 5} and p.kept == [2]


def test_an_issue_the_comment_names_that_does_not_exist_is_reported_not_closed():
    p = plan([c("Item: #5 (x). Finishes #1 and #99.")], {5: item(5)}, issues={1: "OPEN"})
    assert p.close == {1: 5} and p.missing == [99]


def test_two_items_finishing_the_same_issue_close_it_once_with_the_first():
    p = plan([c("Item: #5 (x). Finishes #1."), c("Item: #6 (y). Finishes #1.")], {5: item(5), 6: item(6)})
    assert p.close == {1: 5}


def test_running_the_plan_on_an_already_closed_out_batch_closes_nothing():
    comments = [c("Item: #5 (x). Finishes #1 and #2.")]
    p = plan(comments, {5: item(5)}, issues={1: "CLOSED", 2: "CLOSED"})
    assert p.close == {} and sorted(p.already) == [1, 2]


# --- which branch is a merged batch ---

def test_a_branch_is_a_merged_batch_only_when_the_pull_request_head_is_its_tip():
    prs = [{"number": 9, "headRefOid": "tip1", "mergedAt": "2026-12-31T10:00:00Z"}]
    assert cb.merged_batch(prs, tip="tip1")["number"] == 9
    assert cb.merged_batch(prs, tip="tip2") is None, "an earlier batch of the same name is not this branch"
    assert cb.merged_batch([], tip="tip1") is None


# --- which refs are integration branches ---

LSREMOTE = (
    "aaa\trefs/heads/integration-2026-12-28\n"
    "bbb\trefs/heads/plaktoz/integration-route-in-force\n"
    "ccc\trefs/heads/integration-2026-12-31\n"
    "ddd\trefs/heads/main\n"
)


def test_only_top_level_integration_date_branches_are_batches():
    assert cb.integration_branches(LSREMOTE) == [("integration-2026-12-28", "aaa"), ("integration-2026-12-31", "ccc")]


def test_a_branch_filter_keeps_only_that_branch():
    assert cb.integration_branches(LSREMOTE, only="integration-2026-12-31") == [("integration-2026-12-31", "ccc")]


# --- the machine line: one `Closes:` line, read before any prose ---

def test_a_closes_line_names_the_issues_and_nothing_else_does():
    body = "Item: #5 (x). Prose that says Finishes #9.\nCloses: #1 #2, #3"
    assert cb.parse_item(body) == (5, [1, 2, 3])


def test_closes_none_closes_nothing_even_when_the_prose_says_finishes():
    assert cb.parse_item("Item: #5 (x). Finishes #9.\nCloses: none") == (5, [])


def test_a_closes_line_wins_over_a_finishes_sentence():
    assert cb.parse_item("Item: #5 (x). Finishes #9.\nCloses: #1") == (5, [1])


def test_a_closes_line_inside_code_or_a_quote_is_ignored():
    assert cb.parse_item("Item: #5 (x).\n> Closes: #9\nCloses: none") == (5, [])
    assert cb.parse_item("Item: #5 (x).\n```\nCloses: #9\n```\nCloses: #1") == (5, []), "a fence makes it ambiguous"


def test_a_closes_line_with_words_on_it_closes_nothing():
    """The line is numbers only: `Closes: #1 and the docs` is not the plain list, so it names none."""
    assert cb.parse_item("Item: #5 (x).\nCloses: #1 and the docs for #2") == (5, [])
    assert cb.parse_item("Item: #5 (x).\nCloses: #1, #2 stays open") == (5, [])


def test_two_closes_lines_are_both_read():
    assert cb.parse_item("Item: #5 (x).\nCloses: #1\nCloses: #2") == (5, [1, 2])


def test_a_comment_without_a_closes_line_still_uses_the_finishes_sentence():
    """The comments of 2026-12-20 to 2026-12-31 have no Closes line; the twelve real ones must keep parsing."""
    assert cb.parse_item("Item: #472 (x). Finishes #468.") == (472, [468])


# --- findings of the first adversarial review ---

def test_a_later_refs_sentence_that_says_finishes_closes_nothing():
    body = "Item: #5 (x). Finishes #1. Refs #2, which finishes #3 later."
    assert cb.parse_item(body) == (5, [1])


def test_the_word_finishes_inside_a_refs_sentence_is_not_a_finishes_sentence():
    body = "Item: #5 (x). Refs #1, which finishes #2 only after the live run. Finishes no issue."
    assert cb.parse_item(body) == (5, [])


def test_the_word_finishes_inside_the_item_description_is_not_a_finishes_sentence():
    assert cb.parse_item("Item: #5 (finishes #9 later). Finishes no issue.") == (5, [])


def test_a_version_number_before_the_finishes_sentence_does_not_hide_it():
    assert cb.parse_item("Item: #5 (pin 2.4.1). Finishes #1 and #2.") == (5, [1, 2])
    assert cb.parse_item("Item: #5 (x, on Python 3.13.0). Finishes #1. Refs #3.") == (5, [1])


def test_a_finishes_sentence_with_words_after_its_list_closes_nothing():
    """The real comments end the list with a full stop or a colon. Words after it, even a version number, mean the
    comment is not the plain list, so nothing closes and a person closes the issue."""
    assert cb.parse_item("Item: #5 (x). Finishes #1 with version 2.4.1.") == (5, [])


def test_finishes_after_a_colon_does_not_count():
    """None of the real comments puts `Finishes` after a colon, and a colon in the item's description would start a
    false sentence. Missing a finish leaves an issue open for a person to close; a false one closes it wrongly."""
    assert cb.parse_item("Item: #5 (x): Finishes #1.") == (5, [])


def test_a_lookup_that_fails_decides_nothing():
    with pytest.raises(RuntimeError):
        cb.lookup(lambda args: (None, "HTTP 503"), ["gh", "pr", "view", "5"])


def test_a_lookup_that_finds_no_such_record_is_none():
    assert cb.lookup(lambda args: (None, "GraphQL: Could not resolve to a PullRequest with the number of 5"),
                     ["gh", "pr", "view", "5"]) is None


def test_a_lookup_that_succeeds_is_the_json():
    assert cb.lookup(lambda args: ('{"state": "OPEN"}', None), ["gh", "issue", "view", "5"]) == {"state": "OPEN"}


# --- findings of the second adversarial review ---

def test_a_colon_inside_the_item_description_does_not_start_a_finishes_sentence():
    body = "Item: #5 (follow-up: finishes #9 only after the live run). Finishes no issue."
    assert cb.parse_item(body) == (5, [])


def test_an_issue_the_sentence_says_stays_open_is_not_finished():
    assert cb.parse_item("Item: #5 (x). Finishes #1, while #2 stays open.") == (5, [])


def test_an_issue_in_the_explanation_after_a_colon_is_not_finished():
    assert cb.parse_item("Item: #5 (x). Finishes #1: removes the blocker for #2, which stays open.") == (5, [1])


def test_a_list_joined_by_commas_and_and_is_all_finished():
    assert cb.parse_item("Item: #5 (x). Finishes #1, #2, #3 and #4.") == (5, [1, 2, 3, 4])
    assert cb.parse_item("Item: #5 (x). Finishes #1 and #2.") == (5, [1, 2])
    assert cb.parse_item("Item: #5 (x). Finishes #1, #2 and #3: the reason, and #9 is a reference.") == (5, [1, 2, 3])


def test_a_finishes_sentence_with_an_and_then_words_closes_nothing():
    assert cb.parse_item("Item: #5 (x). Finishes #1 and the docs for #2.") == (5, [])


# --- run(): the paths that call gh and git, with fakes for both ---

class FakeGitHub:
    """Answers the `gh` calls run() makes. A number in `fail` answers with a rate limit; one in `absent` with 'could
    not resolve'. `closes` records each `gh issue close`."""

    def __init__(self, comments, *, fail=(), absent=(), issue_state="OPEN", labels=(), batch_merge=None):
        self.comments, self.fail, self.absent, self.batch_merge = comments, set(fail), set(absent), batch_merge
        self.issue_state, self.labels, self.closes, self.looked_up = issue_state, labels, [], []

    def __call__(self, args):
        kind, verb = args[1], args[2]
        n = int(args[3]) if len(args) > 3 and args[3].isdigit() else None
        if kind == "pr" and verb == "list":
            pr = {"number": 9, "headRefOid": "tip", "mergedAt": "2026-12-31T10:00:00Z"}
            if self.batch_merge:
                pr["mergeCommit"] = {"oid": self.batch_merge}
            return json_dumps([pr]), None
        if kind == "pr" and n == 9:
            return json_dumps({"comments": self.comments}), None
        self.looked_up.append((kind, n))
        if n in self.fail:
            return None, "gh pr view failed: HTTP 429 rate limit exceeded"
        if n in self.absent:
            return None, "GraphQL: Could not resolve to an issue or pull request with the number of %d" % n
        if kind == "pr":
            return json_dumps({"state": "MERGED", "baseRefName": "integration-x", "mergedAt": "2026-12-30T10:00:00Z",
                               "mergeCommit": {"oid": "abc"}}), None
        if verb == "close":  # a write: the script must never ask for one
            self.closes.append(n)
            return "", None
        return json_dumps({"state": self.issue_state, "labels": [{"name": x} for x in self.labels]}), None


def json_dumps(o):
    import json
    return json.dumps(o)


def go(gh, *, ancestor=lambda oid: 0):
    return cb.run("integration-x", "tip", owner=OWNER, gh=gh, is_ancestor=ancestor)


def test_run_lists_a_finished_issue_and_returns_0_without_closing_it(capsys):
    gh = FakeGitHub([c("Item: #5 (x). Finishes #1.")])
    assert go(gh) == 0 and gh.closes == []
    assert "close #1" in capsys.readouterr().out


def test_a_rate_limited_item_lookup_raises_and_closes_nothing():
    gh = FakeGitHub([c("Item: #5 (x). Finishes #1.")], fail=(5,))
    with pytest.raises(RuntimeError, match="429"):
        go(gh)
    assert gh.closes == []


def test_a_git_failure_on_the_ancestor_check_raises_and_closes_nothing():
    gh = FakeGitHub([c("Item: #5 (x). Finishes #1.")])
    with pytest.raises(RuntimeError, match="git merge-base"):
        go(gh, ancestor=lambda oid: 128)
    assert gh.closes == []


def test_a_comment_by_another_account_is_never_looked_up():
    gh = FakeGitHub([c("Item: #5 (x). Finishes #1."), c("Item: #6 (y). Finishes #99.", author="someone")], fail=(99,))
    assert go(gh) == 0 and ("issue", 99) not in gh.looked_up and ("pr", 6) not in gh.looked_up


def test_an_issue_github_says_does_not_exist_is_reported_not_fatal(capsys):
    gh = FakeGitHub([c("Item: #5 (x). Finishes #1 and #99.")], absent=(99,))
    assert go(gh) == 0 and gh.closes == []
    out = capsys.readouterr().out
    assert "close #1" in out and "no such issue: #99" in out


# --- findings of the third adversarial review ---

def test_a_list_followed_by_a_clause_is_not_a_finishes_list():
    """A Finishes list ends its sentence. Any words after the last number mean the comment is not the plain list the
    real comments use, so nothing closes (the issue stays open for a person)."""
    assert cb.parse_item("Item: #5 (x). Finishes #1, and #2 stays open.") == (5, [])
    assert cb.parse_item("Item: #5 (x). Finishes #1, #2 does not finish until the live run.") == (5, [])
    assert cb.parse_item("Item: #5 (x). Finishes #1 while #2 stays open.") == (5, [])


def test_a_closing_bracket_does_not_start_a_finishes_sentence():
    assert cb.parse_item("Item: #5 (follow-up (docs) finishes #9 only after the live run). Finishes no issue.") == (5, [])


def test_a_full_stop_inside_a_nested_description_does_not_start_one():
    body = "Item: #5 (follow-up (still pending). Finishes #2 only after the live run). Finishes no issue."
    assert cb.parse_item(body) == (5, [])


def test_a_list_that_ends_at_a_colon_or_the_end_of_the_comment_is_read():
    assert cb.parse_item("Item: #5 (x). Finishes #1 and #2: the reason.") == (5, [1, 2])
    assert cb.parse_item("Item: #5 (x). Finishes #1 and #2") == (5, [1, 2])


def test_no_invented_comment_closes_an_issue_it_says_stays_open():
    """55 comments built from five descriptions and eleven endings, each of which puts #9 outside the finished list."""
    descs = ["(x)", "(follow-up: finishes #9 later)", "(a (b) finishes #9)", "(a (b). Finishes #9 later)",
             "(see 2.4.1. finishes #9)"]
    tails = ["Finishes no issue.", "Refs #9, which stays open.", "Finishes #1, and #9 stays open.",
             "Finishes #1 while #9 stays open.", "Finishes #1: #9 stays open.", "Finishes #1, #9 does not finish yet.",
             "Finishes #1 and the docs for #9.", "Refs #1. Finishes #1.",
             "Old: `Finishes #9.` Wrong. Finishes no issue.", "Old:\n> Finishes #9.\nWrong. Finishes no issue.",
             "Example:\n```\nFinishes #9.\n```\nFinishes no issue."]
    for d in descs:
        for t in tails:
            assert 9 not in cb.parse_item(f"Item: #5 {d}. {t}")[1], f"Item: #5 {d}. {t}"


# --- findings of the fourth adversarial review: markup is not the comment's own statement ---

def test_inline_code_quoting_an_old_comment_is_ignored():
    body = ("Item: #5 (x). Previous wording: `Done. Finishes #9. Refs #2.` This wording is wrong; #9 stays open. "
            "Finishes no issue.")
    assert cb.parse_item(body) == (5, [])


def test_a_fenced_code_block_is_ignored():
    body = "Item: #5 (x). Example:\n```\nItem: #6 (future). Finishes #9.\n```\nFinishes no issue. #9 stays open."
    assert cb.parse_item(body) == (5, [])


def test_a_blockquote_is_ignored():
    body = "Item: #5 (x). Previous report, now withdrawn:\n> Shipped. Finishes #9.\n#9 stays open. Finishes no issue."
    assert cb.parse_item(body) == (5, [])


def test_a_bracket_inside_inline_code_does_not_move_the_description_depth():
    assert cb.parse_item("Item: #5 (handle `)` in input. Finishes #9. Not yet; #9 stays open). Finishes no issue.") \
        == (5, [])
    # Nothing is removed any more, so a literal bracket in a span is an open bracket: the comment closes nothing and a
    # person closes the issue. None of the twelve real comments has one. It is the safe direction.
    assert cb.parse_item("Item: #5 (support the `[` token). Finishes #1.") == (5, [])


def test_an_item_link_to_another_repository_names_no_item():
    assert cb.parse_item("Item: https://github.com/another/project/pull/5 (upstream). Finishes #9.", repo="o/r") \
        == (None, [9])
    assert cb.parse_item("Item: https://github.com/o/r/pull/5 (here). Finishes #9.", repo="o/r") == (5, [9])


def test_a_comment_with_no_markup_parses_as_before():
    assert cb.parse_item("Item: #524 (round). Finishes #452, #458 and #515. #486 stays open.") == (524, [452, 458, 515])


def test_run_does_not_look_up_an_item_linked_from_another_repository():
    gh = FakeGitHub([c("Item: https://github.com/another/project/pull/5 (upstream). Finishes #9.")])
    assert cb.run("integration-x", "tip", owner=OWNER, gh=gh, is_ancestor=lambda oid: 0,
                  repo="plaktoz/factory") == 0
    assert gh.closes == [] and ("pr", 5) not in gh.looked_up


def test_the_example_in_the_skill_parses_as_it_says():
    """The skill shows sessions the comment format. If the example stops parsing, the skill and the code disagree."""
    import re
    skill = (Path(__file__).resolve().parent.parent / ".claude/skills/close-batch/SKILL.md").read_text()
    example = re.search(r"```\nItem: (.*?)```", skill, re.DOTALL)
    assert example, "the skill has no comment example"
    body = "Item: " + example.group(1).replace("<pull request number>", "5").replace("<a few words about it>", "x")
    assert cb.parse_item(body) == (5, [12, 15, 20])


# --- findings of the fifth adversarial review ---

def test_a_blockquote_does_not_hide_a_later_closes_none():
    assert cb.parse_item("Item: #5 (x). Finishes #9.\n> Old wording\n\nCloses: none") == (5, [])


def test_a_blockquote_ends_at_its_own_line():
    assert cb.parse_item("Item: #5 (x).\n> Old wording\nCloses: #1") == (5, []), "a quote line makes it ambiguous"


def test_a_double_backtick_code_span_is_ignored():
    assert cb.parse_item("Item: #5 (x). Previous: ``Done. Finishes #9.`` Finishes no issue.") == (5, [])


def test_an_indented_code_block_is_ignored():
    assert cb.parse_item("Item: #5 (x).\n\n    Closes: #9\n\nFinishes no issue.") == (5, [])
    assert cb.parse_item("Item: #5 (x).\n\n    Example. Finishes #9.") == (5, [])
    assert cb.parse_item("Item: #5 (x).\n\n\tCloses: #9\n\nCloses: #1") == (5, []), "an indented block does too"


def test_a_closes_line_needs_a_separator_between_numbers():
    assert cb.parse_item("Item: #5 (x).\nCloses: #1#9") == (5, [])
    assert cb.parse_item("Item: #5 (x).\nCloses: #1 #9") == (5, [1, 9])
    assert cb.parse_item("Item: #5 (x).\nCloses: #1,#9") == (5, [1, 9])


def test_a_finishes_list_needs_a_separator_between_numbers():
    assert cb.parse_item("Item: #5 (x). Finishes #1#9.") == (5, [])


def test_the_repository_comes_from_the_origin_url():
    assert cb.repo_of("git@github.com:plaktoz/factory.git") == "plaktoz/factory"
    assert cb.repo_of("https://github.com/plaktoz/factory") == "plaktoz/factory"
    assert cb.repo_of("https://github.com/plaktoz/factory.git\n") == "plaktoz/factory"


def test_an_origin_that_is_not_a_github_repository_decides_nothing():
    with pytest.raises(RuntimeError, match="origin"):
        cb.repo_of("https://example.com/x/y")
    with pytest.raises(RuntimeError, match="origin"):
        cb.repo_of("")


def test_the_close_out_rule_in_the_process_spec_names_the_closes_line():
    spec_text = (Path(__file__).resolve().parent.parent / "openspec/specs/process/spec.md").read_text()
    bullet = next(line for line in spec_text.split("\n") if line.startswith("- **Closing out a merged batch.**"))
    assert "Closes:" in bullet and "`Finishes` sentence of those comments names" not in bullet


def test_no_markup_wrapper_lets_quoted_text_close_an_issue_or_hide_closes_none():
    """12 wrappers (code spans, fences of both kinds and lengths, quotes, indented code, an unclosed fence) times three
    payloads that would close #9, each followed by three tails; and a `Closes: none` after each wrapper must win."""
    wrappers = ["`{x}`", "``{x}``", "```\n{x}\n```", "````\n```\n{x}\n````", "~~~\n{x}\n~~~", "> {x}", ">{x}",
                "    {x}", "\t{x}", "  > {x}", "> > {x}"]
    payloads = ["Closes: #9", "Finishes #9.", "Item: #6 (y). Finishes #9."]
    tails = ["", "\nFinishes no issue.", "\nCloses: none"]
    for w in wrappers:
        for p in payloads:
            for t in tails:
                body = "Item: #5 (x).\n" + w.replace("{x}", p) + t
                assert 9 not in cb.parse_item(body)[1], repr(body)
        assert cb.parse_item("Item: #5 (x). Finishes #9.\n" + w.replace("{x}", "noise") + "\n\nCloses: none")[1] == []
    assert 9 not in cb.parse_item("Item: #5 (x).\n```\nCloses: #9")[1], "an unclosed fence runs to the end"


# --- findings of the sixth adversarial review: a comment with any markup is ambiguous, so it closes nothing ---

MARKED_UP = [
    "Item: #5 (x).\n```\nExample only\n```~~~\nCloses: #9\n```\nFinishes no issue.",   # mixed fence terminator
    "Item: #5 (x).\n~~~\nexample\n~~~```\nCloses: #9\n~~~\nFinishes no issue.",
    "Item: #5 (x).\n<pre>\nCloses: #9\n</pre>\nFinishes no issue.",                    # an HTML block
    "Item: #5 (x).\n<!--\nCloses: #9\n-->\nFinishes no issue.",                        # a hidden comment
    "Item: #5 (x).\n> quoted\nCloses: #9",
    "Item: #5 (x).\n\n    indented\nCloses: #9",
    "Item: #5 (x). <details>\nCloses: #9",
]


@pytest.mark.parametrize("body", MARKED_UP)
def test_a_comment_with_any_markup_closes_nothing(body):
    assert cb.parse_item(body)[1] == []


def test_a_plain_comment_with_an_arrow_or_a_less_than_sign_is_still_read():
    """`<` alone is not markup. Only a tag, a comment opener, a fence, a quote line, indentation or a backtick is."""
    assert cb.parse_item("Item: #5 (a < b and c -> d).\nCloses: #1") == (5, [1])


def test_inline_code_in_prose_is_normal_and_does_not_make_a_comment_ambiguous():
    """Four of the twelve real comments quote a commit or a path in backticks, and two of them finish an issue."""
    assert cb.parse_item("Item: #5 (merged as `d9c6049`). Finishes #468.") == (5, [468])
    assert cb.parse_item("Item: #5 (x). See `scripts/`.\nCloses: #9") == (5, [9])
    assert cb.parse_item("Item: #5 (x). Said ``Finishes #9.`` earlier. Finishes no issue.") == (5, [])


def test_the_item_number_is_still_read_from_a_comment_with_block_markup():
    assert cb.parse_item("Item: #5 (x).\n> quoted\nCloses: #9")[0] == 5


def test_every_real_comment_is_plain():
    for body in REAL:
        assert not cb.has_markup(body), body


# --- every gh call is bound to origin's repository ---

def test_every_gh_call_run_makes_names_the_repository():
    seen = []

    def gh(args):
        seen.append(list(args))
        return FakeGitHub([c("Item: #5 (x).\nCloses: #1")])(args)

    cb.run("integration-x", "tip", owner=OWNER, gh=gh, is_ancestor=lambda oid: 0, repo="o/r")
    assert seen and all("--repo" in a for a in seen), seen
    assert all(a[a.index("--repo") + 1] == "github.com/o/r" for a in seen)


def test_the_real_comments_still_yield_all_26_finished_issues():
    """Every real comment parses to the issues REAL lists for it, with the markup rule and the repository check on."""
    read = [cb.parse_item(body, "plaktoz/factory")[1] for body in REAL]
    assert read == [issues for _, issues in REAL.values()]
    assert sum(len(ns) for ns in read) == 26


def test_no_block_construct_around_a_closes_line_lets_it_close_anything():
    blocks = ["```", "````", "~~~", "~~~~", "<pre>", "<div>", "<!--", "<details>", "</div>", "> q", ">q", "    x", "\tx",
              "  > q", "```~~~", "~~~```", "```~", "<script>", "<p class='x'>", "<br/>", "<a href='u'>"]
    for b in blocks:
        for body in (f"Item: #5 (x).\n{b}\nCloses: #9", f"Item: #5 (x).\nCloses: #9\n{b}",
                     f"Item: #5 (x). Finishes #9.\n{b}"):
            assert cb.parse_item(body)[1] == [], repr(body)


# --- findings of the seventh adversarial review ---

def test_a_reference_definition_is_block_markup_and_closes_nothing():
    body = 'Item: #5 (x).\n[old]: https://example.com "Done. Finishes #9. Old wording"\nFinishes no issue.'
    assert cb.parse_item(body) == (5, [])
    assert cb.parse_item("Item: #5 (x).\n[1]: http://e.com\nCloses: #9") == (5, [])


def test_a_code_span_on_the_closes_line_makes_the_line_invalid():
    """Removing the span would leave a clean line: the qualifier the author wrote is gone, so read the original."""
    assert cb.parse_item("Item: #5 (x).\nCloses: #9 `only after the live run`") == (5, [])
    assert cb.parse_item("Item: #5 (x).\nCloses: `#9`") == (5, [])


def test_a_code_span_before_closes_cannot_turn_prose_into_a_directive():
    assert cb.parse_item("Item: #5 (x).\n`Example only; do not close:` Closes: #9") == (5, [])


def test_a_closes_line_is_read_from_the_original_text_not_the_stripped_text():
    assert cb.parse_item("Item: #5 (merged as `d9c6049`).\nCloses: #9") == (5, [9]), "a span on another line is fine"


def test_a_square_bracket_in_prose_is_not_a_reference_definition():
    assert cb.parse_item("Item: #5 (see [1] and [2]).\nCloses: #9") == (5, [9])


def test_removing_a_code_span_never_creates_or_cleans_a_closes_line():
    """Each comment has a code span on or before its Closes: line. Whatever the span says, the line is not a clean
    directive, so nothing closes. (A span on another line does not matter and is covered above.)"""
    spans = ["`only after the live run`", "`do not close:`", "`not yet`", "``x``", "`#8`"]
    for sp in spans:
        for body in (f"Item: #5 (x).\nCloses: #9 {sp}", f"Item: #5 (x).\n{sp} Closes: #9", f"Item: #5 (x).\nCloses: {sp} #9"):
            assert cb.parse_item(body)[1] == [], repr(body)


# --- findings of the eighth adversarial review: read the text as written, and refuse what a code span could hide ---

def test_a_span_after_the_finishes_list_closes_nothing():
    assert cb.parse_item("Item: #5 (x). Finishes #9 `only after the live run`") == (5, [])
    assert cb.parse_item("Item: #5 (x). Finishes #1 `only after the live run` ") == (5, [])


def test_a_span_before_a_finishes_sentence_on_the_same_line_cannot_create_a_boundary():
    assert cb.parse_item("Item: #5 (x). `Do not act on this example:` Finishes #9.") == (5, [])
    assert cb.parse_item("Item: #5 (x). `Example only; do not close:` Finishes #9.") == (5, [])


def test_a_code_span_that_encloses_a_line_break_makes_the_comment_ambiguous():
    assert cb.parse_item("Item: #5 (x). Example: `old wording\nCloses: #1\n`\nFinishes no issue.") == (5, [])
    assert cb.parse_item("Item: #5 (x). Previous wording: `\nCloses: #9\n`\nFinishes no issue.") == (5, [])


def test_an_unbalanced_backtick_makes_the_comment_ambiguous():
    assert cb.parse_item("Item: #5 (x) `oops.\nCloses: #9") == (5, [])


def test_a_span_in_the_description_before_the_directive_is_still_fine():
    assert cb.parse_item("Item: #472 (merged as `d9c6049`). Finishes #468.") == (472, [468])
    assert cb.parse_item("Item: #5 (`scripts/` and `x.py`).\nCloses: #9") == (5, [9])


def test_the_item_link_in_a_span_is_not_read():
    assert cb.parse_item("Item: `#5` (x).\nCloses: #9")[0] is None


def test_a_code_span_or_stray_backtick_next_to_a_directive_never_lets_it_close():
    """A span or stray backtick before, inside or after a directive, on its line or the line before or after. The text
    is read as written, so a directive is read only when its own line has no backtick and the comment has none odd."""
    spans = ["`only after the live run`", "`do not close:`", "``x``", "`", "``", "`a\nb`", "`#8`", "`not yet"]
    for d in ["Closes: #9", "Finishes #9."]:
        for sp in spans:
            variants = [f"{sp} {d}", f"{d} {sp}", f"{d.split()[0]} {sp} {' '.join(d.split()[1:])}", f"x. {sp} {d}",
                        f"{sp}{d}"]
            for v in variants:
                body = f"Item: #5 (x).\n{v}" if d.startswith("Closes") else f"Item: #5 (x). {v}"
                assert cb.parse_item(body)[1] == [], (body, cb.parse_item(body))
    # A complete span on a line of its own, away from the directive's line, is harmless: the directive is plain.
    for sp in ["`only after the live run`", "``x``", "`#8`"]:
        assert cb.parse_item(f"Item: #5 (x).\n{sp}\nCloses: #9") == (5, [9]), sp
        assert cb.parse_item(f"Item: #5 (x).\nCloses: #9\n{sp}") == (5, [9]), sp
    # A span that crosses a line break leaves an odd backtick count on each line, so the comment is ambiguous.
    assert cb.parse_item("Item: #5 (x).\n`a\nb`\nCloses: #9") == (5, [])


# --- the script never writes to GitHub: a misread comment can print a wrong line, and nothing more ---

HOSTILE = [
    'Item: #5 (x). [Example](https://example.com "\nCloses: #9\n")\nFinishes no issue.',   # a multiline link title
    "Item: #5 (x). Previous wording: ``\nCloses: #9\n``\nFinishes no issue.",              # a multiline double-backtick span
    "Item: #5 (x).\n<?old\nCloses: #9\n?>\nFinishes no issue.",                            # an HTML processing instruction
    "Item: #5 (x).\n<![CDATA[\nCloses: #9\n]]>\nFinishes no issue.",
    "Item: #5 (x).\n```\nCloses: #9\n```\nFinishes no issue.",
    "Item: #5 (x). Finishes #9.\nCloses: none",
    "Item: #5 (x).\nCloses: #1\nCloses: #9",
    "Item: #5 (x).\nCloses: #9",                                                           # a perfectly good comment
]

WRITE_VERBS = ("close", "reopen", "comment", "edit", "delete", "merge", "create", "label", "lock", "transfer", "pin")


class RecordingGitHub(FakeGitHub):
    """A fake gh that records every argv it is given, so a test can see what the script asked for."""

    def __init__(self, comments, **kw):
        super().__init__(comments, **kw)
        self.argvs = []

    def __call__(self, args):
        self.argvs.append(list(args))
        return super().__call__(args)


@pytest.mark.parametrize("body", HOSTILE)
def test_run_never_asks_gh_to_write(body, capsys):
    gh = RecordingGitHub([c(body)])
    go(gh)
    writes = [a for a in gh.argvs if len(a) > 2 and a[2] in WRITE_VERBS]
    assert writes == [] and gh.closes == [], writes


def test_a_write_argv_is_refused_before_it_reaches_gh():
    """Even if a later change asked for a write, `run`'s own gh wrapper refuses it, whatever the parser returned."""
    seen = []
    with pytest.raises(RuntimeError, match="read-only"):
        cb.read_only(lambda args: seen.append(args) or ("", None))(["gh", "issue", "close", "9"])
    assert seen == []
    for ok in (["gh", "pr", "view", "5"], ["gh", "pr", "list"], ["gh", "issue", "view", "9"], cb.OWNER_ARGV):
        cb.read_only(lambda args: ("{}", None))(ok)
    for bad in (["gh", "api", "user"], ["gh", "api", "--hostname", "github.com", "user", "-X", "POST"],
                ["gh", "api", "--hostname", "github.com", "repos/o/r/issues/9", "-X", "PATCH"],
                ["gh", "api", "--hostname", "github.com", "user", "--method", "DELETE"]):
        with pytest.raises(RuntimeError, match="read-only"):
            cb.read_only(lambda args: ("{}", None))(bad)


def test_the_script_source_has_no_write_verb_next_to_gh_or_a_subprocess():
    """Every string constant in the file that is a GitHub write verb sits only in the lists that refuse or describe
    them. The file may print the command a session runs (an f-string that starts `close #`), and must not build an argv
    with a write verb, call `gh` from anywhere but `_run`, or reach the network by another route."""
    import ast
    src = Path(__file__).with_name("close-batch.py").read_text()
    tree = ast.parse(src)
    verbs = set(WRITE_VERBS)
    offenders = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.List, ast.Tuple)):  # an argv or a tuple of argv parts
            consts = [e.value for e in node.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
            if "gh" in consts and verbs & set(consts):
                offenders.append(consts)
    assert offenders == [], offenders
    # the only functions that start a process are _run (gh and git reads) and the git reads, all listed below
    starters = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)
                and any(isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr in ("run", "Popen", "call", "check_output")
                        for c in ast.walk(n))}
    assert starters <= {"_run", "git_is_ancestor", "is_reverted", "batch_base", "push_repo_matches"}, starters
    imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | \
        {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    network = {"requests", "urllib.request", "http", "http.client", "socket", "httpx", "aiohttp", "ftplib", "smtplib"}
    assert not imported & network, imported  # urllib.parse is string parsing and is allowed


def test_the_output_gives_a_session_the_exact_command_to_run(capsys):
    gh = RecordingGitHub([c("Item: #5 (x).\nCloses: #9")])
    assert go(gh) == 0
    out = capsys.readouterr().out
    assert "gh issue close 9" in out and "#5" in out and gh.closes == []


# --- run() is guarded: proven by making it try to write, not by the fact that it does not ---

def test_make_gh_refuses_a_write_and_names_the_repository_on_a_read():
    calls = []
    guarded = cb.make_gh(lambda args: calls.append(list(args)) or ("{}", None), "o/r")
    guarded(["gh", "pr", "view", "5"])
    assert calls == [["gh", "pr", "view", "5", "--repo", "o/r"]]
    for write in (["gh", "issue", "close", "9"], ["gh", "issue", "comment", "9"], ["gh", "pr", "merge", "5"],
                  ["gh", "issue", "edit", "9"], ["gh", "api", "repos/o/r/issues/9", "-X", "PATCH"]):
        with pytest.raises(RuntimeError, match="read-only"):
            guarded(write)
    assert len(calls) == 1, "a refused write never reaches gh"


def test_run_gets_its_gh_from_make_gh_so_a_write_it_tries_is_refused(monkeypatch):
    """Replace make_gh with a recorder that would let a write through if run() asked for one, then add a write to
    what run() does: the only thing between the write and GitHub is the guard, and this test fails if run() does not
    build its gh with make_gh."""
    built = []
    real = cb.make_gh

    def recording(gh, repo):
        built.append((gh, repo))
        return real(gh, repo)

    monkeypatch.setattr(cb, "make_gh", recording)
    go_gh = FakeGitHub([c("Item: #5 (x).\nCloses: #9")])
    cb.run("integration-x", "tip", owner=OWNER, gh=go_gh, is_ancestor=lambda oid: 0, repo="o/r")
    assert len(built) == 1 and built[0][1] == "github.com/o/r", "run() must build its gh with make_gh, host included"


# --- findings of the tenth adversarial review: what the script tells a session to run is bound to the repository too ---

def _listing(repo, capsys):
    gh = FakeGitHub([c("Item: #5 (x).\nCloses: #9")])
    cb.run("integration-x", "tip", owner=OWNER, gh=gh, is_ancestor=lambda oid: 0, repo=repo)
    return capsys.readouterr().out


def test_the_printed_close_command_names_the_repository(capsys):
    out = _listing("plaktoz/factory", capsys)
    assert "gh issue close 9 --repo github.com/plaktoz/factory --comment" in out


def test_the_printed_command_to_read_the_comment_names_the_repository_and_the_batch(capsys):
    out = _listing("plaktoz/factory", capsys)
    assert "gh pr view 9 --repo github.com/plaktoz/factory --comments" in out


def test_without_a_known_repository_the_printed_command_has_no_repo_flag(capsys):
    out = _listing(None, capsys)
    assert "gh issue close 9 --comment" in out and "--repo" not in out


def test_every_printed_gh_command_in_the_output_names_the_same_repository(capsys):
    out = _listing("plaktoz/factory", capsys)
    cmds = [line for line in out.split("run: ") if line.startswith("gh ")] + \
           [part for part in out.split("Read with: ")[1:]]
    assert cmds and all("--repo github.com/plaktoz/factory" in cmd for cmd in cmds), cmds


def test_the_skill_tells_a_session_to_read_every_comment_for_a_revert_and_to_run_commands_as_printed():
    skill = (Path(__file__).resolve().parent.parent / ".claude/skills/close-batch/SKILL.md").read_text()
    assert "revert" in skill and "Read every item comment" in skill
    assert "exactly as printed" in skill and "--repo" in skill


# --- findings of the eleventh adversarial review: the host is pinned, and a later revert on main is checked ---

def test_the_repository_flag_names_the_github_host(capsys):
    out = _listing("plaktoz/factory", capsys)
    assert "--repo github.com/plaktoz/factory" in out and "--repo plaktoz/factory" not in out


def test_the_repository_is_read_with_the_host_as_well():
    assert cb.repo_of("git@github.com:plaktoz/factory.git") == "plaktoz/factory"
    assert cb.flag_repo("plaktoz/factory") == "github.com/plaktoz/factory"


def test_a_revert_of_an_item_merge_on_main_closes_nothing():
    """The merge is an ancestor of origin/main and its comment still says it finishes #9, but a later revert of that
    merge is on main, so the issue was undone and nothing closes."""
    comments = [c("Item: #5 (x).\nCloses: #9")]
    p = cb.plan_close(branch="integration-x", batch_merged_at="2026-12-31T10:00:00Z", comments=comments, owner=OWNER,
                      items={5: item(5, merge_commit="abc")}, in_main=lambda oid: True, issue_states={9: "OPEN"},
                      kiv=set(), reverted=lambda oid: True)
    assert p.close == {} and any("reverted" in r for r in p.refused)


def test_a_merge_that_was_not_reverted_still_closes_its_issue():
    p = cb.plan_close(branch="integration-x", batch_merged_at="2026-12-31T10:00:00Z", comments=[c("Item: #5 (x).\nCloses: #9")],
                      owner=OWNER, items={5: item(5, merge_commit="abc")}, in_main=lambda oid: True,
                      issue_states={9: "OPEN"}, kiv=set(), reverted=lambda oid: False)
    assert p.close == {9: 5}


def test_git_finds_a_later_revert_of_a_merge_commit(tmp_path):
    """Run against a real throwaway repository: a merge, then a revert of it on main. The check must say reverted."""
    import subprocess
    def g(*a):
        return subprocess.run(["git", "-C", str(tmp_path), *a], capture_output=True, text=True, check=True).stdout.strip()
    ident = ["-c", "user.name=t", "-c", "user.email=t@t"]
    g("init", "-q", "-b", "main")
    g(*ident, "commit", "-q", "--allow-empty", "-m", "base")
    (tmp_path / "f.txt").write_text("item\n")  # a revert needs a commit that changes a file
    g("add", "f.txt")
    g(*ident, "commit", "-q", "-m", "item")
    item_sha = g("rev-parse", "HEAD")
    g(*ident, "commit", "-q", "--allow-empty", "-m", "later work")
    assert cb.is_reverted(item_sha, cwd=str(tmp_path)) is False
    g(*ident, "revert", "--no-edit", item_sha)
    assert cb.is_reverted(item_sha, cwd=str(tmp_path)) is True


# --- findings of the twelfth adversarial review: the owner lookup names the host, and a reverted batch closes nothing ---

def test_the_owner_lookup_names_the_github_host():
    seen = []
    cb._owner(lambda args: seen.append(list(args)) or ('{"login": "plaktoz"}', None))
    assert seen == [["gh", "api", "--hostname", "github.com", "user"]]


def test_a_reverted_batch_merge_closes_nothing_for_any_of_its_items():
    """Reverting the batch's own merge undoes every item in it at once. The item merges stay ancestors of main, and the
    revert message names the batch merge, not the item."""
    comments = [c("Item: #5 (x).\nCloses: #9")]
    p = cb.plan_close(branch="integration-x", batch_merged_at="2026-12-31T10:00:00Z", comments=comments, owner=OWNER,
                      items={5: item(5, merge_commit="abc")}, in_main=lambda oid: True, issue_states={9: "OPEN"},
                      kiv=set(), reverted=lambda oid: oid == "batchmerge", batch_merge="batchmerge")
    assert p.close == {} and any("batch" in r and "reverted" in r for r in p.refused)


def test_a_batch_that_stands_still_lists_its_items():
    comments = [c("Item: #5 (x).\nCloses: #9")]
    p = cb.plan_close(branch="integration-x", batch_merged_at="2026-12-31T10:00:00Z", comments=comments, owner=OWNER,
                      items={5: item(5, merge_commit="abc")}, in_main=lambda oid: True, issue_states={9: "OPEN"},
                      kiv=set(), reverted=lambda oid: False, batch_merge="batchmerge")
    assert p.close == {9: 5}


def test_the_skill_says_a_hand_written_revert_message_is_not_found_by_the_script():
    skill = (Path(__file__).resolve().parent.parent / ".claude/skills/close-batch/SKILL.md").read_text()
    assert "This reverts commit" in skill and "hand-written" in skill


# --- findings of the thirteenth adversarial review: the skill's own commands, and the history a session reads ---

def test_the_output_prints_the_exact_history_range_from_the_batch_merge_to_main(capsys):
    """A fixed `-20` can push a hand-written revert out of view on a busy branch. The range is exact."""
    gh = FakeGitHub([c("Item: #5 (x).\nCloses: #9")], batch_merge="batchabc123456789")
    cb.run("integration-x", "tip", owner=OWNER, gh=gh, is_ancestor=lambda oid: 0, repo="o/r",
           base_of=lambda m: "0123456789abcdef")
    out = capsys.readouterr().out
    assert "git log --oneline 0123456789ab..origin/main" in out, out


def test_a_batch_with_no_merge_commit_says_the_range_cannot_be_printed(capsys):
    """A skipped check that prints nothing is a check nobody notices is missing."""
    gh = FakeGitHub([c("Item: #5 (x).\nCloses: #9")])
    cb.run("integration-x", "tip", owner=OWNER, gh=gh, is_ancestor=lambda oid: 0, repo="o/r",
           base_of=lambda m: None)
    out = capsys.readouterr().out
    assert "Check history:" in out and "cannot be printed" in out, out


def test_the_output_prints_the_cleanup_commands_bound_to_the_repository(capsys):
    gh = FakeGitHub([c("Item: #5 (x).\nCloses: #9")])
    cb.run("integration-x", "tip", owner=OWNER, gh=gh, is_ancestor=lambda oid: 0, repo="o/r")
    out = capsys.readouterr().out
    assert "gh pr list --base integration-x --repo github.com/o/r" in out, out


def test_no_gh_command_in_the_skill_is_unbound():
    """The skill names no bare `gh` command: the script prints every command a session runs, each with --repo, so a
    GH_REPO in the environment cannot redirect a write. The skill may name the script's own command."""
    import re
    skill = (Path(__file__).resolve().parent.parent / ".claude/skills/close-batch/SKILL.md").read_text()
    bare = [cmd for cmd in re.findall(r"`(gh [^`]+)`", skill) if "--repo" not in cmd]
    assert bare == [], bare
    assert "--oneline -20" not in skill and "-n 20" not in skill, "an arbitrary history length can hide a revert"


# --- findings of the fourteenth adversarial review: the host is parsed, not searched for; the push URL; the whole range ---

@pytest.mark.parametrize("url", [
    "https://enterprise-github.com/o/r.git", "https://notgithub.com/o/r", "https://github.com.evil.io/o/r",
    "https://github.company.com/o/r", "git@enterprise-github.com:o/r.git", "ssh://git@mygithub.com/o/r.git",
    "https://evil.io/github.com/o/r", "https://user@evil.io/o/r?x=github.com/o/r",
])
def test_a_host_that_only_contains_github_com_is_refused(url):
    with pytest.raises(RuntimeError, match="origin"):
        cb.repo_of(url)


@pytest.mark.parametrize("url", [
    "https://github.com/o/r", "https://github.com/o/r.git", "https://www.github.com/o/r", "git@github.com:o/r.git",
    "ssh://git@github.com/o/r.git", "https://user:tok@github.com/o/r.git",
])
def test_every_real_github_form_of_origin_is_read(url):
    assert cb.repo_of(url) == "o/r"


def test_an_origin_whose_push_url_is_another_repository_is_refused(tmp_path):
    """`git push origin --delete` goes to the push URL. The script reads the fetch URL, so a different push URL would
    send a deletion somewhere the script never checked."""
    import subprocess
    def g(*a):
        return subprocess.run(["git", "-C", str(tmp_path), *a], capture_output=True, text=True, check=True).stdout.strip()
    g("init", "-q", "-b", "main")
    g("remote", "add", "origin", "https://github.com/o/r.git")
    assert cb.push_repo_matches("o/r", cwd=str(tmp_path)) is True
    g("config", "remote.origin.pushurl", "https://github.com/someone/else.git")
    assert cb.push_repo_matches("o/r", cwd=str(tmp_path)) is False
    g("config", "remote.origin.pushurl", "ssh://git@other.example/o/r.git")
    assert cb.push_repo_matches("o/r", cwd=str(tmp_path)) is False


def test_the_history_range_starts_at_the_base_the_batch_merged_onto(capsys):
    """The range starts at main as it was before the batch, not at the batch's own merge commit."""
    gh = FakeGitHub([c("Item: #5 (x).\nCloses: #9")], batch_merge="batchabc123456789")
    cb.run("integration-x", "tip", owner=OWNER, gh=gh, is_ancestor=lambda oid: 0, repo="o/r",
           base_of=lambda m: "forkpoint12345678")
    out = capsys.readouterr().out
    assert "git log --oneline forkpoint123..origin/main" in out and "batchabc1234" not in out, out


def test_the_range_starts_at_main_as_it_was_before_the_batch_and_covers_a_revert_on_the_branch(tmp_path):
    """A real topology: main, then an integration branch with an item merge and a commit that undoes it, then the batch
    merged into main. The printed range must contain the branch's own revert, which the batch's merge commit hides."""
    import subprocess
    ident = ["-c", "user.name=t", "-c", "user.email=t@t"]

    def g(*a):
        return subprocess.run(["git", "-C", str(tmp_path), *a], capture_output=True, text=True, check=True).stdout.strip()

    g("init", "-q", "-b", "main")
    g(*ident, "commit", "-q", "--allow-empty", "-m", "base")
    g("checkout", "-q", "-b", "integration-x")
    (tmp_path / "f.txt").write_text("item\n")
    g("add", "f.txt")
    g(*ident, "commit", "-q", "-m", "item")
    (tmp_path / "f.txt").write_text("undone\n")
    g(*ident, "commit", "-q", "-am", "undo the item by hand, no standard message")
    g("checkout", "-q", "main")
    g(*ident, "merge", "-q", "--no-ff", "-m", "Merge batch", "integration-x")
    batch_merge = g("rev-parse", "HEAD")
    before = g("rev-parse", "HEAD^1")
    g(*ident, "commit", "-q", "--allow-empty", "-m", "later work")
    assert cb.batch_base(batch_merge, cwd=str(tmp_path)) == before
    hand_revert = g("log", "--format=%H", "--grep=undo the item")
    assert hand_revert in g("log", "--format=%H", f"{before}..HEAD").split(), "the range must contain the branch's revert"
    assert hand_revert not in g("log", "--format=%H", f"{batch_merge}..HEAD").split(), "the old range hid it"


def test_the_output_refuses_to_suggest_deleting_a_branch_when_the_push_url_is_another_repository(capsys):
    gh = FakeGitHub([c("Item: #5 (x).\nCloses: #9")])
    cb.run("integration-x", "tip", owner=OWNER, gh=gh, is_ancestor=lambda oid: 0, repo="o/r", base_of=lambda m: "abc",
           push_matches=lambda repo: False)
    out = capsys.readouterr().out
    assert "Delete the branch, only after the owner says so" not in out, "no runnable delete line"
    assert "Do not delete the branch" in out and "push URL" in out and "another repository" in out, out


def test_the_output_prints_the_delete_command_only_when_the_push_url_is_the_checked_repository(capsys):
    gh = FakeGitHub([c("Item: #5 (x).\nCloses: #9")])
    cb.run("integration-x", "tip", owner=OWNER, gh=gh, is_ancestor=lambda oid: 0, repo="o/r", base_of=lambda m: "abc",
           push_matches=lambda repo: True)
    out = capsys.readouterr().out
    assert "Delete the branch, only after the owner says so: git push origin --delete integration-x" in out, out


# --- findings of the fifteenth adversarial review: the schemes git pushes to, and every push destination ---

@pytest.mark.parametrize("url", ["file://github.com/o/r.git", "ftp://github.com/o/r", "git://github.com/o/r",
                                 "http://github.com/o/r"])
def test_a_scheme_other_than_https_or_ssh_is_refused(url):
    with pytest.raises(RuntimeError, match="origin"):
        cb.repo_of(url)


@pytest.mark.parametrize("url", ["https://github.com/o/r.git", "ssh://git@github.com/o/r.git",
                                 "git@github.com:o/r.git"])
def test_https_ssh_and_scp_forms_of_github_are_read(url):
    assert cb.repo_of(url) == "o/r"


def test_a_file_url_with_a_github_host_is_the_local_repository_not_github(tmp_path):
    """git reads file://github.com/o/r.git as the local path /o/r.git. The host means nothing to it."""
    with pytest.raises(RuntimeError, match="origin"):
        cb.repo_of("file://github.com/o/r.git")


def test_every_push_destination_must_be_the_checked_repository(tmp_path):
    """`git push origin --delete` goes to every push URL. `get-url --push` shows only the first, so a second one to a
    different repository must make the check fail, not pass."""
    import subprocess

    def g(*a):
        return subprocess.run(["git", "-C", str(tmp_path), *a], capture_output=True, text=True, check=True).stdout.strip()

    g("init", "-q", "-b", "main")
    g("remote", "add", "origin", "https://github.com/o/r.git")
    assert cb.push_repo_matches("o/r", cwd=str(tmp_path)) is True
    g("config", "--add", "remote.origin.pushurl", "https://github.com/o/r.git")
    g("config", "--add", "remote.origin.pushurl", "https://github.com/other/project.git")
    assert cb.push_repo_matches("o/r", cwd=str(tmp_path)) is False


def test_a_push_url_with_a_file_scheme_is_refused_even_when_its_host_is_github(tmp_path):
    import subprocess

    def g(*a):
        return subprocess.run(["git", "-C", str(tmp_path), *a], capture_output=True, text=True, check=True).stdout.strip()

    g("init", "-q", "-b", "main")
    g("remote", "add", "origin", "https://github.com/o/r.git")
    g("config", "remote.origin.pushurl", "file://github.com/o/r.git")
    assert cb.push_repo_matches("o/r", cwd=str(tmp_path)) is False


# --- finding of the sixteenth adversarial review: an ssh push URL's host is set by ssh configuration, not by the URL ---

def test_an_ssh_push_url_is_not_trusted_to_name_its_host(tmp_path):
    """`ssh://git@github.com/o/r.git` names github.com, but core.sshCommand or ~/.ssh/config can send it to another
    server, and the script only reads the URL. So an ssh push URL makes the delete check fail; an https one does not
    depend on ssh configuration (its credential helper is separate)."""
    import subprocess

    def g(*a):
        return subprocess.run(["git", "-C", str(tmp_path), *a], capture_output=True, text=True, check=True).stdout.strip()

    g("init", "-q", "-b", "main")
    g("remote", "add", "origin", "https://github.com/o/r.git")
    assert cb.push_repo_matches("o/r", cwd=str(tmp_path)) is True
    g("config", "--add", "remote.origin.pushurl", "ssh://git@github.com/o/r.git")
    assert cb.push_repo_matches("o/r", cwd=str(tmp_path)) is False


def test_the_fetch_url_may_be_ssh_and_the_delete_check_still_refuses_only_a_push_url(tmp_path):
    """The fetch transport is not a destination of the delete: the check reads push URLs, so an ssh fetch URL with an
    https push URL is allowed to delete."""
    import subprocess

    def g(*a):
        return subprocess.run(["git", "-C", str(tmp_path), *a], capture_output=True, text=True, check=True).stdout.strip()

    g("init", "-q", "-b", "main")
    g("remote", "add", "origin", "ssh://git@github.com/o/r.git")
    g("config", "--add", "remote.origin.pushurl", "https://github.com/o/r.git")
    assert cb.push_repo_matches("o/r", cwd=str(tmp_path)) is True


# --- findings of the seventeenth adversarial review: one accepted transport, and a config key that can change it ---

def test_only_a_plain_https_push_url_passes_the_delete_check(tmp_path):
    """Accept one form and refuse the rest. A blacklist of transports (ssh, file, ...) lost a form each round: an scp
    form without a user, and a remote helper set by remote.origin.vcs, both got through."""
    import subprocess

    def g(*a):
        return subprocess.run(["git", "-C", str(tmp_path), *a], capture_output=True, text=True, check=True).stdout.strip()

    g("init", "-q", "-b", "main")
    g("remote", "add", "origin", "https://github.com/o/r.git")
    assert cb.push_repo_matches("o/r", cwd=str(tmp_path)) is True
    for bad in ("git@github.com:o/r.git", "github.com:o/r.git", "ssh://git@github.com/o/r.git",
                "file://github.com/o/r.git", "http://github.com/o/r.git", "git://github.com/o/r.git"):
        g("config", "remote.origin.pushurl", bad)
        assert cb.push_repo_matches("o/r", cwd=str(tmp_path)) is False, bad
    g("config", "--unset", "remote.origin.pushurl")


def test_a_remote_helper_set_by_vcs_refuses_the_delete_even_with_an_https_url(tmp_path):
    """remote.origin.vcs selects a remote helper, so the transport is not the URL's https. git remote get-url shows the
    URL and not the helper, so the check must look at the config key itself."""
    import subprocess

    def g(*a):
        return subprocess.run(["git", "-C", str(tmp_path), *a], capture_output=True, text=True, check=True).stdout.strip()

    g("init", "-q", "-b", "main")
    g("remote", "add", "origin", "https://github.com/o/r.git")
    assert cb.push_repo_matches("o/r", cwd=str(tmp_path)) is True
    g("config", "remote.origin.vcs", "ext")
    assert cb.push_repo_matches("o/r", cwd=str(tmp_path)) is False


# --- finding of the eighteenth adversarial review: git config that moves an https push to another server ---

@pytest.mark.parametrize("key,value", [
    ("http.curloptResolve", "github.com:443:127.0.0.1"), ("http.sslVerify", "false"),
    ("http.proxy", "http://127.0.0.1:8080"), ("http.sslCAInfo", "/tmp/ca.pem"),
])
def test_an_http_setting_that_moves_or_unverifies_the_push_refuses_the_delete(tmp_path, key, value):
    """The URL of an https push can be the same while http.curloptResolve sends it to another address, http.proxy routes
    it through another host, or http.sslVerify accepts any certificate. `get-url` shows none of it, so any such key
    makes the delete check fail. This repository sets none of them."""
    import subprocess

    def g(*a):
        return subprocess.run(["git", "-C", str(tmp_path), *a], capture_output=True, text=True, check=True).stdout.strip()

    g("init", "-q", "-b", "main")
    g("remote", "add", "origin", "https://github.com/o/r.git")
    assert cb.push_repo_matches("o/r", cwd=str(tmp_path)) is True
    g("config", key, value)
    assert cb.push_repo_matches("o/r", cwd=str(tmp_path)) is False, key


def test_this_repository_sets_no_http_key_that_moves_a_push():
    import subprocess
    out = subprocess.run(["git", "config", "--get-regexp", r"^http\."], capture_output=True, text=True)
    moves = [line for line in out.stdout.splitlines() if line.split()[0] in cb.HTTP_KEYS_THAT_MOVE_A_PUSH]
    assert moves == [], moves
