"""Run from the repo root: python3 -I -m pytest scripts/test_open_work.py"""
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location("open_work", Path(__file__).with_name("open-work.py"))
ow = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ow)

OWNER = "owner"


def issue(n, title="A bug", labels=(), body="", comments=()):
    return {"number": n, "title": title, "labels": [{"name": x} for x in labels], "body": body, "url": f"u/{n}",
            "comments": [{"author": {"login": a}, "body": b} for a, b in comments]}


def bucket(i, open_issues=(), in_flight=None, exists=lambda p: True):
    it = ow.classify_issue(i, owner=OWNER, open_issues=set(open_issues), in_flight=in_flight or {}, exists=exists)
    return it["bucket"], it["reason"]


def test_a_plain_bug_is_ready():
    assert bucket(issue(1))[0] == "ready"


def test_kiv_is_skipped_even_when_it_is_also_a_question():
    assert bucket(issue(1, labels=("kiv", "question"))) == ("skip", "kiv: the owner holds it")


def test_an_issue_an_open_pull_request_carries_is_skipped():
    flight = ow.in_flight_issues([{"number": 9, "body": "Does not close #3. Closed #4 by hand.",
                                   "closingIssuesReferences": [{"number": 1}, {"number": 2}]}])
    assert flight == {1: 9, 2: 9}, "only GitHub's closing links count, not prose that names an issue"
    assert bucket(issue(2), in_flight=flight) == ("skip", "in flight: pull request #9 carries it")


def test_a_question_label_needs_a_decision_even_after_a_sweep_marker():
    assert bucket(issue(1, labels=("question",)))[0] == "decision"
    again = issue(1, labels=("question",), comments=[(OWNER, "<!-- decision-sweep: decided -->")])
    assert bucket(again)[0] == "decision", "the sweep removes the label, so a label put back is a new question"


def test_an_unapproved_spec_needs_a_decision_and_the_owners_approval_makes_it_ready():
    spec_issue = issue(1, title="[Spec] Rename it")
    assert bucket(spec_issue)[0] == "decision"
    spec_issue["comments"] = [{"author": {"login": "someone"}, "body": "Spec approved by the owner"},
                              {"author": {"login": OWNER}, "body": "Not approved yet, see the question above"}]
    assert bucket(spec_issue)[0] == "decision", "only the owner's own approval line counts"
    spec_issue["comments"].append({"author": {"login": OWNER}, "body": "Still waiting: spec approved by the owner is needed"})
    assert bucket(spec_issue)[0] == "decision", "the phrase counts only where a comment opens with it"
    spec_issue["comments"].append({"author": {"login": OWNER}, "body": "Spec approved by the owner in chat"})
    assert bucket(spec_issue)[0] == "ready"


FORM_BODY = "### Goal\n\nRename it.\n\n### Not included\n\nNone.\n\n### Contracts\n\nNone.\n\n### acceptance\n\n- [ ] AC-1\n"
BOLD_BODY = "**Goal.** Rename it.\n\n**Not included.** None.\n\n**Contracts** None.\n\n**Acceptance.**\n- [ ] AC-1\n"


def test_a_body_with_the_four_spec_headings_from_the_issue_form_needs_a_decision():
    assert bucket(issue(1, body=FORM_BODY)) == ("decision", "spec waits on the owner's approval")


def test_a_body_with_the_four_spec_fields_as_bold_leads_needs_a_decision():
    assert bucket(issue(1, body=BOLD_BODY)) == ("decision", "spec waits on the owner's approval")


def test_the_owners_approval_line_moves_a_spec_shaped_body_to_ready():
    i = issue(1, body=BOLD_BODY, comments=[(OWNER, "Spec approved by the owner 2026-12-22")])
    assert bucket(i)[0] == "ready"


def test_a_body_that_names_only_some_spec_fields_or_says_them_in_prose_is_ready():
    i = issue(1, body="The goal is to stop the crash. The acceptance test is below.\n\n"
                      "### Goal\n\nFix it.\n\n**Acceptance.** It passes.\n")
    assert bucket(i)[0] == "ready"


