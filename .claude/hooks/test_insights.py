"""Tests for insights.py (the hook and its spool) and scripts/insights-daily.sh. Run: python3 -I .claude/hooks/test_insights.py

The hook runs on a fixture transcript in a temporary git repo. The daily script runs against a throwaway repo whose
origin is a local bare repo, with stub `claude` and `gh` on PATH and HOME in a temporary folder, so no model is
called, nothing leaves the machine and no message is sent.
"""
import json, os, shutil, subprocess, tempfile, unittest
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

    def test_take_and_back_keep_what_the_run_did_not_settle(self):
        self.add(assistant(block("- kept"), block("- refused"), block("- dropped"), block("- unjudged")))
        self.hook()
        hashes = {e["text"]: e["hash"] for e in self.spooled()}
        batch = self.tmp / "batch.jsonl"
        out = subprocess.run(["python3", "-I", str(HOOK), "take", str(self.repo), str(batch)],
                             capture_output=True, text=True, check=True).stdout
        self.assertEqual(out.strip(), "4")
        self.assertEqual(self.spooled(), [])
        verdicts = self.tmp / "verdicts.json"
        verdicts.write_text(json.dumps([
            {"hash": hashes["- kept"], "file": "docs/insights/2026-12-24-kept.md"},
            {"hash": hashes["- refused"], "file": "docs/insights/2026-12-24-bad.md"},
            {"hash": hashes["- dropped"], "file": None, "reason": "not specific to this repo"},
            {"hash": hashes["- unjudged"], "file": "docs/insights/2026-12-24-never-written.md"}]))
        outcome = self.tmp / "outcome.tsv"
        outcome.write_text("docs/insights/2026-12-24-kept.md\tok\n"
                           "docs/insights/2026-12-24-bad.md\tholds a machine path\n")
        subprocess.run(["python3", "-I", str(HOOK), "back", str(self.repo), str(batch), str(verdicts), str(outcome)],
                       check=True)
        back = {e["text"]: e.get("refused") for e in self.spooled()}
        self.assertEqual(back, {"- refused": "docs/insights/2026-12-24-bad.md: holds a machine path", "- unjudged": None})
        self.assertFalse(batch.exists())
        # A failed run hands the whole batch back.
        subprocess.run(["python3", "-I", str(HOOK), "take", str(self.repo), str(batch)], check=True, capture_output=True)
        subprocess.run(["python3", "-I", str(HOOK), "back", str(self.repo), str(batch)], check=True)
        self.assertEqual(len(self.spooled()), 2)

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
Path(os.environ["STUB_LOG"]).open("a").write(json.dumps({"argv": sys.argv[1:], "cwd": os.getcwd(),
                                                        "judge": os.environ.get("INSIGHTS_JUDGE")}) + "\n")
batch = [json.loads(l) for l in Path(os.environ["INSIGHTS_BATCH"]).read_text().splitlines()]
mode = os.environ.get("STUB_MODE", "ok")
if mode == "fail":
    sys.exit(3)
verdicts = []
for i, e in enumerate(batch):
    text = e["text"].lstrip("- ")
    if "drop" in text:
        verdicts.append({"hash": e["hash"], "file": None, "reason": "not specific to this repo"})
        continue
    name = "docs/insights/2026-12-24-%s.md" % text.split()[0].lower()
    status = "encoded\nencoded_in: scripts/docs-check/records.py" if "encoded" in text else "observed"
    Path(name).write_text("---\ndate: 2026-12-24\nagent_run: judge-1\nevidence: [scripts/docs-check/records.py]\n"
                          "status: %s\n---\n%s\n" % (status, text))
    verdicts.append({"hash": e["hash"], "file": name})
if mode == "stray":
    Path("AGENTS.md").write_text("changed\n")
Path(".scratch").mkdir(exist_ok=True)
Path(".scratch/insights-verdicts.json").write_text(json.dumps(verdicts))
print(json.dumps({"type": "result", "session_id": "judge-1", "is_error": False,
                  "result": "## Adversarial review: PASS\nNo findings."}))
