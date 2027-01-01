"""Tests for insights.py (the hook and its spool) and scripts/insights-daily.sh. Run: python3 -I .claude/hooks/test_insights.py

The hook runs on a fixture transcript in a temporary git repo. The daily script runs against a throwaway repo whose
origin is a local bare repo, with stub `claude` and `gh` on PATH and HOME in a temporary folder, so no model is
called, nothing leaves the machine and no message is sent.
"""
import json, os, re, shutil, subprocess, tempfile, unittest
from pathlib import Path

HOOK = Path(__file__).with_name("insights.py")
REPO = HOOK.parents[2]
DAILY = REPO / "scripts" / "insights-daily.sh"
CLEAN_ENV = {k: v for k, v in os.environ.items()
             if k not in ("ADVERSARIAL_REVIEWER", "FACTORY_TASK_DIR", "INSIGHTS_JUDGE", "GIT_DIR", "GIT_WORK_TREE")}
RULE = "─" * 49


def block(text, closed=True):
    return f"`★ Insight ─────────────────────────────────────`\n{text}\n" + (f"`{RULE}`" if closed else "")


def assistant(*texts, branch="main"):
    return {"type": "assistant", "gitBranch": branch, "sessionId": "s1", "timestamp": "2026-12-24T10:00:00Z",
            "message": {"role": "assistant", "content": [{"type": "text", "text": t} for t in texts]}}


def git(cwd, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, check=True,
                          capture_output=True, text=True).stdout


class HookTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        self.transcript = self.tmp / "session.jsonl"
        self.transcript.write_text("")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def add(self, *entries):
        with self.transcript.open("a") as f:
            for e in entries:
                f.write(json.dumps(e) + "\n")

    def hook(self, event="Stop", stdin=None, cwd=None, **env):
        payload = stdin if stdin is not None else json.dumps(
            {"hook_event_name": event, "session_id": "s1", "transcript_path": str(self.transcript),
             "cwd": str(cwd or self.repo)})
        p = subprocess.run(["python3", "-I", str(HOOK)], input=payload, capture_output=True, text=True,
                           env={**CLEAN_ENV, **env}, cwd=self.tmp)
        self.assertEqual((p.returncode, p.stdout), (0, ""), p.stderr)
        return p

    def spool_dir(self):
        return Path(git(self.repo, "rev-parse", "--path-format=absolute", "--git-common-dir").strip(), "factory-insights")

    def spooled(self):
        f = self.spool_dir() / "spool.jsonl"
        return [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []

    def test_two_blocks_are_spooled_once_and_a_second_stop_adds_nothing(self):  # AC-1
        self.add({"type": "user", "message": {"role": "user", "content": "hi"}},
                 assistant("Some text.\n\n" + block("- First insight about `records.py`."), branch="plaktoz/x"),
                 assistant(block("- Second insight,\n  over two lines.") + "\n\nMore text."))
        self.hook()
        got = self.spooled()
        self.assertEqual([e["text"] for e in got],
                         ["- First insight about `records.py`.", "- Second insight,\n  over two lines."])
        self.assertEqual(got[0]["branch"], "plaktoz/x")
        self.assertEqual(got[0]["session_id"], "s1")
        self.hook()
        self.hook("SessionEnd")
        self.assertEqual(len(self.spooled()), 2)

    def test_the_same_insight_again_is_deduped_by_its_normalised_text(self):
        self.add(assistant(block("- One  insight.")))
        self.hook()
        self.add(assistant(block("- one insight.\n")))
        other = self.tmp / "other.jsonl"
        other.write_text(json.dumps(assistant(block("-   One insight."))) + "\n")
        self.hook(stdin=json.dumps({"session_id": "s2", "transcript_path": str(other), "cwd": str(self.repo)}))
        self.hook()
        self.assertEqual(len(self.spooled()), 1)

    def test_later_lines_are_read_from_the_kept_position_and_a_half_written_line_waits(self):
        self.add(assistant(block("- A.")))
        self.hook()
        line = json.dumps(assistant(block("- B.")))
        with self.transcript.open("a") as f:
            f.write(line[:30])  # the transcript lags: the line is not complete yet
        self.hook()
        self.assertEqual(len(self.spooled()), 1)
        with self.transcript.open("a") as f:
            f.write(line[30:] + "\n")
        self.hook("SessionEnd")  # the final sweep picks it up
        self.assertEqual([e["text"] for e in self.spooled()], ["- A.", "- B."])

    def test_a_cut_off_block_or_no_block_adds_nothing_and_does_not_fail(self):  # AC-2
        self.add(assistant("No insight here."), assistant(block("- cut off mid", closed=False)),
                 {"type": "assistant", "message": {"content": "a plain string"}},
                 {"type": "summary"}, assistant(block("- also cut off", closed=False) + "\n\n" + block("- whole.")))
        with self.transcript.open("a") as f:
            f.write("not json\n")
        self.hook()
        self.assertEqual([e["text"] for e in self.spooled()], ["- whole."])

    def test_an_insight_in_a_tool_input_or_a_user_message_is_not_spooled(self):
        self.add({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": block("- user")}]}},
                 {"type": "assistant", "message": {"content": [{"type": "tool_use", "input": {"x": block("- tool")}}]}})
        self.hook()
        self.assertEqual(self.spooled(), [])

    def test_the_spool_sits_in_the_common_git_folder_so_a_removed_worktree_keeps_it(self):
        git(self.repo, "commit", "-q", "--allow-empty", "-m", "b")
        wt = self.tmp / "wt"
        git(self.repo, "worktree", "add", "-q", "-b", "lane", str(wt))
        self.add(assistant(block("- From a worktree.")))
        self.hook(cwd=wt)
        git(self.repo, "worktree", "remove", str(wt))
        self.assertEqual([e["text"] for e in self.spooled()], ["- From a worktree."])

    def test_bad_input_and_errors_never_fail_the_session_and_errors_are_logged(self):
        self.hook(stdin="not json")
        self.hook(stdin="[]")
        self.hook(stdin=json.dumps({"session_id": "s1", "cwd": str(self.repo)}))  # no transcript_path
        self.hook(stdin=json.dumps({"session_id": "s1", "transcript_path": str(self.tmp / "gone.jsonl"),
                                    "cwd": str(self.repo)}))
        self.assertIn("gone.jsonl", (self.spool_dir() / "log").read_text())
        self.hook(cwd=self.tmp)  # not a git repo: nowhere to spool, nothing to do
        self.assertEqual(self.spooled(), [])

    def test_reviewers_workers_and_the_judging_run_are_not_read(self):
        self.add(assistant(block("- From a reviewer.")))
        for var in ("ADVERSARIAL_REVIEWER", "FACTORY_TASK_DIR", "INSIGHTS_JUDGE"):
            self.hook(**{var: "1"})
        self.assertEqual(self.spooled(), [])

    def run_cli(self, *args, check=True):
        return subprocess.run(["python3", "-I", str(HOOK), *args], capture_output=True, text=True, check=check,
                              env=CLEAN_ENV)

    def judge_out(self, verdicts, text=None, **extra):
        f = self.tmp / "judge.json"
        f.write_text(json.dumps({"type": "result", "session_id": "judge-1", "is_error": False,
                                 "result": text if text is not None else "```json\n" + json.dumps(verdicts) + "\n```",
                                 **extra}))
        return f

    def test_a_second_verdict_with_the_same_slug_is_refused_not_lost(self):
        """Two kept verdicts name one file. The first is written and goes out; the second must go back to the spool with
        its reason, not be settled because the first file went out (sixteenth review)."""
        self.add(assistant(block("- first same-slug insight"), block("- second same-slug insight")))
        self.hook()
        h = {e["text"]: e["hash"] for e in self.spooled()}
        copy = self.tmp / "copy.jsonl"
        self.run_cli("take", str(self.repo), str(copy))
        judge = self.judge_out([
            {"hash": h["- first same-slug insight"], "keep": True, "slug": "same", "body": "First.", "evidence": ["PR #1"]},
            {"hash": h["- second same-slug insight"], "keep": True, "slug": "same", "body": "Second.", "evidence": ["PR #2"]}])
        out = self.run_cli("write", str(self.repo), str(judge), "2026-12-24").stdout.split()
        self.assertEqual(out, ["docs/insights/2026-12-24-same.md"])
        outcome = self.tmp / "outcome.tsv"
        outcome.write_text("docs/insights/2026-12-24-same.md\tok\n")
        self.run_cli("back", str(self.repo), str(outcome))
        back = {e["text"]: e.get("refused") for e in self.spooled()}
        self.assertIn("- second same-slug insight", back)
        self.assertIsNone(back.get("- first same-slug insight"))

    def test_a_whole_entry_appended_after_a_torn_line_is_not_lost(self):
        """A hook killed mid-append leaves a line with no newline; the next append must start on a fresh line, or the
        whole entry after it is glued onto the torn line and skipped with it (fifteenth review)."""
        self.add(assistant(block("- kept before the crash")))
        self.hook()
        spool = self.spool_dir() / "spool.jsonl"
        spool.write_text(spool.read_text() + '{"hash": "h-torn", "text": "- half a')  # torn, no newline
        self.add(assistant(block("- written after the crash")))
        self.hook()
        entries = []
        for line in spool.read_text().splitlines():
            try:
                entries.append(json.loads(line))
            except ValueError:  # the torn line, which a reader skips
                continue
        self.assertIn("- written after the crash", [e["text"] for e in entries])

    def test_a_torn_spool_line_does_not_stop_the_next_run(self):
        """A hook killed mid-append leaves a truncated line; the batch then holds one unreadable line. The run must still
        read the whole entries and settle them, not fail every day after (fourteenth review)."""
        self.add(assistant(block("- kept")))
        self.hook()
        spool = self.spool_dir() / "spool.jsonl"
        spool.write_text(spool.read_text() + '{"hash": "h-torn", "text": "- half a')  # torn, no newline
        self.run_cli("take", str(self.repo), str(self.tmp / "copy.jsonl"))
        r = self.run_cli("back", str(self.repo), check=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(all("h-torn" not in l for l in (self.spool_dir() / "spool.jsonl").read_text().splitlines()))

    def test_take_write_and_back_keep_what_the_run_did_not_settle(self):
        self.add(assistant(block("- kept"), block("- refused"), block("- dropped"), block("- unjudged"),
                           block("- bad slug")))
        self.hook()
        h = {e["text"]: e["hash"] for e in self.spooled()}
        copy = self.tmp / "copy.jsonl"
        self.assertEqual(self.run_cli("take", str(self.repo), str(copy)).stdout.strip(), "5")
        self.assertEqual(self.spooled(), [])
        self.assertEqual(len(copy.read_text().splitlines()), 5)
        self.add(assistant(block("- spooled while the run works")))
        self.hook()  # the hook keeps spooling while the batch is out
        judge = self.judge_out([
            {"hash": h["- kept"], "keep": True, "slug": "kept", "body": "Kept  one.\nTwo lines.", "evidence": ["PR #1"],
             "status": "encoded", "encoded_in": "scripts/x.py::test_y", "candidate_rule": "Do the thing."},
            {"hash": h["- refused"], "keep": True, "slug": "bad", "body": "Refused one.", "evidence": ["PR #2"]},
            {"hash": h["- dropped"], "keep": False, "reason": "not specific to this repo"},
            {"hash": h["- bad slug"], "keep": True, "slug": "Not Kebab", "body": "x", "evidence": ["PR #3"]},
            {"hash": "not-in-the-batch", "keep": True, "slug": "stray", "body": "x", "evidence": ["PR #4"]}])
        out = self.run_cli("write", str(self.repo), str(judge), "2026-12-24").stdout.split()
        self.assertEqual(out, ["docs/insights/2026-12-24-kept.md", "docs/insights/2026-12-24-bad.md"])
        self.assertEqual((self.repo / out[0]).read_text(), (
            "---\ndate: 2026-12-24\nagent_run: judge-1\nevidence: [PR #1]\nstatus: encoded\n"
            "encoded_in: scripts/x.py::test_y\n---\nKept one. Two lines.\nCandidate rule: Do the thing.\n"))
        self.assertIn("status: observed\n---\nRefused one.\n", (self.repo / out[1]).read_text())
        self.assertFalse((self.repo / "docs/insights/2026-12-24-stray.md").exists())
        outcome = self.tmp / "outcome.tsv"
        outcome.write_text("docs/insights/2026-12-24-kept.md\tok\n"
                           "docs/insights/2026-12-24-bad.md\tholds a machine path\n")
        self.run_cli("back", str(self.repo), "--finished", str(outcome))
        back = {e["text"]: e.get("refused") for e in self.spooled()}
        self.assertEqual(back, {"- spooled while the run works": None,
                                "- refused": "2026-12-24-bad.md: holds a machine path",
                                "- unjudged": None,
                                "- bad slug": "2026-12-24-Not Kebab.md: the slug is not kebab-case or the file exists"})
        self.assertFalse((self.spool_dir() / "batch.jsonl").exists())
        # A failed run (no write, no outcome) hands the whole batch back.
        self.run_cli("take", str(self.repo), str(copy))
        self.run_cli("back", str(self.repo))
        self.assertEqual(len(self.spooled()), 4)

    def _judged_batch(self):
        """A batch of one kept and one dropped entry, judged and written; returns the outcome file of a pushed run."""
        self.add(assistant(block("- kept one"), block("- dropped one")))
        self.hook()
        h = {e["text"]: e["hash"] for e in self.spooled()}
        self.run_cli("take", str(self.repo), str(self.tmp / "copy.jsonl"))
        judge = self.judge_out([
            {"hash": h["- kept one"], "keep": True, "slug": "kept", "body": "Kept.", "evidence": ["PR #1"]},
            {"hash": h["- dropped one"], "keep": False, "reason": "not specific"}])
        self.run_cli("write", str(self.repo), str(judge), "2026-12-24")
        outcome = self.tmp / "outcome.tsv"
        outcome.write_text("docs/insights/2026-12-24-kept.md\tok\n")
        return outcome

    def test_a_run_that_did_not_finish_hands_the_drops_back_with_the_rest(self):  # #522
        outcome = self._judged_batch()
        self.run_cli("back", str(self.repo), str(outcome))  # e.g. the push failed: no --finished
        self.assertEqual(sorted(e["text"] for e in self.spooled()), ["- dropped one"])

    def test_a_finished_run_with_nothing_to_push_settles_its_drops(self):  # #522
        self._judged_batch()
        empty = self.tmp / "empty.tsv"
        empty.write_text("")
        self.run_cli("back", str(self.repo), "--finished", str(empty))
        self.assertEqual([e["text"] for e in self.spooled()], ["- kept one"])  # its file did not go out

    def test_a_finished_run_that_pushed_settles_the_drops_and_the_files_that_went_out(self):  # #522
        outcome = self._judged_batch()
        self.run_cli("back", str(self.repo), "--finished", str(outcome))
        self.assertEqual(self.spooled(), [])

    def test_a_failed_or_prose_judging_run_writes_nothing(self):
        self.add(assistant(block("- one")))
        self.hook()
        self.run_cli("take", str(self.repo), str(self.tmp / "copy.jsonl"))
        for judge in (self.judge_out([], text="I could not decide [sorry]."),
                      self.judge_out([{"hash": "x"}], is_error=True)):
            r = self.run_cli("write", str(self.repo), str(judge), "2026-12-24", check=False)
            self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertFalse((self.repo / "docs/insights").exists())
        # Prose around the list, and a bracket before it, still parse.
        h = json.loads((self.tmp / "copy.jsonl").read_text())["hash"]
        judge = self.judge_out([], text='Here [as asked]:\n[{"hash": "%s", "keep": false, "reason": "r"}]\nDone.' % h)
        self.assertEqual(self.run_cli("write", str(self.repo), str(judge), "2026-12-24").stdout, "")
        self.run_cli("back", str(self.repo), "--finished")
        self.assertEqual(self.spooled(), [])

    def test_settings_run_the_hook_async_on_stop_and_session_end_beside_the_gates(self):
        settings = json.loads((REPO / ".claude/settings.json").read_text())
        stop = [h for group in settings["hooks"]["Stop"] for h in group["hooks"]]
        end = [h for group in settings["hooks"]["SessionEnd"] for h in group["hooks"]]
        mine = [h for h in stop + end if h["command"].endswith("insights.py\"")]
        self.assertEqual(len(mine), 2)
        self.assertTrue(all(h.get("async") is True for h in mine))
        self.assertTrue(any(h["command"].endswith("review.py\" gate") and not h.get("async") for h in stop))
        self.assertTrue(any(h["command"].endswith("stop_waiting.py\"") and not h.get("async") for h in stop))


STUB_CLAUDE = r'''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
import re
seen = {}
m = re.search(r"(\S+/open-insights)", sys.argv[-1])
if m:
    for f in sorted(Path(m.group(1)).rglob("*.md")):
        seen[str(f.relative_to(m.group(1)))] = f.read_text()
Path(os.environ["STUB_LOG"]).open("a").write(json.dumps({"argv": sys.argv[1:], "cwd": os.getcwd(),
                                                        "judge": os.environ.get("INSIGHTS_JUDGE"),
                                                        "open_folder": m.group(1) if m else None, "open_files": seen}) + "\n")
mode = os.environ.get("STUB_MODE", "ok")
if mode == "fail":
    sys.exit(3)
verdicts = []
for line in (Path.cwd() / ".scratch" / "insights-batch.jsonl").read_text().splitlines():  # the path the prompt names
    e = json.loads(line)
    text = e["text"].lstrip("- ")
    if "drop" in text:
        verdicts.append({"hash": e["hash"], "keep": False, "reason": "not specific to this repo"})
        continue
    v = {"hash": e["hash"], "keep": True, "slug": text.split()[0].lower(), "body": text,
         "evidence": ["scripts/docs-check/records.py", "PR #453"], "status": "observed"}
    if "encoded" in text:
        v.update(status="encoded", encoded_in="scripts/docs-check/records.py")
    verdicts.append(v)
if mode == "stray":
    Path("AGENTS.md").write_text("changed\n")
print(json.dumps({"type": "result", "session_id": "judge-1", "is_error": False,
                  "result": "```json\n" + json.dumps(verdicts) + "\n```"}))
'''

STUB_CODEX = r'''#!/usr/bin/env python3
import os, sys
from pathlib import Path
Path(os.environ["STUB_CODEX_LOG"]).open("a").write(" ".join(sys.argv[1:3]) + "\n")
Path(sys.argv[sys.argv.index("-o") + 1]).write_text(os.environ.get("STUB_REVIEW", "No findings.\n"))
'''

STUB_GH = r'''#!/bin/sh
printf '%s\n' "$*" >>"$STUB_GH_LOG"
[ "$1 $2" = "pr create" ] && echo "https://github.com/o/r/pull/77"
[ "$1 $2" = "pr list" ] && { [ -n "${STUB_GH_FAIL:-}" ] && exit 1; printf '%s\n' "$*" >"$STUB_GH_LOG.prlist"; printf '%s' "${STUB_OPEN_PRS:-}" | grep -v '^fork:'; }
exit 0
'''

SEED = (".claude/hooks/insights.py", ".claude/skills/adversarial-review/review.py",
        ".claude/skills/adversarial-review/lenses/skeptic.md", ".claude/skills/adversarial-review/lenses/architect.md",
        ".claude/skills/adversarial-review/lenses/minimalist.md", "scripts/docs-check/records.py",
        "scripts/docs-check/owner_merge.py", "scripts/docs-check/issue_close.py", "scripts/docs-check/decision_rows.py",
        "scripts/docs-check/plan_files.py", "scripts/task-record.py", "scripts/test-guard.py", "scripts/insights-daily.sh")


class DailyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.home = self.tmp / "home"
        (self.home / ".claude/channels/telegram").mkdir(parents=True)
        self.sent = self.tmp / "sent.txt"
        notify = self.home / ".claude/channels/telegram/notify.sh"
        notify.write_text(f'#!/bin/sh\nprintf "%s\\n" "$1" >>"{self.sent}"\n')
        notify.chmod(0o755)
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        for name, body in (("claude", STUB_CLAUDE), ("codex", STUB_CODEX), ("gh", STUB_GH)):
            (self.bin / name).write_text(body)
            (self.bin / name).chmod(0o755)
        self.remote = self.tmp / "remote.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.remote)], check=True)
        seed = self.tmp / "seed"
        seed.mkdir()
        git(seed, "init", "-q", "-b", "main")
        for rel in SEED:
            (seed / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / rel, seed / rel)
        (seed / ".gitignore").write_text(".scratch\n")
        (seed / "AGENTS.md").write_text("rules\n")
        (seed / "docs/insights").mkdir(parents=True)
        (seed / "docs/insights/README.md").write_text("# Insights\n")
        git(seed, "add", ".")
        git(seed, "commit", "-q", "-m", "base")
        git(seed, "remote", "add", "origin", str(self.remote))
        git(seed, "push", "-q", "origin", "main")
        self.repo = self.tmp / "repo"
        subprocess.run(["git", "clone", "-q", str(self.remote), str(self.repo)], check=True)
        self.out = self.tmp / "out"

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def spool(self, *texts):
        spool = Path(git(self.repo, "rev-parse", "--path-format=absolute", "--git-common-dir").strip(), "factory-insights")
        spool.mkdir(exist_ok=True)
        with (spool / "spool.jsonl").open("a") as f:
            for t in texts:
                f.write(json.dumps({"hash": f"h{abs(hash(t))}", "session_id": "s1", "branch": "main", "text": t}) + "\n")
        return spool / "spool.jsonl"

    open_prs = ()

    def daily(self, mode="ok", *args, **extra):
        env = {**extra, **CLEAN_ENV, "HOME": str(self.home), "PATH": f"{self.bin}:{os.environ['PATH']}",
               "INSIGHTS_REPO": str(self.repo), "INSIGHTS_OUT": str(self.out), "INSIGHTS_DATE": "2026-12-24",
               "STUB_MODE": mode, "STUB_LOG": str(self.tmp / "claude.log"), "STUB_GH_LOG": str(self.tmp / "gh.log"),
               "STUB_CODEX_LOG": str(self.tmp / "codex.log"),
               "STUB_OPEN_PRS": "\n".join(self.open_prs),
               "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        return subprocess.run(["bash", str(DAILY), *(args or ("run",))], capture_output=True, text=True, env=env)

    def remote_files(self, branch="insights/2026-12-24"):
        p = subprocess.run(["git", "-C", str(self.remote), "ls-tree", "-r", "--name-only", branch],
                           capture_output=True, text=True)
        return p.stdout.split() if p.returncode == 0 else None

    def gh(self):
        f = self.tmp / "gh.log"
        return f.read_text() if f.exists() else ""

    def messages(self):
        return self.sent.read_text().splitlines() if self.sent.exists() else []

    def open_branch(self, date="2026-12-23", name="2026-12-23-earlier.md", body="An earlier lesson.\n", pr=True):
        """An `insights/<date>` branch on the remote with one file under docs/insights/. With `pr`, it is the head of an
        open pull request (the gh stub lists it); without, it is a branch a merged or closed pull request left."""
        work = self.tmp / f"open-{date}"
        subprocess.run(["git", "clone", "-q", str(self.remote), str(work)], check=True)
        git(work, "switch", "-q", "-c", f"insights/{date}")
        (work / "docs/insights" / name).write_text(body)
        git(work, "add", "-A")
        git(work, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "an insights pull request")
        git(work, "push", "-q", "origin", f"insights/{date}")
        if pr:
            self.open_prs = (*self.open_prs, f"insights/{date}")

    def judge_call(self):
        return json.loads((self.tmp / "claude.log").read_text().splitlines()[0])

    def open_refs(self):
        return git(self.repo, "for-each-ref", "--format=%(refname)", "refs/insights-open/").split()

    def test_the_judge_reads_the_exact_insights_of_an_open_pull_request_from_outside_the_worktree(self):  # #519
        self.open_branch(body="An earlier lesson.\n")
        self.spool("- first insight")
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        call = self.judge_call()
        self.assertEqual(call["open_files"], {"insights/2026-12-23/2026-12-23-earlier.md": "An earlier lesson.\n"})
        self.assertFalse(Path(call["open_folder"]).is_relative_to(call["cwd"]))  # outside the judge's worktree
        self.assertIn("already on open pull requests", call["argv"][-1])
        self.assertFalse(Path(call["open_folder"]).exists())  # gone with the run
        files = self.remote_files()
        self.assertIn("docs/insights/2026-12-24-first.md", files)
        self.assertNotIn("docs/insights/2026-12-23-earlier.md", files)  # not pushed again with today's
        self.assertEqual(self.open_refs(), [])

    def test_with_no_open_insights_pull_request_the_judge_prompt_is_unchanged(self):  # #519
        self.spool("- first insight")
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        call = self.judge_call()
        self.assertIsNone(call["open_folder"])
        self.assertNotIn("open-insights", call["argv"][-1])

    def test_a_branch_left_by_a_merged_or_closed_pull_request_is_not_shown_to_the_judge(self):  # #519, review
        self.open_branch(pr=False)  # the branch is on the remote, but no open pull request has it as its head
        self.spool("- first insight")
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIsNone(self.judge_call()["open_folder"])

    def test_a_file_name_with_spaces_reaches_the_judge_whole(self):  # #519, review
        self.open_branch(name="2026-12-23-a lesson with spaces.md", body="Spaces in a name.\n")
        self.spool("- first insight")
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertEqual(self.judge_call()["open_files"],
                         {"insights/2026-12-23/2026-12-23-a lesson with spaces.md": "Spaces in a name.\n"})

    def test_a_pull_request_from_a_fork_is_left_out_by_the_query_itself(self):  # #519, review
        # The gh stub runs no jq, so the test reads what the script asked for: the head repository's kind, and a filter on it.
        self.open_branch()
        self.spool("- first insight")
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        asked = (self.tmp / "gh.log.prlist").read_text()
        self.assertIn("isCrossRepository", asked)
        self.assertIn("select(.isCrossRepository | not)", asked)

    def test_the_listing_of_open_pull_requests_is_not_cut_at_gh_default_of_thirty(self):  # #519, review
        self.open_branch()
        self.spool("- first insight")
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertRegex((self.tmp / "gh.log.prlist").read_text(), r"--limit \d{3,}")

    def test_a_file_name_with_a_newline_and_one_with_readme_inside_it_reach_the_judge_whole(self):  # #519, review
        self.open_branch(name="2026-12-23-a\nb.md", body="Newline in a name.\n")
        self.open_branch(date="2026-12-22", name="2026-12-22-README-notes.md", body="README inside the name.\n")
        self.spool("- first insight")
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        files = self.judge_call()["open_files"]
        self.assertEqual(files.get("insights/2026-12-23/2026-12-23-a\nb.md"), "Newline in a name.\n")
        self.assertEqual(files.get("insights/2026-12-22/2026-12-22-README-notes.md"), "README inside the name.\n")

    def test_an_open_branch_that_cannot_be_fetched_is_skipped_and_named(self):  # #519
        self.open_branch()
        self.spool("- first insight")
        # A git on PATH that fails only the fetch of that branch, as a branch deleted between the listing and the fetch.
        real = shutil.which("git")
        wrapper = self.bin / "git"
        wrapper.write_text(f'#!/bin/sh\ncase "$*" in *"fetch"*"insights/2026-12-23"*) exit 1;; esac\nexec {real} "$@"\n')
        wrapper.chmod(0o755)
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn("could not fetch insights/2026-12-23", r.stderr)
        self.assertIsNone(self.judge_call()["open_folder"])
        self.assertIn("docs/insights/2026-12-24-first.md", self.remote_files())

    def test_when_gh_cannot_list_the_pull_requests_nothing_is_shown_and_no_lesson_is_dropped(self):  # #519
        self.open_branch()
        self.spool("- first insight")
        r = self.daily(STUB_GH_FAIL="1")
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn("could not ask GitHub for the open pull requests", r.stderr)
        self.assertIsNone(self.judge_call()["open_folder"])
        self.assertIn("docs/insights/2026-12-24-first.md", self.remote_files())

    def test_kept_insights_go_out_as_one_file_each_on_a_reviewed_pr_with_auto_merge_off(self):  # AC-3, AC-5, AC-7
        spool = self.spool("- first insight", "- second insight, encoded", "- drop this one")
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        files = self.remote_files()
        self.assertIn("docs/insights/2026-12-24-first.md", files)
        self.assertIn("docs/insights/2026-12-24-second.md", files)
        self.assertIn("docs/retro/insights-2026-12-24.json", files)
        self.assertNotIn("docs/insights/2026-12-24-drop.md", files)
        self.assertFalse(any(f.startswith(".scratch") for f in files))
        encoded = git(self.remote, "show", "insights/2026-12-24:docs/insights/2026-12-24-second.md")
        self.assertIn("status: encoded\nencoded_in: scripts/docs-check/records.py\n", encoded)
        self.assertIn("agent_run: judge-1\n", encoded)
        log = git(self.remote, "log", "--format=%B", "main..insights/2026-12-24")
        self.assertEqual(log.count("Agent-Run: judge-1"), 2)
        # main's merge gate on the pushed branch: exit 0, nothing owner-only.
        check = self.tmp / "check"
        subprocess.run(["git", "clone", "-q", "-b", "insights/2026-12-24", str(self.remote), str(check)], check=True)
        gate = subprocess.run(["python3", "-I", "-c", git(check, "show", "origin/main:scripts/docs-check/owner_merge.py"),
                               "--base", "origin/main"], cwd=check, capture_output=True, text=True)
        self.assertEqual(gate.returncode, 0, gate.stdout)
        self.assertIn("owner-merge: 0 paths need the owner", gate.stdout)
        # Reviewed as any branch is, and its pull request waits for the owner: auto-merge is never turned on.
        self.assertTrue((self.tmp / "codex.log").read_text())
        gh = self.gh()
        self.assertIn("pr create --base main --head insights/2026-12-24", gh)
        self.assertIn("## Adversarial review", gh)
        self.assertIn("No findings.", gh)
        self.assertFalse([line for line in gh.splitlines() if line.startswith("pr merge")])
        self.assertNotIn("--auto", gh)
        self.assertEqual(spool.read_text(), "")  # every entry was settled
        calls = [json.loads(l) for l in (self.tmp / "claude.log").read_text().splitlines()]
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["judge"], "1")
        self.assertIn("-p", calls[0]["argv"])
        self.assertIn("Read,Grep,Glob", calls[0]["argv"])
        # The judge reads text copied from sessions, so it gets no user settings, plugins or MCP servers (fourteenth
        # review): the same isolation the worker adapter uses, with no MCP config.
        argv = calls[0]["argv"]
        self.assertEqual(argv[argv.index("--setting-sources") + 1], "project")
        self.assertIn("--strict-mcp-config", argv)
        self.assertEqual(len(self.messages()), 1)
        self.assertIn("pull/77", self.messages()[0])
        self.assertIn("waits for your merge", self.messages()[0])
        self.assertEqual(git(self.repo, "branch", "--list", "insights/*"), "")  # the local branch is cleaned up
        # One pull request a day: a second run the same day does nothing.
        self.spool("- later insight")
        self.assertEqual(self.daily().returncode, 0)
        self.assertEqual(self.gh().count("pr create"), 1)
        self.assertEqual(len(spool.read_text().splitlines()), 1)

    def test_a_review_line_with_a_leak_stays_out_of_the_pr_body(self):
        """The body is public, so it is filtered by records.py's own leak patterns, the ones the insight files pass."""
        self.spool("- clean insight")
        review = "keep this line\nmail ops@mail.9x.com\nsee /Users/someone/x\ntoken ghp_" + "a" * 20 + "\n"
        self.assertEqual(self.daily(STUB_REVIEW=review).returncode, 0)
        gh = self.gh()
        self.assertIn("keep this line", gh)
        for leak in ("ops@mail.9x.com", "/Users/someone", "ghp_aaaa"):
            self.assertNotIn(leak, gh)

    def test_a_refused_file_stays_in_the_spool_and_the_others_still_go_out(self):  # AC-4
        spool = self.spool("- clean insight", "- leaky path /Users/someone/x")
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        files = self.remote_files()
        self.assertIn("docs/insights/2026-12-24-clean.md", files)
        self.assertNotIn("docs/insights/2026-12-24-leaky.md", files)
        self.assertNotIn("/Users/someone", git(self.remote, "log", "-p", "insights/2026-12-24"))
        left = [json.loads(l) for l in spool.read_text().splitlines()]
        self.assertEqual(len(left), 1)
        self.assertIn("machine path", left[0]["refused"])
        self.assertIn("2026-12-24-leaky.md", left[0]["refused"])
        self.assertEqual(len(self.messages()), 1)
        self.assertIn("refused 2026-12-24-leaky.md", self.messages()[0])
        self.assertNotIn("/Users/someone", self.messages()[0] + self.gh())

    def test_only_refused_files_push_nothing(self):  # AC-4
        spool = self.spool("- leaky someone@example.com")
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIsNone(self.remote_files())
        self.assertNotIn("pr create", self.gh())  # the run opened no pull request (it may read the open ones)
        self.assertFalse((self.tmp / "codex.log").exists())
        self.assertIn("e-mail address", spool.read_text())
        self.assertIn("refused 2026-12-24-leaky.md", self.messages()[0])

    def test_a_change_outside_docs_insights_pushes_nothing_and_keeps_the_spool(self):
        spool = self.spool("- first insight")
        r = self.daily("stray")
        self.assertNotEqual(r.returncode, 0)
        self.assertIsNone(self.remote_files())
        self.assertNotIn("pr create", self.gh())  # the run opened no pull request (it may read the open ones)
        self.assertEqual(len(spool.read_text().splitlines()), 1)
        self.assertIn("AGENTS.md", self.messages()[0])

    def test_a_failed_judging_run_pushes_nothing_and_keeps_the_spool(self):
        spool = self.spool("- first insight")
        r = self.daily("fail")
        self.assertNotEqual(r.returncode, 0)
        self.assertIsNone(self.remote_files())
        self.assertEqual(len(spool.read_text().splitlines()), 1)
        self.assertEqual(len(self.messages()), 1)
        self.assertIn("exit 3", self.messages()[0])  # the judge's status, not handback's (fifteenth review)

    def test_drops_go_back_when_the_run_fails_after_judging_and_stay_out_when_it_finishes(self):  # #522
        spool = self.spool("- drop this one", "- first insight")
        r = self.daily("stray")  # judged, then a file outside docs/insights changed: the whole batch goes back
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(len(spool.read_text().splitlines()), 2)
        git(self.repo, "checkout", "-q", "--", ".")
        spool.write_text("")
        self.spool("- drop this one", "- leaky someone@example.com")
        r = self.daily()  # finished, nothing to push (one dropped, one refused): the drop is settled
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIsNone(self.remote_files())
        left = [json.loads(l) for l in spool.read_text().splitlines()]
        self.assertEqual([e["text"] for e in left], ["- leaky someone@example.com"])

    def test_a_finished_run_that_pushed_settles_its_drop(self):  # #522
        spool = self.spool("- drop this one", "- clean insight")
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn("docs/insights/2026-12-24-clean.md", self.remote_files())
        self.assertEqual(spool.read_text(), "")

    def test_a_lock_held_by_a_live_run_for_over_a_day_sends_one_stalled_notice(self):
        """A judging run that stalls holds the lock with a live pid; each later day must say the job is stalled, not
        exit quietly (sixteenth review). A lock from a run that just started is not reported."""
        import os, time
        lock = self.out / "lock"
        lock.mkdir(parents=True)
        (lock / "pid").write_text(str(os.getpid()))  # a live pid
        old = time.time() - 2 * 86400
        os.utime(lock / "pid", (old, old))
        r = self.daily()
        self.assertEqual(r.returncode, 0)
        self.assertEqual(len([m for m in self.messages() if "stalled" in m]), 1)

    def test_a_fresh_lock_with_a_live_run_is_not_reported_as_stalled(self):
        """A run that just started holds the lock, and no marker exists: nothing is sent. Without this, the age could
        be wrong (a constant, or milliseconds) and the once-only marker would hide it (nineteenth review)."""
        import os
        lock = self.out / "lock"
        lock.mkdir(parents=True)
        (lock / "pid").write_text(str(os.getpid()))  # a live pid, written just now
        self.daily()
        self.assertEqual([m for m in self.messages() if "stalled" in m], [])
        self.assertFalse((lock / "stalled-told").exists())

    def test_a_stalled_lock_is_reported_once_not_every_day(self):
        """A stall is one incident: the next day's run must not send the notice again (seventeenth review)."""
        import os, time
        lock = self.out / "lock"
        lock.mkdir(parents=True)
        (lock / "pid").write_text(str(os.getpid()))
        old = time.time() - 2 * 86400
        os.utime(lock / "pid", (old, old))
        self.daily()
        self.daily()
        self.daily()
        self.assertEqual(len([m for m in self.messages() if "stalled" in m]), 1)

    def test_an_empty_spool_calls_no_model_and_sends_nothing(self):
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse((self.tmp / "claude.log").exists())
        self.assertIsNone(self.remote_files())
        self.assertEqual(self.messages(), [])

    def test_two_daily_branches_with_different_files_merge_with_no_conflict(self):  # AC-6
        self.spool("- first insight")
        self.assertEqual(self.daily().returncode, 0)
        git(self.remote, "branch", "-m", "insights/2026-12-24", "insights/2026-12-23")
        self.spool("- other insight")
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        git(self.repo, "fetch", "-q", "origin")
        git(self.repo, "checkout", "-q", "-b", "a", "origin/insights/2026-12-23")
        git(self.repo, "merge", "-q", "--no-edit", "origin/insights/2026-12-24")
        self.assertTrue((self.repo / "docs/insights/2026-12-24-first.md").exists())
        self.assertTrue((self.repo / "docs/insights/2026-12-24-other.md").exists())

    def test_install_writes_the_job_and_loads_nothing(self):
        r = self.daily("ok", "install")
        self.assertEqual(r.returncode, 0, r.stderr)
        plist = (self.home / "Library/LaunchAgents/com.factory.insights-daily.plist").read_text()
        self.assertIn("origin/main:scripts/insights-daily.sh", plist)
        self.assertIn(".config/env.sh", plist)
        self.assertIn("launchctl bootstrap", r.stdout)


if __name__ == "__main__":
    unittest.main()