def test_a_sweep_marker_moves_an_issue_to_ready_and_a_not_sure_one_back():
    decided = issue(1, comments=[(OWNER, "Decision ...\n<!-- decision-sweep: decided 2026-12-21 D1 -->")])
    assert bucket(decided) == ("ready", "decided by the owner at decision-sweep")
    reopened = issue(1, comments=[(OWNER, "<!-- decision-sweep: decided -->"),
                                                        (OWNER, "<!-- decision-sweep: open -->")])
    assert bucket(reopened)[0] == "decision"


def test_a_closed_marker_is_skipped_even_while_the_issue_is_still_open():
    i = issue(1, title="[Spec] X", comments=[(OWNER, "<!-- decision-sweep: decided 2026-12-20 D1 -->"),
                                            (OWNER, "<!-- decision-sweep: closed 2026-12-21 D2 -->")])
    assert bucket(i)[0] == "skip"


def test_a_sweep_marker_from_someone_else_counts_for_nothing():
    i = issue(1, title="[Spec] X", comments=[("someone", "<!-- decision-sweep: decided -->")])
    assert bucket(i)[0] == "decision"


def test_blocked_by_an_open_issue_is_blocked_and_by_a_closed_one_is_ready():
    i = issue(1, body="Blocked by #7. Depends on #8.")
    assert bucket(i, open_issues={1, 7, 8}) == ("blocked", "blocked by #7, #8")
    assert bucket(i, open_issues={1})[0] == "ready"
    linked = issue(1)
    linked["blockedBy"] = {"nodes": [{"number": 7}], "totalCount": 1}
    assert bucket(linked, open_issues={1, 7}) == ("blocked", "blocked by #7"), "GitHub's own blocked-by link counts"


def test_lane_files_are_the_backticked_paths_that_exist():
    i = issue(1, body="See `docs/x.md`, `no/such.py`, `a/dir/`, `/etc/hosts` and `../up/x.py`.")
    it = ow.classify_issue(i, owner=OWNER, open_issues=set(), in_flight={}, exists=lambda p: p != "no/such.py")
    assert it["files"] == ["a/dir/", "docs/x.md"]


def test_a_proposed_adr_is_a_decision_unless_a_pull_request_changes_it():
    text = "---\nstatus: proposed\n---\n# Do the thing\n"
    assert ow.classify_adr("docs/adr/a.md", text, {})["bucket"] == "decision"
    assert ow.classify_adr("docs/adr/a.md", text, {"docs/adr/a.md": 4})["bucket"] == "skip"
    assert ow.classify_adr("docs/adr/a.md", "---\nstatus: accepted\n---\n", {}) is None


def test_a_plan_box_that_waits_is_blocked_and_blocks_the_issue_it_names():
    plan = ("- [x] done\n- [ ] #5: no code. Waits on: 14 daily runs.\n- [ ] Write it. Waits on: nothing.\n"
            "- [~] Write it. Waits on: nothing (lane A).\n")
    boxes = ow.classify_plan("docs/plans/p.md", plan, lambda p: True)
    assert [(b["ref"], b["bucket"]) for b in boxes] == [("p box 2", "blocked"), ("p box 3", "judge"), ("p box 4", "judge")]
    five = ow.classify_issue(issue(5), owner=OWNER, open_issues={5}, in_flight={}, exists=lambda p: True)
    ow.carry_plan_waits([five, *boxes])
    assert five["bucket"] == "blocked" and "14 daily runs" in five["reason"]


def test_tasks_md_open_and_started_items_are_judged_and_done_ones_left_out():
    text = ("## Resume here\n\n**Not done:**\n\n1. **Old** history.\n2. **Built** `[x]`.\n"
            "3. **Tutorial** `[~]` left: part 3.\n4. **Pilot** `[ ]` open.\n\n## Log\n- 5. **x** `[ ]`\n")
    got = [(t["ref"], t["reason"]) for t in ow.classify_tasks(text, lambda p: True)]
    assert got == [("tasks.md 3", "started, read what is left"), ("tasks.md 4", "open")]


def test_tasks_md_without_its_not_done_line_stops_the_collector():
    import pytest
    with pytest.raises(SystemExit, match="Not done"):
        ow.classify_tasks("1. **x** `[ ]`\n", lambda p: True)


