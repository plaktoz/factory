"""records.py check 12: the files in docs/insights/. Run: python3 -m pytest scripts/docs-check/test_records_insights.py

`records.py --insights <file>...` checks only the files it is given (the daily run uses it before it commits);
`records.py <root>` checks every docs/insights/*.md and nothing else under the new rule.
"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECORDS = HERE / "records.py"

GOOD = """---
date: 2026-12-21
agent_run: 3f1c2a9e-0000-4000-8000-000000000001
evidence: [PR #453, scripts/docs-check/records.py]
status: observed
---
ADR `empty-batch-is-not-merged` was reviewed four times, and a one-minute probe showed GitHub refuses a pull request
with no commits. The goal of an accepted ADR binds; its method may change.
Candidate rule: before folding an ADR whose method calls an outside system, probe the call.
"""


def check(tmp_path, name, text):
    """records.py --insights on one file at <tmp>/docs/insights/<name>, run from <tmp>, as the daily run does."""
    (tmp_path / "docs/insights").mkdir(parents=True, exist_ok=True)
    (tmp_path / "scripts/docs-check").mkdir(parents=True, exist_ok=True)
    (tmp_path / "scripts/docs-check/records.py").write_text("")  # an evidence path that resolves
    f = tmp_path / "docs/insights" / name
    f.write_text(text)
    r = subprocess.run([sys.executable, "-I", str(RECORDS), "--insights", str(f.relative_to(tmp_path))],
                       cwd=tmp_path, capture_output=True, text=True)
    return r.returncode, r.stdout


def test_a_complete_insight_passes(tmp_path):
    code, out = check(tmp_path, "2026-12-21-adr-goal-binds.md", GOOD)
    assert code == 0, out
    assert "0 problem(s)" in out


def test_an_encoded_insight_names_where_it_is_encoded(tmp_path):
    encoded = GOOD.replace("status: observed", "status: encoded\nencoded_in: scripts/docs-check/records.py::test_x")
    assert check(tmp_path, "2026-12-21-a.md", encoded)[0] == 0
    code, out = check(tmp_path, "2026-12-21-b.md", GOOD.replace("status: observed", "status: encoded"))
    assert code == 1 and "encoded_in" in out, out
    code, out = check(tmp_path, "2026-12-21-c.md", GOOD.replace("status: observed",
                                                                "status: observed\nencoded_in: scripts/docs-check/records.py"))
    assert code == 1 and "encoded_in" in out, out
    code, out = check(tmp_path, "2026-12-21-d.md", encoded.replace("records.py::test_x", "gone.py"))
    assert code == 1 and "scripts/docs-check/gone.py" in out, out


def test_a_promoted_insight_is_kept_with_its_rule(tmp_path):
    promoted = GOOD.replace("status: observed", "status: promoted\nencoded_in: scripts/docs-check/records.py")
    assert check(tmp_path, "2026-12-21-a.md", promoted)[0] == 0


def test_incomplete_front_matter_is_refused(tmp_path):
    cases = {
        "no front matter": GOOD.split("---\n", 2)[2],
        "date": GOOD.replace("date: 2026-12-21\n", ""),
        "agent_run": GOOD.replace("agent_run: 3f1c2a9e-0000-4000-8000-000000000001\n", ""),
        "evidence": GOOD.replace("evidence: [PR #453, scripts/docs-check/records.py]", "evidence: []"),
        "status": GOOD.replace("status: observed", "status: maybe"),
        "body": GOOD.split("---\n", 2)[0] + "---\n" + GOOD.split("---\n", 2)[1] + "---\n\n",
    }
    for what, text in cases.items():
        code, out = check(tmp_path, "2026-12-21-x.md", text)
        assert code == 1, (what, out)
    code, out = check(tmp_path, "2026-12-22-x.md", GOOD)  # the name's date is not the front matter's
    assert code == 1 and "date" in out, out
    code, out = check(tmp_path, "Some_Name.md", GOOD)
    assert code == 1 and "<date>-<slug>.md" in out, out


def test_an_evidence_path_must_resolve(tmp_path):
    code, out = check(tmp_path, "2026-12-21-x.md", GOOD.replace("scripts/docs-check/records.py]", "scripts/nope.py]"))
    assert code == 1 and "scripts/nope.py" in out, out


def test_machine_paths_emails_and_token_shapes_are_refused_and_named(tmp_path):
    body = GOOD.split("Candidate rule")[0]
    cases = {
        "machine path": "The log sits in /Users/someone/.factory/x.",
        "machine path ": "The log sits in /home/someone/.factory/x.",
        "e-mail address": "Ask someone@example.com about it.",
        "ghp_": "The token ghp_" + "a" * 36 + " leaked.",
        "gho_": "gho_" + "B" * 20,
        "github_pat_": "github_pat_" + "1" * 22 + "_" + "x" * 10,
        "sk-": "key sk-" + "abcd1234" * 3,
        "xox": "xoxb-" + "1234567890-abcdefghij",
        "AKIA": "AKIA" + "ABCDEFGHIJKLMNOP",
    }
    for rule, leak in cases.items():
        code, out = check(tmp_path, "2026-12-21-x.md", body + leak + "\n")
        assert code == 1, (rule, out)
        assert rule.strip() in out, (rule, out)


def test_words_that_only_look_like_token_prefixes_pass(tmp_path):
    body = GOOD.split("Candidate rule")[0]
    for text in ("Run scripts/task-record.py write before the push.",  # `sk-` inside a word
                 "The disk-full case is handled.",
                 "A short sk-abc is not a key.",
                 "AKIA alone is a word, and so is xox.",
                 "Mention `@plaktoz` is not an e-mail."):
        code, out = check(tmp_path, "2026-12-21-x.md", body + text + "\n")
        assert code == 0, (text, out)


def test_a_full_run_checks_docs_insights_and_nothing_else(tmp_path):
    """records.py <root> on a copy of this repo: a planted leak in docs/insights/ fails; the same text elsewhere passes."""
    root = tmp_path / "repo"
    shutil.copytree(HERE.parents[1], root, ignore=shutil.ignore_patterns(".git", ".venv", "node_modules", ".scratch",
                                                                         "__pycache__", ".claude"))
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "b"],
                   cwd=root, check=True)
    subprocess.run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=root, check=True)
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path)}  # no gh: check 9 is skipped with a note

    def run():
        return subprocess.run([sys.executable, "-I", str(RECORDS), str(root)], capture_output=True, text=True, env=env)
    (root / "docs/insights").mkdir(exist_ok=True)
    (root / "docs/insights/README.md").write_text("# Insights\n\nNo front matter: the README is not an insight.\n")
    (root / "docs/research/leak-elsewhere.md").write_text("A path outside docs/insights: /Users/someone/x\n")
    r = run()
    assert "docs/insights" not in r.stdout and "leak-elsewhere" not in r.stdout, r.stdout[-800:]
    (root / "docs/insights/2026-12-21-x.md").write_text(GOOD.replace("probe the call.", "probe /Users/someone/x."))
    r = run()
    assert r.returncode == 1
    assert "docs/insights/2026-12-21-x.md" in r.stdout and "machine path" in r.stdout, r.stdout[-800:]
