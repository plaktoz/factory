"""Tests for stop_waiting.py. Run: python3 -I .claude/hooks/test_stop_waiting.py"""
import json, os, subprocess, tempfile, unittest, uuid
from pathlib import Path

HOOK = Path(__file__).with_name("stop_waiting.py")
CLEAN_ENV = {k: v for k, v in os.environ.items() if k not in ("ADVERSARIAL_REVIEWER", "FACTORY_TASK_DIR")}


class StopWaitingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.session = str(uuid.uuid4())

    def tearDown(self):
        self.tmp.cleanup()

    def run_hook(self, stdin, **env):
        p = subprocess.run(["python3", "-I", str(HOOK)], input=stdin, capture_output=True, text=True,
                           env={**CLEAN_ENV, "TMPDIR": self.tmp.name, **env})
        return p.returncode, p.stdout.strip()

    def stop(self, message, **event):
        code, out = self.run_hook(json.dumps({"hook_event_name": "Stop", "session_id": self.session,
                                              "last_assistant_message": message, **event}))
        self.assertEqual(code, 0)
        return json.loads(out) if out else None

    def test_a_waiting_only_ending_is_sent_back(self):  # AC-1
        for text in ("I'll wait for the agent to finish.",
                     "I\u2019ll wait for the agent to finish.",
                     "The review is running in the background. I will keep waiting until it reports.",
                     "Standing by for the CI run.",
                     "I'll be notified when it completes.",
                     "I'll continue once the review is done.",
                     "Once the agent finishes, I'll continue.",
                     "Nothing waits on you. I'll wait for the review agent to finish.",
                     "Nothing else waits on you. I'll wait for the agent.",
                     "No work waits on you. I'll wait for the review agent.",
                     "Pushed the fix for #468 to the branch. I'll wait for CI to go green.",
                     "I merged origin/main into the branch; issue #468 stays open. I'll wait for CI.",
                     "The other session pushed PR #460; I'll wait for it to merge.",
                     "Waiting on PR #460 from the other session to merge before I continue."):
            with self.subTest(text=text):
                self.session = str(uuid.uuid4())
                out = self.stop(text)
                self.assertEqual(out["decision"], "block")
                self.assertIn("Keep working", out["reason"])
                self.assertIn("name that task in one line", out["reason"])

    def test_an_ending_that_hands_back_is_not_blocked(self):  # AC-2
        for text in ("I'll wait for your answer: should the hook also run in Codex?",
                     "While the agent runs, here is what waits on you:\n- merge batch #454",
                     "Batch #454 needs your merge; I'll wait.",
                     "Implemented X and committed 3a1b2c. I'm waiting for your decision on the schema ADR.",
                     "Committed the fix locally. I'll hold off on pushing until you say so.",
                     "I'd wait until CI is green on #470.",
                     "Waiting on the owner:\n- merge batch #454",
                     "Waiting on you: approve the ADR.",
                     "Pushed the branch and opened PR #470; I'll wait for auto-merge.",
                     "Done. Merged PR #470. I'll continue with #471 next session.",
                     "PR #470 is open (https://github.com/o/r/pull/470); I'll check back when CI is green.",
                     "Opened https://github.com/plaktoz/factory/pull/469; I'll wait for its checks.",
                     "Delivered pull request #469 and I will wait for auto-merge.",
                     "Done. All tests pass."):
            with self.subTest(text=text):
                self.assertIsNone(self.stop(text))

    def test_a_finished_report_using_wait_words_is_not_blocked(self):
        for text in ("Done, committed locally. The watcher will poll every 5 s.",
                     "The invariant will hold after the fix.",
                     "Answer: the engine retries once the worker finishes.",
                     "The fix removes the spin waiting for the lock.",
                     "Fixed the hook so that `I'll wait for the agent` is sent back. Done, committed locally."):
            with self.subTest(text=text):
                self.assertIsNone(self.stop(text))

    def test_it_blocks_once_per_chain_of_stops(self):  # AC-3
        wait = "I'll wait for the agent to finish."
        self.assertEqual(self.stop(wait)["decision"], "block")
        self.assertIsNone(self.stop(wait, stop_hook_active=True))
        self.assertIsNone(self.stop(wait, stop_hook_active=True))
        self.assertEqual(self.stop(wait)["decision"], "block")  # a new turn starts a new chain

    def test_another_hooks_block_does_not_switch_it_off(self):
        # stop_hook_active is set after any Stop hook blocks, such as the review gate; this hook keeps its own record.
        self.assertIsNone(self.stop("Done. All tests pass."))
        out = self.stop("I'll wait for the agent to finish.", stop_hook_active=True)
        self.assertEqual(out["decision"], "block")

    def test_sessions_are_counted_apart_and_no_session_never_blocks(self):
        self.assertEqual(self.stop("I'll wait for the agent.")["decision"], "block")
        self.session = str(uuid.uuid4())
        self.assertEqual(self.stop("I'll wait for the agent.", stop_hook_active=True)["decision"], "block")
        self.session = ""
        self.assertIsNone(self.stop("I'll wait for the agent."))

    def test_a_missing_message_is_reported_once_per_chain_and_clears_the_last_record(self):
        self.assertEqual(self.stop("I'll wait for the agent.")["decision"], "block")
        event = {"hook_event_name": "Stop", "session_id": self.session}
        code, out = self.run_hook(json.dumps(event))
        self.assertIn("nothing was checked", json.loads(out)["systemMessage"])
        self.assertEqual(self.run_hook(json.dumps({**event, "stop_hook_active": True})), (0, ""))
        # the first stop of that chain cleared the last turn's record, so a later wait in the chain is still checked
        self.assertEqual(self.stop("I'll wait for the agent.", stop_hook_active=True)["decision"], "block")

    def test_bad_input_and_non_owner_processes_pass_silently(self):  # AC-4
        self.assertEqual(self.run_hook("not json"), (0, ""))
        self.assertEqual(self.run_hook("[]"), (0, ""))
        waiting = json.dumps({"session_id": self.session, "last_assistant_message": "I'll wait for the agent."})
        self.assertEqual(self.run_hook(waiting, FACTORY_TASK_DIR="/tmp/t"), (0, ""))
        self.assertEqual(self.run_hook(waiting, ADVERSARIAL_REVIEWER="1"), (0, ""))

    def test_settings_run_the_hook_on_stop_beside_the_review_gate(self):  # AC-5
        settings = json.loads((HOOK.parents[1] / "settings.json").read_text())
        commands = [h["command"] for group in settings["hooks"]["Stop"] for h in group["hooks"]]
        self.assertTrue(any(c.endswith("review.py\" gate") for c in commands))
        self.assertTrue(any(c.endswith("stop_waiting.py\"") for c in commands))


if __name__ == "__main__":
    unittest.main()