def test_the_lanes_command_refuses_a_ready_item_with_no_files(tmp_path, capsys):
    f = tmp_path / "items.json"
    f.write_text(json.dumps([ow.item("#1", "issue", "t", "", "ready", "", [])]))
    assert ow.main(["lanes", str(f)]) == 1
    assert "no files for #1" in capsys.readouterr().err


def test_a_ready_item_whose_files_an_open_pull_request_changes_says_so():
    items = [ow.item("#1", "issue", "t", "", "ready", "no hold", ["a.py"]), ow.item("#2", "issue", "t", "", "ready", "x", ["b.py"])]
    ow.flag_open_pr_files(items, {"a.py": 40})
    assert items[0]["reason"] == "no hold; open pull request #40 changes its files" and items[1]["reason"] == "x"


def test_items_that_share_a_file_or_a_folder_share_a_lane():
    def ready(ref, *files):
        return ow.item(ref, "issue", ref, "", "ready", "", files)
    items = [ready("#1", "a.py"), ready("#2", "b.py"), ready("#3", "a.py", "c.py"), ready("#4", "c.py"),
             ready("#5", "skills/x/"), ready("#6", "skills/x/run.sh"), ready("#7"),
             ow.item("#8", "issue", "", "", "decision", "", ["a.py"])]
    got = [[it["ref"] for it in g] for g in ow.lanes(items)]
    assert got == [["#1", "#3", "#4"], ["#5", "#6"], ["#2"], ["#7"]]


def test_the_lanes_command_reads_the_collect_json(tmp_path, capsys):
    f = tmp_path / "items.json"
    f.write_text(json.dumps([ow.item("#1", "issue", "t", "", "ready", "", ["a.py"])]))
    assert ow.main(["lanes", str(f)]) == 0
    assert capsys.readouterr().out.strip() == "Lane A: #1  files: a.py"


def test_an_unmerged_round_plan_claims_the_issue_each_box_opens_with_but_not_a_parked_one():
    plan = ("Goal: x.\n\n- [x] Lane A, #450: split it. (commit abc1234)\n- [ ] A1 (#475): source. Files: `a.py`.\n"
            "- [~] #446: add events after #426 lands.\n- [-] D (#477): parked on #487.\n"
            "- [ ] B: rename; #371's count carries over.\n- [ ] Merge the lanes and deliver.\n")
    assert ow.round_claims({"me/round-1": plan}) == {450: "me/round-1", 475: "me/round-1", 446: "me/round-1"}


def test_an_issue_an_open_round_plans_is_skipped_and_a_held_one_keeps_its_reason():
    items = [ow.classify_issue(issue(n, labels=lbl), owner=OWNER, open_issues=set(), in_flight={}, exists=lambda p: True)
             for n, lbl in ((1, ()), (2, ("kiv",)), (3, ()))]
    ow.skip_open_rounds(items, {1: "me/round-1", 2: "me/round-1"})
    assert [(it["bucket"], it["reason"]) for it in items] == [
        ("skip", "in flight: round branch me/round-1 plans it; resume that round"),
        ("skip", "kiv: the owner holds it"), ("ready", "no hold, question or blocker")]


def test_open_round_plans_reads_only_round_branches_that_main_has_not_merged(tmp_path):
    import subprocess

    def git(*a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=tmp_path, check=True,
                              capture_output=True, text=True).stdout
    git("init", "-q", "-b", "main")
    (tmp_path / "x").write_text("x\n")
    git("add", "."); git("commit", "-q", "-m", "base")
    for branch, merged in (("me/round-open", False), ("me/round-done", True), ("me/fix-it", False)):
        git("checkout", "-q", "-b", branch, "main")
        (tmp_path / "docs" / "plans").mkdir(parents=True, exist_ok=True)
        (tmp_path / "docs" / "plans" / f"{branch.replace('/', '-')}.md").write_text(f"- [ ] #1: {branch}.\n")
        git("add", "."); git("commit", "-q", "-m", branch)
        git("update-ref", f"refs/remotes/origin/{branch}", "HEAD")
        git("checkout", "-q", "main")
        if merged:
            git("merge", "-q", "--no-ff", "-m", "merge", branch)
    git("update-ref", "refs/remotes/origin/main", "main")
    assert ow.open_round_plans(tmp_path) == {"me/round-open": "- [ ] #1: me/round-open.\n"}
