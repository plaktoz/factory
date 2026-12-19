"""plan_files.py: the plan-file rules of AGENTS.md step 2 (#367). Run: python3 -m pytest scripts/docs-check/test_plan_files.py"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plan_files import plan_problems  # noqa: E402

HERE = Path(__file__).resolve().parent


def test_the_issues_reproduction_a_ticked_box_with_no_evidence_is_a_problem():
    problems = plan_problems("docs/plans/x.md", "Goal: x\n- [x] done\n- [ ] next\n")
    assert len(problems) == 1 and "docs/plans/x.md:2" in problems[0] and "evidence" in problems[0]


def test_a_ticked_box_with_a_test_commit_or_command_passes():
    text = ("- [x] parse the file (test: test_parse, commit 3f9a1c0)\n"
            "- [x] wire it (commit 4b2e9d1)\n"
            "- [x] measure it (command: pytest -m unit)\n"
            "- [X] live probe (evidence: run bump-q1w2e ended done)\n"
            "- [ ] ship it\n")
    assert plan_problems("p.md", text) == []


def test_a_word_in_brackets_or_a_short_sha_is_not_evidence():
    assert len(plan_problems("p.md", "- [x] done (soon)\n- [ ] b\n")) == 1
    assert len(plan_problems("p.md", "- [x] done (commit abc)\n- [ ] b\n")) == 1


def test_the_agents_md_example_with_a_six_character_sha_passes():
    assert plan_problems("p.md", "- [x] AC-2 Export runs async (test: test_export_async, commit 3f9a1c)\n- [ ] b\n") == []


def test_a_parked_box_names_its_issue_and_keeps_the_plan_open():
    assert plan_problems("p.md", "- [x] a (test: t1)\n- [-] b blocked by #123\n") == []
    problems = plan_problems("p.md", "- [x] a (test: t1)\n- [-] b blocked\n")
    assert len(problems) == 1 and "p.md:2" in problems[0] and "issue" in problems[0]


def test_a_box_inside_a_fenced_example_is_not_counted():
    text = "Format:\n```\n- [x] Export runs async\n```\n- [ ] real work\n"
    assert plan_problems("p.md", text) == []


def test_a_plan_with_every_box_ticked_is_finished_and_must_be_deleted():
    problems = plan_problems("p.md", "- [x] a (test: t1)\n- [x] b (commit 1234567)\n")
    assert len(problems) == 1 and "delete the plan" in problems[0]


def test_a_plan_with_an_open_box_may_stay_between_pull_requests():
    assert plan_problems("p.md", "- [x] first PR (commit 1234567)\n- [ ] second PR\n") == []


def test_a_file_with_no_boxes_has_no_problems():
    assert plan_problems("p.md", "Goal: one line\n\nNotes.\n") == []


def test_records_reports_a_planted_plan_with_no_evidence(tmp_path):
    """End to end on a scratch repo: records.py reads docs/plans/ and reports the planted fault."""
    import shutil
    root = tmp_path / "repo"
    shutil.copytree(HERE.parents[1], root, ignore=shutil.ignore_patterns(".git", ".venv", "node_modules", ".scratch",
                                                                         "__pycache__", ".claude"))
    (root / "docs" / "plans").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "plans" / "x.md").write_text("Goal: x\n- [x] done\n- [ ] next\n")
    r = subprocess.run([sys.executable, "-I", str(root / "scripts/docs-check/records.py"), str(root)],
                       capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "HOME": str(tmp_path)})
    assert "docs/plans/x.md:2: a ticked box needs its evidence" in r.stdout, r.stdout[-800:]
