"""Tests for run.sh. Run: python3 -I .claude/skills/daily-suite/test_run.py

Each test runs the script against a temporary git repo with stub suites and a recording notifier, with HOME in a
temporary folder, so no real suite runs, nothing is sent and nothing outside the temporary folder changes.
"""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

RUN_SH = Path(__file__).with_name("run.sh")
IDENT = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
# The stub stands in for a suite's virtual environment. It records where it runs and which code it can see.
STUB = """#!/bin/sh
{
  echo "pwd=$PWD"
  echo "pythonpath=$PYTHONPATH"
  echo "marker=$(cat "$PWD/tests/marker")"
} >> "$STUB_RECORD"
exit 0
"""


def git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, env={**os.environ, **IDENT})


class Box:
    """A repo with an origin, stub suites, a recording notifier and an output folder."""

    def __init__(self, tmp):
        self.tmp = Path(tmp)
        self.origin = self.tmp / "origin.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.origin)], check=True)
        self.repo = self.tmp / "repo"
        subprocess.run(["git", "clone", "-q", str(self.origin), str(self.repo)], check=True, capture_output=True)
        for part in ("engine", "launcher"):
            py = self.repo / "factory" / part / ".venv" / "bin" / "python"
            py.parent.mkdir(parents=True)
            py.write_text(STUB)
            py.chmod(0o755)
            (self.repo / "factory" / part / "tests").mkdir()
            (self.repo / "factory" / part / "tests" / "marker").write_text("committed")
        skill = self.repo / ".claude" / "skills" / "daily-suite"
        skill.mkdir(parents=True)
        (skill / "run.sh").write_text(RUN_SH.read_text())
        (self.repo / ".gitignore").write_text(".venv/\n")
        git(self.repo, "checkout", "-q", "-b", "main")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "seed")
        git(self.repo, "push", "-q", "origin", "main")
        self.home = self.tmp / "home"
        notify = self.home / ".claude" / "channels" / "telegram" / "notify.sh"
        notify.parent.mkdir(parents=True)
        self.sent = self.tmp / "sent.txt"
        notify.write_text(f'#!/bin/sh\necho "$1" >> "{self.sent}"\n')
        notify.chmod(0o755)
        self.out = self.tmp / "out"
        self.record = self.tmp / "record.txt"

    def run(self, **extra):
        env = {"PATH": os.environ["PATH"], "HOME": str(self.home), "SUITE_REPO": str(self.repo),
               "SUITE_OUT": str(self.out), "STUB_RECORD": str(self.record), **IDENT, **extra}
        return subprocess.run(["bash", str(self.repo / ".claude/skills/daily-suite/run.sh"), "run"],
                              env=env, capture_output=True, text=True)

    def messages(self):
        return self.sent.read_text().splitlines() if self.sent.exists() else []

    def recorded(self):
        return self.record.read_text().splitlines() if self.record.exists() else []


