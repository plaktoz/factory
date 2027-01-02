"""Tests for review.py. Run: python3 -I .claude/skills/adversarial-review/test_review.py"""
import json, os, subprocess, sys, tempfile, time, unittest
from pathlib import Path

REVIEW = Path(__file__).with_name("review.py")

# Fake CLIs. codex writes its -o file unless FAKE_CODEX_FAIL is set; claude prints stream-json events to stdout.
FAKE_CODEX = """#!/bin/sh
[ -n "$FAKE_CODEX_RECORD" ] && printf '%s\\n' "$@" > "$FAKE_CODEX_RECORD"
[ -n "$FAKE_CODEX_FAIL" ] && { echo "401 Unauthorized"; exit 1; }
while [ $# -gt 0 ]; do [ "$1" = "-o" ] && { shift; out="$1"; }; shift; done
echo "1. [low] codex finding" > "$out"
"""
CLAUDE_TEXT = '{"type":"assistant","message":{"content":[{"type":"text","text":"1. [low] claude finding"}]}}'
FAKE_CLAUDE = f"""#!/bin/sh
echo '{CLAUDE_TEXT}'
echo '{{"type":"result","subtype":"success","result":"1. [low] claude finding"}}'
"""


def sh(cwd, *argv):
    subprocess.run(argv, cwd=cwd, check=True, capture_output=True)


class ReviewTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.repo, self.bin = root / "repo", root / "bin"
        self.repo.mkdir(); self.bin.mkdir()
        for name, body in (("codex", FAKE_CODEX), ("claude", FAKE_CLAUDE)):
            (self.bin / name).write_text(body); (self.bin / name).chmod(0o755)
        sh(self.repo, "git", "init", "-q", "-b", "main")
        (self.repo / ".gitignore").write_text(".scratch/\n")
        sh(self.repo, "git", "add", ".gitignore")
        sh(self.repo, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "base")
        sh(self.repo, "git", "update-ref", "refs/remotes/origin/main", "HEAD")
        self.env = {**{k: v for k, v in os.environ.items() if k != "ADVERSARIAL_REVIEWER"},
                    "PATH": f"{self.bin}:{os.environ['PATH']}", "REVIEW_CODEX_ARGS": ""}

    def tearDown(self):
        self.tmp.cleanup()

    def review(self, *args, stdin="", **env):
        return subprocess.run(["python3", "-I", str(REVIEW), *args], cwd=self.repo, input=stdin,
                              capture_output=True, text=True, env={**self.env, **env})

    def gate(self, **event):
        p = self.review("gate", stdin=json.dumps({"cwd": str(self.repo), **event}))
        return json.loads(p.stdout) if p.stdout.strip() else None

    def test_the_gate_lets_a_turn_end_when_the_branch_has_no_change(self):
        self.assertIsNone(self.gate())

    def test_the_gate_blocks_a_turn_that_ends_on_an_unreviewed_untracked_file(self):
        (self.repo / "new.py").write_text("x = 1\n")
        self.assertEqual(self.gate()["decision"], "block")

    def test_a_review_lets_the_turn_end_until_the_diff_changes_again(self):
        (self.repo / "new.py").write_text("x = 1\n")
        self.assertEqual(self.review("run", "add x").returncode, 0)
        self.assertIsNone(self.gate())
        (self.repo / "new.py").write_text("x = 2\n")
        self.assertEqual(self.gate()["decision"], "block")

    def test_a_second_stop_in_the_same_turn_ends_with_a_warning_not_a_block(self):
        (self.repo / "new.py").write_text("x = 1\n")
        self.assertEqual(self.gate()["decision"], "block")
        out = self.gate(stop_hook_active=True)
        self.assertNotIn("decision", out)
        self.assertIn("no review", out["systemMessage"])

    def test_another_hooks_block_does_not_use_up_the_gates_block(self):
        # stop_hook_active is set by any Stop hook's block, so the gate counts only its own block in the chain.
        (self.repo / "new.py").write_text("x = 1\n")
        self.assertEqual(self.gate(stop_hook_active=True)["decision"], "block")
        self.assertNotIn("decision", self.gate(stop_hook_active=True))

    def test_a_changing_diff_is_blocked_once_per_chain_not_at_every_stop(self):
        (self.repo / "new.py").write_text("x = 1\n")
        self.assertEqual(self.gate()["decision"], "block")
        (self.repo / "new.py").write_text("x = 2\n")
        self.assertNotIn("decision", self.gate(stop_hook_active=True))
        self.assertNotIn("decision", self.gate(stop_hook_active=True))

    def test_a_new_turn_clears_the_last_turns_record(self):
        (self.repo / "new.py").write_text("x = 1\n")
        self.gate()
        self.gate(stop_hook_active=True)  # the turn ends with a warning
        self.assertEqual(self.gate()["decision"], "block")  # the next turn is gated again

    def test_a_reviewed_first_stop_still_clears_the_last_turns_record(self):
        # Turn A: blocked, reviewed, ended. Turn B: a reviewed first stop, another hook blocks, then new edits.
        (self.repo / "new.py").write_text("x = 1\n")
        self.gate()
        self.assertEqual(self.review("run", "add x").returncode, 0)
        self.assertIsNone(self.gate())
        (self.repo / "new.py").write_text("x = 2\n")
        self.assertEqual(self.gate(stop_hook_active=True)["decision"], "block")

    def test_an_unwritable_git_folder_blocks_only_the_chains_first_stop(self):
        (self.repo / "new.py").write_text("x = 1\n")
        git_dir = Path(subprocess.run(["git", "rev-parse", "--absolute-git-dir"], cwd=self.repo, capture_output=True,
                                      text=True).stdout.strip())
        git_dir.chmod(0o555)  # no record can be written, and none exists
        try:
            self.assertEqual(self.gate()["decision"], "block")
            out = self.gate(stop_hook_active=True)
            self.assertNotIn("decision", out)
            self.assertIn("could not write its record", out["systemMessage"])
        finally:
            git_dir.chmod(0o755)

    def test_each_session_in_a_worktree_has_its_own_chain(self):
        (self.repo / "new.py").write_text("x = 1\n")
        self.assertEqual(self.gate(session_id="a")["decision"], "block")
        self.assertEqual(self.gate(session_id="b", stop_hook_active=True)["decision"], "block")  # b's own chain
        self.gate(session_id="b")  # b starts a new chain; a's record stays
        self.assertNotIn("decision", self.gate(session_id="a", stop_hook_active=True))

    def test_a_reviewer_process_is_never_gated(self):
        (self.repo / "new.py").write_text("x = 1\n")
        p = self.review("gate", stdin="{}", ADVERSARIAL_REVIEWER="1")
        self.assertEqual(p.stdout, "")

    def test_a_small_change_gets_the_skeptic_on_codex(self):
        (self.repo / "new.py").write_text("x = 1\n")
        p = self.review("run", "add x")
        folder = Path(p.stdout.splitlines()[0])
        meta = json.loads((folder / "meta.json").read_text())
        self.assertEqual(meta["reviewers"], {"skeptic": {"cli": "codex", "ok": True, "timed_out": False}})
        self.assertIn("codex finding", (folder / "skeptic.md").read_text())
        self.assertIn("new.py", (folder / "diff.patch").read_text())

    def test_a_lens_falls_back_to_claude_when_codex_fails(self):
        (self.repo / "new.py").write_text("x = 1\n")
        p = self.review("run", "add x", FAKE_CODEX_FAIL="1")
        folder = Path(p.stdout.splitlines()[0])
        self.assertEqual(json.loads((folder / "meta.json").read_text())["reviewers"]["skeptic"]["cli"], "claude")
        self.assertIn("claude finding", (folder / "skeptic.md").read_text())
        self.assertIn("401", (folder / "skeptic.codex.log").read_text())

    def test_a_run_that_fell_back_to_claude_says_the_other_model_did_not_check_it(self):
        """#359: every lens ran on Claude for two weeks and nothing said so outside meta.json."""
        (self.repo / "new.py").write_text("x = 1\n")
        p = self.review("run", "add x", FAKE_CODEX_FAIL="1")
        self.assertIn("WARNING: skeptic ran on Claude", p.stdout)
        self.assertIn("not a different model", p.stdout)

    def test_a_reviewer_on_codex_is_started_with_approvals_set_to_never(self):
        """A review runs unattended; codex exec would otherwise reject its approval requests (see the Codex adapter)."""
        (self.repo / "new.py").write_text("x = 1\n")
        record = Path(self.tmp.name) / "codex-argv.txt"
        self.review("run", "add x", FAKE_CODEX_RECORD=str(record))
        argv = record.read_text().splitlines()
        self.assertEqual(argv[argv.index("-c") + 1], 'approval_policy="never"')
        self.assertEqual(argv[argv.index("-s") + 1], "read-only")

    def test_review_codex_args_cannot_turn_the_approval_policy_back_on(self):
        """codex takes the last -c, so the enforced policy must come after whatever the owner's env adds."""
        (self.repo / "new.py").write_text("x = 1\n")
        record = Path(self.tmp.name) / "codex-argv.txt"
        self.review("run", "add x", FAKE_CODEX_RECORD=str(record), REVIEW_CODEX_ARGS='-c approval_policy="on-request"')
        argv = record.read_text().splitlines()
        policies = [argv[i + 1] for i, a in enumerate(argv) if a == "-c" and argv[i + 1].startswith("approval_policy")]
        self.assertEqual(policies[-1], 'approval_policy="never"')
        self.assertEqual(len(policies), 2, "the owner's override is still passed; ours just comes last")

    def test_a_run_that_stayed_on_codex_prints_no_fallback_warning(self):
        (self.repo / "new.py").write_text("x = 1\n")
        p = self.review("run", "add x")
        self.assertNotIn("WARNING", p.stdout)

    def test_a_large_change_gets_all_three_lenses(self):
        for i in range(6):
            (self.repo / f"f{i}.py").write_text("x = 1\n" * 40)
        folder = Path(self.review("run", "big").stdout.splitlines()[0])
        self.assertEqual(sorted(json.loads((folder / "meta.json").read_text())["reviewers"]),
                         ["architect", "minimalist", "skeptic"])

    def test_a_lens_that_writes_nothing_on_either_model_fails_the_run(self):
        (self.bin / "claude").write_text("#!/bin/sh\nexit 0\n")
        (self.repo / "new.py").write_text("x = 1\n")
        p = self.review("run", "add x", FAKE_CODEX_FAIL="1")
        self.assertEqual(p.returncode, 1)
        self.assertIn("FAILED", p.stdout)
        self.assertEqual(self.gate()["decision"], "block")  # a failed review is not a review

    def test_a_missing_cli_is_a_failed_lens_and_the_other_model_runs(self):
        (self.bin / "codex").unlink()
        (self.repo / "new.py").write_text("x = 1\n")
        p = self.review("run", "add x")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("skeptic: claude ok", p.stdout)

    def test_a_reviewer_past_the_time_limit_is_killed_and_counts_as_failed(self):
        (self.bin / "codex").write_text("#!/bin/sh\nexec sleep 30\n")
        (self.repo / "new.py").write_text("x = 1\n")
        p = self.review("run", "add x", REVIEW_TIMEOUT="1")
        folder = Path(p.stdout.splitlines()[0])
        self.assertIn("timed out", (folder / "skeptic.codex.log").read_text())
        self.assertIn("skeptic: claude ok", p.stdout)

    def test_a_claude_lens_past_the_time_limit_keeps_what_it_wrote_marked_partial(self):
        (self.bin / "claude").write_text(f"#!/bin/sh\necho '{CLAUDE_TEXT}'\nexec sleep 30\n")
        (self.repo / "new.py").write_text("x = 1\n")
        p = self.review("run", "add x", FAKE_CODEX_FAIL="1", REVIEW_TIMEOUT="1")
        folder = Path(p.stdout.splitlines()[0])
        review = (folder / "skeptic.md").read_text()
        self.assertTrue(review.startswith("PARTIAL"), review)
        self.assertIn("claude finding", review)
        self.assertEqual(json.loads((folder / "meta.json").read_text())["reviewers"]["skeptic"],
                         {"cli": "claude", "ok": False, "timed_out": True})
        self.assertEqual(p.returncode, 1)
        self.assertIn("skeptic: claude TIMED OUT", p.stdout)
        self.assertEqual(self.gate()["decision"], "block")  # a partial review is not a review

    def test_a_claude_result_that_is_only_a_summary_keeps_the_findings_streamed_before_it(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("review", Path(__file__).with_name("review.py"))
        review = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(review)
        stream = Path(self.repo) / "s.jsonl"
        msg = lambda text: json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}})
        stream.write_text("\n".join([msg("1. high a.py:1 boom"), msg("2. low b.py:2 nit"),
                                      json.dumps({"type": "result", "result": "Two findings."})]) + "\n")
        out = review.claude_review(stream)
        self.assertIn("a.py:1 boom", out)
        self.assertIn("b.py:2 nit", out)
        self.assertTrue(out.endswith("Two findings."), out)

    def test_a_timed_out_lens_takes_the_processes_it_started_down_with_it(self):
        pidfile = Path(self.repo) / "child.pid"
        (self.bin / "claude").write_text(f"#!/bin/sh\nsleep 60 &\necho $! > {pidfile}\nexec sleep 60\n")
        (self.repo / "new.py").write_text("x = 1\n")
        self.review("run", "add x", FAKE_CODEX_FAIL="1", REVIEW_TIMEOUT="1")
        child = int(pidfile.read_text())
        for _ in range(50):
            try:
                os.kill(child, 0)
            except ProcessLookupError:
                break
            time.sleep(0.1)
        else:
            os.kill(child, 9)
            self.fail("the lens's child process outlived the timeout")

    def test_an_interrupted_run_takes_every_running_lens_down_with_it(self):
        import signal as sig
        pidfile = Path(self.repo) / "lens.pid"
        (self.bin / "codex").write_text(f"#!/bin/sh\necho $$ >> {pidfile}\nexec sleep 60\n")
        (self.repo / "new.py").write_text("x = 1\n")
        p = subprocess.Popen(["python3", "-I", str(REVIEW), "run", "add x"], cwd=self.repo, env=self.env,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            if pidfile.exists() and pidfile.read_text().strip():
                break
            time.sleep(0.1)
        p.send_signal(sig.SIGINT)
        p.wait(timeout=20)
        lens = int(pidfile.read_text().split()[0])
        for _ in range(50):
            try:
                os.kill(lens, 0)
            except ProcessLookupError:
                return
            time.sleep(0.1)
        os.kill(lens, 9)
        self.fail("a lens outlived the interrupted run")

    def test_the_time_limit_grows_with_the_diff_and_review_timeout_overrides_it(self):
        (self.repo / "new.py").write_text("x = 1\n")
        small = json.loads((Path(self.review("run", "s").stdout.splitlines()[0]) / "meta.json").read_text())
        (self.repo / "big.txt").write_text("y" * 150_000)
        big = json.loads((Path(self.review("run", "b").stdout.splitlines()[0]) / "meta.json").read_text())
        forced = json.loads((Path(self.review("run", "f", REVIEW_TIMEOUT="5").stdout.splitlines()[0])
                             / "meta.json").read_text())
        self.assertEqual(small["time_limit"], 900)
        self.assertGreater(big["time_limit"], 900)
        self.assertEqual(forced["time_limit"], 5)

    def test_with_no_origin_main_the_run_stops_and_the_gate_warns(self):
        sh(self.repo, "git", "update-ref", "-d", "refs/remotes/origin/main")
        (self.repo / "new.py").write_text("x = 1\n")
        p = self.review("run", "add x")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("git fetch origin", p.stderr)
        self.assertIn("no origin/main", self.gate()["systemMessage"])

    def test_a_stop_from_a_subfolder_sees_the_same_diff_the_review_saw(self):
        (self.repo / "sub").mkdir()
        (self.repo / "new.py").write_text("x = 1\n")
        (self.repo / "sub" / "b.py").write_text("y = 1\n")
        self.review("run", "add x")
        self.assertIsNone(self.gate(cwd=str(self.repo / "sub")))

    def test_committing_the_cost_file_after_the_review_does_not_reopen_the_gate(self):
        (self.repo / "new.py").write_text("x = 1\n")
        self.review("run", "add x")
        (self.repo / "docs" / "retro").mkdir(parents=True)
        (self.repo / "docs" / "retro" / "branch.json").write_text("{}\n")
        self.assertIsNone(self.gate())

    def test_a_secret_like_untracked_file_is_named_but_its_content_is_not_sent(self):
        (self.repo / ".env").write_text("TOKEN=hunter2\n")
        folder = Path(self.review("run", "add env").stdout.splitlines()[0])
        patch = (folder / "diff.patch").read_text()
        self.assertIn(".env: not sent", patch)
        self.assertNotIn("hunter2", patch)

    def test_a_factory_worker_session_is_never_gated(self):
        (self.repo / "new.py").write_text("x = 1\n")
        p = self.review("gate", stdin=json.dumps({"cwd": str(self.repo)}), FACTORY_TASK_DIR="/tmp/t")
        self.assertEqual(p.stdout, "")

    def test_merging_an_unrelated_main_change_keeps_the_review_and_an_overlapping_one_reopens_it(self):
        c = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
        (self.repo / "shared.py").write_text("a = 1\n")
        sh(self.repo, "git", "add", "shared.py"); sh(self.repo, *c, "commit", "-q", "-m", "shared")
        sh(self.repo, "git", "update-ref", "refs/remotes/origin/main", "HEAD")
        sh(self.repo, "git", "checkout", "-q", "-b", "work")
        (self.repo / "new.py").write_text("x = 1\n")
        sh(self.repo, "git", "add", "new.py"); sh(self.repo, *c, "commit", "-q", "-m", "work")
        self.review("run", "add x")
        sh(self.repo, "git", "checkout", "-q", "main")
        (self.repo / "other.py").write_text("o = 1\n")
        sh(self.repo, "git", "add", "other.py"); sh(self.repo, *c, "commit", "-q", "-m", "main moves")
        sh(self.repo, "git", "update-ref", "refs/remotes/origin/main", "HEAD")
        sh(self.repo, "git", "checkout", "-q", "work"); sh(self.repo, *c, "merge", "-q", "--no-edit", "origin/main")
        self.assertIsNone(self.gate())
        sh(self.repo, "git", "checkout", "-q", "main")
        (self.repo / "new.py").write_text("x = 0\n")
        sh(self.repo, "git", "add", "new.py"); sh(self.repo, *c, "commit", "-q", "-m", "main touches new.py")
        sh(self.repo, "git", "update-ref", "refs/remotes/origin/main", "HEAD")
        sh(self.repo, "git", "checkout", "-q", "work")
        subprocess.run([*c, "merge", "-q", "--no-edit", "-X", "ours", "origin/main"], cwd=self.repo, capture_output=True)
        self.assertEqual(self.gate()["decision"], "block")

    def catch_up(self):
        """Check out a branch that merges a moved origin/main into origin/integration-2026-12-21, nothing else."""
        c = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
        sh(self.repo, "git", "checkout", "-q", "-b", "integration")
        (self.repo / "item.py").write_text("i = 1\n")
        sh(self.repo, "git", "add", "item.py"); sh(self.repo, *c, "commit", "-q", "-m", "batch item")
        sh(self.repo, "git", "update-ref", "refs/remotes/origin/integration-2026-12-21", "HEAD")
        sh(self.repo, "git", "checkout", "-q", "main")
        (self.repo / "main.py").write_text("m = 1\n")
        sh(self.repo, "git", "add", "main.py"); sh(self.repo, *c, "commit", "-q", "-m", "main moves")
        sh(self.repo, "git", "update-ref", "refs/remotes/origin/main", "HEAD")
        sh(self.repo, "git", "checkout", "-q", "-b", "catch-up", "origin/integration-2026-12-21")
        sh(self.repo, *c, "merge", "-q", "--no-edit", "origin/main")
        return c

    def test_a_branch_with_the_catch_up_tree_that_is_not_that_merge_is_gated(self):
        """Review of the fold: the same tree, built as one squashed commit on origin/main rather than the merge of the
        batch tip and origin/main, is new work on main and is reviewed."""
        c = self.catch_up()
        sh(self.repo, "git", "checkout", "-q", "-b", "squash", "origin/main")
        sh(self.repo, "git", "checkout", "catch-up", "--", ".")
        sh(self.repo, *c, "commit", "-q", "-m", "whole batch as one commit")
        self.assertEqual(self.gate()["decision"], "block")

    def test_a_catch_up_branch_into_an_integration_branch_is_not_gated(self):
        self.catch_up()
        self.assertIsNone(self.gate())

    def test_a_catch_up_branch_with_one_more_commit_is_gated(self):
        c = self.catch_up()
        (self.repo / "item.py").write_text("i = 2\n")
        sh(self.repo, "git", "add", "item.py"); sh(self.repo, *c, "commit", "-q", "-m", "extra work")
        self.assertEqual(self.gate()["decision"], "block")

    def test_a_catch_up_branch_with_an_uncommitted_edit_is_gated(self):
        self.catch_up()
        (self.repo / "item.py").write_text("i = 2\n")
        self.assertEqual(self.gate()["decision"], "block")

    def test_a_branch_that_differs_from_main_with_no_integration_branch_is_gated(self):
        self.catch_up()
        sh(self.repo, "git", "update-ref", "-d", "refs/remotes/origin/integration-2026-12-21")
        self.assertEqual(self.gate()["decision"], "block")


if __name__ == "__main__":
    unittest.main()
