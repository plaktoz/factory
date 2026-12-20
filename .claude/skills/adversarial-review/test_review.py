"""Tests for review.py. Run: python3 -I .claude/skills/adversarial-review/test_review.py"""
import json, os, subprocess, tempfile, unittest
from pathlib import Path

REVIEW = Path(__file__).with_name("review.py")

# Fake CLIs. codex writes its -o file unless FAKE_CODEX_FAIL is set; claude prints to stdout.
FAKE_CODEX = """#!/bin/sh
[ -n "$FAKE_CODEX_FAIL" ] && { echo "401 Unauthorized"; exit 1; }
while [ $# -gt 0 ]; do [ "$1" = "-o" ] && { shift; out="$1"; }; shift; done
echo "1. [low] codex finding" > "$out"
"""
FAKE_CLAUDE = """#!/bin/sh
echo "1. [low] claude finding"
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
        out = self.gate(stop_hook_active=True)
        self.assertNotIn("decision", out)
        self.assertIn("no review", out["systemMessage"])

    def test_a_reviewer_process_is_never_gated(self):
        (self.repo / "new.py").write_text("x = 1\n")
        p = self.review("gate", stdin="{}", ADVERSARIAL_REVIEWER="1")
        self.assertEqual(p.stdout, "")

    def test_a_small_change_gets_the_skeptic_on_codex(self):
        (self.repo / "new.py").write_text("x = 1\n")
        p = self.review("run", "add x")
        folder = Path(p.stdout.splitlines()[0])
        meta = json.loads((folder / "meta.json").read_text())
        self.assertEqual(meta["reviewers"], {"skeptic": {"cli": "codex", "ok": True}})
        self.assertIn("codex finding", (folder / "skeptic.md").read_text())
        self.assertIn("new.py", (folder / "diff.patch").read_text())

    def test_a_lens_falls_back_to_claude_when_codex_fails(self):
        (self.repo / "new.py").write_text("x = 1\n")
        p = self.review("run", "add x", FAKE_CODEX_FAIL="1")
        folder = Path(p.stdout.splitlines()[0])
        self.assertEqual(json.loads((folder / "meta.json").read_text())["reviewers"]["skeptic"]["cli"], "claude")
        self.assertIn("claude finding", (folder / "skeptic.md").read_text())
        self.assertIn("401", (folder / "skeptic.codex.log").read_text())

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

    def test_an_item_cut_from_main_is_reviewed_alone_while_a_batch_holds_earlier_items(self):
        """Integration branch, row strict-off: an item never takes in the batch, so its review is its own diff."""
        commit = ("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m")
        sh(self.repo, "git", "checkout", "-q", "-b", "integration-2026-12-20")
        (self.repo / "earlier.py").write_text("x = 1\n"); sh(self.repo, "git", "add", "."); sh(self.repo, *commit, "earlier")
        sh(self.repo, "git", "checkout", "-q", "-b", "item", "origin/main")
        (self.repo / "mine.py").write_text("y = 1\n"); sh(self.repo, "git", "add", "."); sh(self.repo, *commit, "mine")
        self.assertEqual(self.review("run", "add y").returncode, 0)
        folder = max((self.repo / ".scratch" / "adversarial-review").iterdir())
        diff = (folder / "diff.patch").read_text()
        self.assertIn("mine.py", diff)
        self.assertNotIn("earlier.py", diff)


if __name__ == "__main__":
    unittest.main()
