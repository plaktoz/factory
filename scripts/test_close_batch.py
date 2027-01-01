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


# --- findings of the first adversarial review ---

def test_a_later_refs_sentence_that_says_finishes_closes_nothing():
    body = "Item: #5 (x). Finishes #1. Refs #2, which finishes #3 later."
    assert cb.parse_item(body) == (5, [1])


def test_the_word_finishes_inside_a_refs_sentence_is_not_a_finishes_sentence():
    body = "Item: #5 (x). Refs #1, which finishes #2 only after the live run. Finishes no issue."
    assert cb.parse_item(body) == (5, [])


def test_the_word_finishes_inside_the_item_description_is_not_a_finishes_sentence():
    assert cb.parse_item("Item: #5 (finishes #9 later). Finishes no issue.") == (5, [])


def test_a_version_number_inside_the_finishes_sentence_does_not_end_it():
    assert cb.parse_item("Item: #5 (x). Finishes #1 with version 2.4.1.") == (5, [1])
    assert cb.parse_item("Item: #5 (x). Finishes #1 and #2 on Python 3.13.0. Refs #3.") == (5, [1, 2])


def test_finishes_after_a_colon_still_counts():
    assert cb.parse_item("Item: #5 (x): Finishes #1.") == (5, [1])


def test_a_lookup_that_fails_decides_nothing():
    with pytest.raises(RuntimeError):
        cb.lookup(lambda args: (None, "HTTP 503"), ["gh", "pr", "view", "5"])


def test_a_lookup_that_finds_no_such_record_is_none():
    assert cb.lookup(lambda args: (None, "GraphQL: Could not resolve to a PullRequest with the number of 5"),
                     ["gh", "pr", "view", "5"]) is None


def test_a_lookup_that_succeeds_is_the_json():
    assert cb.lookup(lambda args: ('{"state": "OPEN"}', None), ["gh", "issue", "view", "5"]) == {"state": "OPEN"}