class RunTest(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.box = Box(self._dir.name)

    def test_a_ref_that_does_not_exist_exits_non_zero_and_says_it_could_not_make_a_worktree(self):
        r = self.box.run(SUITE_REF="nonexistent")
        self.assertNotEqual(r.returncode, 0, r.stderr)
        self.assertIn("daily-suite: could not make a worktree", r.stderr)
        self.assertEqual(self.box.messages(), ["daily-suite: could not make a worktree"])
        self.assertEqual(self.box.recorded(), [], "no suite should run on a bad ref")

    def test_a_bad_ref_leaves_no_worktree_behind(self):
        self.box.run(SUITE_REF="nonexistent")
        listing = subprocess.run(["git", "-C", str(self.box.repo), "worktree", "list"], capture_output=True,
                                 text=True, check=True).stdout
        self.assertEqual(len(listing.splitlines()), 1, listing)

    def test_the_suites_run_from_the_worktrees_code_not_an_edit_in_the_main_checkout(self):
        # An uncommitted edit in the main checkout. origin/main still holds "committed".
        (self.box.repo / "factory/engine/tests/marker").write_text("edited")
        (self.box.repo / "factory/launcher/tests/marker").write_text("edited")
        r = self.box.run()
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = self.box.recorded()
        self.assertTrue(lines, "the stub suites did not run, so the main checkout's venvs were not used")
        self.assertEqual(set(l for l in lines if l.startswith("marker=")), {"marker=committed"})
        repo = str(self.box.repo)
        for l in lines:
            if l.startswith("pwd="):
                self.assertRegex(l, r"/wt/factory/(engine|launcher)$")
                self.assertFalse(l[4:].startswith(repo), l)
            if l.startswith("pythonpath="):
                self.assertRegex(l, r"/wt/factory/engine(:.*/wt/factory/launcher)?$")
                self.assertNotIn(repo, l)
        log = next(self.box.out.glob("*.log")).read_text().splitlines()[0]
        self.assertRegex(log, r"^origin/main [0-9a-f]+, ")
        self.assertEqual(len(self.box.messages()), 1)
        self.assertRegex(self.box.messages()[0], r"^daily-suite: ok origin/main [0-9a-f]+ in \d+m$")

    def _flaky_git(self, failures):
        """A `git` ahead of the real one on PATH whose first `failures` fetches fail the way a wake-time DNS miss does."""
        shim = self.box.tmp / "shim"
        shim.mkdir()
        count = self.box.tmp / "fetches"
        real = subprocess.run(["which", "git"], capture_output=True, text=True, check=True).stdout.strip()
        (shim / "git").write_text(
            '#!/bin/sh\n'
            'case " $* " in *" fetch "*)\n'
            f'  n=$(($(cat "{count}" 2>/dev/null || echo 0) + 1)); echo $n > "{count}"\n'
            f'  [ $n -le {failures} ] && {{ echo "fatal: unable to access: Could not resolve host: github.com" >&2; exit 128; }};;\n'
            f'esac\nexec "{real}" "$@"\n')
        (shim / "git").chmod(0o755)
        # A recording `sleep`, so a test sees the spacing between tries without waiting for it.
        sleeps = self.box.tmp / "sleeps"
        (shim / "sleep").write_text(f'#!/bin/sh\necho "$1" >> "{sleeps}"\n')
        (shim / "sleep").chmod(0o755)
        return f"{shim}:{os.environ['PATH']}", count, sleeps

    def test_a_fetch_that_fails_once_is_tried_again_and_the_run_goes_on(self):
        """launchd runs a missed 07:30 job at wake, before the network is up (#511)."""
        path, count, sleeps = self._flaky_git(failures=1)
        r = self.box.run(PATH=path, FETCH_WAIT="7")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(count.read_text().strip(), "2")
        self.assertEqual(sleeps.read_text().split(), ["7"], "one wait, of FETCH_WAIT seconds, between the two tries")
        self.assertRegex(self.box.messages()[0], r"^daily-suite: ok origin/main ")
        self.assertEqual(len(self.box.messages()), 1)

    def test_a_fetch_that_fails_every_try_sends_one_message_after_the_last_try(self):
        path, count, sleeps = self._flaky_git(failures=99)
        r = self.box.run(PATH=path)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(count.read_text().strip(), "3")
        self.assertEqual(sleeps.read_text().split(), ["30", "30"], "30 s between tries by default, none after the last")
        self.assertEqual(len(self.box.messages()), 1, self.box.messages())
        self.assertIn("Could not resolve host", self.box.messages()[0])

    def test_a_fetch_that_fails_is_named_in_the_message_with_git_s_reason_and_in_the_log(self):
        git(self.box.repo, "remote", "set-url", "origin", str(self.box.tmp / "no-such-origin.git"))
        r = self.box.run(FETCH_WAIT="0")
        self.assertNotEqual(r.returncode, 0)
        msgs = self.box.messages()
        self.assertEqual(len(msgs), 1, msgs)
        self.assertTrue(msgs[0].startswith("daily-suite: fetch of origin/main failed: "), msgs[0])
        self.assertIn("no-such-origin", msgs[0])
        self.assertIn("fetch of origin/main failed", r.stderr)
        self.assertIn("fetch failed: ", next(self.box.out.glob("*.log")).read_text())
        self.assertEqual(self.box.recorded(), [], "no suite should run on a stale ref")

    def test_the_scheduled_job_still_sends_a_message_when_its_own_fetch_fails(self):
        env = {"PATH": os.environ["PATH"], "HOME": str(self.box.home), "SUITE_REPO": str(self.box.repo),
               "SUITE_OUT": str(self.box.out), "STUB_RECORD": str(self.box.record), "FETCH_WAIT": "0", **IDENT}
        subprocess.run(["bash", str(RUN_SH), "install"], env=env, check=True, capture_output=True)
        plist = (self.box.home / "Library/LaunchAgents/com.factory.daily-suite.plist").read_text()
        command = plist.split("<string>-c</string><string>", 1)[1].split("</string>", 1)[0].replace("&amp;", "&")
        git(self.box.repo, "fetch", "-q", "origin", "main")
        git(self.box.repo, "remote", "set-url", "origin", str(self.box.tmp / "no-such-origin.git"))
        subprocess.run(["/bin/bash", "-c", command], env=env, capture_output=True, text=True)
        msgs = self.box.messages()
        self.assertEqual(len(msgs), 1, msgs)
        self.assertTrue(msgs[0].startswith("daily-suite: fetch of origin/main failed: "), msgs[0])

    def test_the_scheduled_job_sends_a_message_when_no_origin_main_copy_of_the_script_exists(self):
        """A first install whose fetch fails has no local origin/main, so there is no script to run: the job itself
        says so, and does not fall back to the checkout's copy (D3)."""
        env = {"PATH": os.environ["PATH"], "HOME": str(self.box.home), "SUITE_REPO": str(self.box.repo),
               "SUITE_OUT": str(self.box.out), "STUB_RECORD": str(self.box.record), "FETCH_WAIT": "0", **IDENT}
        subprocess.run(["bash", str(RUN_SH), "install"], env=env, check=True, capture_output=True)
        plist = (self.box.home / "Library/LaunchAgents/com.factory.daily-suite.plist").read_text()
        command = plist.split("<string>-c</string><string>", 1)[1].split("</string>", 1)[0].replace("&amp;", "&")
        git(self.box.repo, "update-ref", "-d", "refs/remotes/origin/main")
        git(self.box.repo, "remote", "set-url", "origin", str(self.box.tmp / "no-such-origin.git"))
        r = subprocess.run(["/bin/bash", "-c", command], env=env, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        msgs = self.box.messages()
        self.assertEqual(len(msgs), 1, msgs)
        self.assertTrue(msgs[0].startswith("daily-suite: no origin/main copy of run.sh"), msgs[0])
        self.assertEqual(self.box.recorded(), [], "no suite runs from the checkout's copy")


if __name__ == "__main__":
    unittest.main()