'''

STUB_GH = r'''#!/bin/sh
printf '%s\n' "$*" >>"$STUB_GH_LOG"
[ "$1 $2" = "pr create" ] && echo "https://github.com/o/r/pull/77"
exit 0
'''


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
        for name, body in (("claude", STUB_CLAUDE), ("gh", STUB_GH)):
            (self.bin / name).write_text(body)
            (self.bin / name).chmod(0o755)
        self.remote = self.tmp / "remote.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.remote)], check=True)
        seed = self.tmp / "seed"
        seed.mkdir()
        git(seed, "init", "-q", "-b", "main")
        for rel in (".claude/hooks/insights.py", "scripts/docs-check/records.py", "scripts/docs-check/owner_merge.py",
                    "scripts/docs-check/issue_close.py", "scripts/docs-check/decision_rows.py",
                    "scripts/docs-check/plan_files.py", "scripts/task-record.py", "scripts/test-guard.py",
                    "scripts/insights-daily.sh"):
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
            for i, t in enumerate(texts):
                f.write(json.dumps({"hash": f"h{i}{len(t)}", "session_id": "s1", "branch": "main", "text": t}) + "\n")
        return spool / "spool.jsonl"

    def daily(self, mode="ok", *args):
        env = {**CLEAN_ENV, "HOME": str(self.home), "PATH": f"{self.bin}:{os.environ['PATH']}",
               "INSIGHTS_REPO": str(self.repo), "INSIGHTS_OUT": str(self.out), "INSIGHTS_DATE": "2026-12-24",
               "STUB_MODE": mode, "STUB_LOG": str(self.tmp / "claude.log"), "STUB_GH_LOG": str(self.tmp / "gh.log"),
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

    def test_kept_insights_go_out_as_one_file_each_on_a_pr_with_auto_merge_off(self):  # AC-3, AC-5, AC-7
        spool = self.spool("- first insight", "- second insight, encoded", "- drop this one")
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        files = self.remote_files()
        self.assertIn("docs/insights/2026-12-24-first.md", files)
        self.assertIn("docs/insights/2026-12-24-second.md", files)
        self.assertIn("docs/retro/insights-2026-12-24.json", files)
        self.assertNotIn("docs/insights/2026-12-24-drop.md", files)
        encoded = subprocess.run(["git", "-C", str(self.remote), "show",
                                  "insights/2026-12-24:docs/insights/2026-12-24-second.md"],
                                 capture_output=True, text=True).stdout
        self.assertIn("status: encoded\nencoded_in: scripts/docs-check/records.py", encoded)
        log = subprocess.run(["git", "-C", str(self.remote), "log", "-1", "--format=%B", "insights/2026-12-24"],
                             capture_output=True, text=True).stdout
        self.assertIn("Agent-Run: judge-1", log)
        gh = self.gh()
        self.assertIn("pr create --base main --head insights/2026-12-24", gh)
        self.assertNotIn("--auto", gh)
        self.assertNotIn("merge", gh.replace("owner-merge", ""))
        self.assertEqual(spool.read_text(), "")  # every entry was settled
        calls = [json.loads(l) for l in (self.tmp / "claude.log").read_text().splitlines()]
        self.assertEqual(calls[0]["judge"], "1")
        self.assertIn("-p", calls[0]["argv"])
        self.assertEqual(len(self.messages()), 1)
        self.assertIn("pull/77", self.messages()[0])
        self.assertIn("waits for your merge", self.messages()[0])

    def test_a_refused_file_stays_in_the_spool_and_the_others_still_go_out(self):  # AC-4
        spool = self.spool("- clean insight", "- leaky path /Users/someone/x")
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        files = self.remote_files()
        self.assertIn("docs/insights/2026-12-24-clean.md", files)
        self.assertNotIn("docs/insights/2026-12-24-leaky.md", files)
        left = [json.loads(l) for l in spool.read_text().splitlines()]
        self.assertEqual(len(left), 1)
        self.assertIn("machine path", left[0]["refused"])
        self.assertIn("2026-12-24-leaky.md", left[0]["refused"])
        self.assertEqual(len(self.messages()), 1)
        self.assertIn("refused 2026-12-24-leaky.md", self.messages()[0])
        self.assertNotIn("/Users/someone", self.messages()[0] + self.gh())

    def test_only_refused_files_push_nothing(self):
        spool = self.spool("- leaky someone@example.com")
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIsNone(self.remote_files())
        self.assertEqual(self.gh(), "")
        self.assertIn("e-mail address", spool.read_text())
        self.assertIn("refused 2026-12-24-leaky.md", self.messages()[0])

    def test_a_change_outside_docs_insights_pushes_nothing_and_keeps_the_spool(self):
        spool = self.spool("- first insight")
        r = self.daily("stray")
        self.assertNotEqual(r.returncode, 0)
        self.assertIsNone(self.remote_files())
        self.assertEqual(self.gh(), "")
        self.assertEqual(len(spool.read_text().splitlines()), 1)
        self.assertIn("AGENTS.md", self.messages()[0])

    def test_a_failed_judging_run_pushes_nothing_and_keeps_the_spool(self):
        spool = self.spool("- first insight")
        r = self.daily("fail")
        self.assertNotEqual(r.returncode, 0)
        self.assertIsNone(self.remote_files())
        self.assertEqual(len(spool.read_text().splitlines()), 1)
        self.assertEqual(len(self.messages()), 1)

    def test_an_empty_spool_calls_no_model_and_sends_nothing(self):
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse((self.tmp / "claude.log").exists())
        self.assertIsNone(self.remote_files())
        self.assertEqual(self.messages(), [])

    def test_two_daily_branches_with_different_files_merge_with_no_conflict(self):  # AC-6
        self.spool("- first insight")
        self.assertEqual(self.daily().returncode, 0)
        git(self.repo, "fetch", "-q", "origin")
        git(self.repo, "checkout", "-q", "-b", "a", "origin/insights/2026-12-24")
        a = git(self.repo, "rev-parse", "HEAD").strip()
        git(self.remote, "branch", "-m", "insights/2026-12-24", "insights/2026-12-23")
        self.spool("- other insight")
        r = self.daily()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        git(self.repo, "fetch", "-q", "origin")
        git(self.repo, "merge", "-q", "--no-edit", "origin/insights/2026-12-24")
        self.assertNotEqual(git(self.repo, "rev-parse", "HEAD").strip(), a)
        self.assertTrue((self.repo / "docs/insights/2026-12-24-other.md").exists())

    def test_install_writes_the_job_and_loads_nothing(self):
        r = self.daily("ok", "install")
        self.assertEqual(r.returncode, 0, r.stderr)
        plist = (self.home / "Library/LaunchAgents/com.factory.insights-daily.plist").read_text()
        self.assertIn("insights-daily.sh", plist)
        self.assertIn("launchctl bootstrap", r.stdout)


if __name__ == "__main__":
    unittest.main()
