"""Tests for stop_waiting.py. Run: python3 -I .claude/hooks/test_stop_waiting.py"""
import json, os, subprocess, unittest
from pathlib import Path

HOOK = Path(__file__).with_name("stop_waiting.py")
CLEAN_ENV = {k: v for k, v in os.environ.items() if k not in ("ADVERSARIAL_REVIEWER", "FACTORY_TASK_DIR")}


def run(stdin, **env):
    p = subprocess.run(["python3", "-I", str(HOOK)], input=stdin, capture_output=True, text=True,
                       env={**CLEAN_ENV, **env})
    return p.returncode, p.stdout.strip()


def stop(message, **event):
    code, out = run(json.dumps({"hook_event_name": "Stop", "last_assistant_message": message, **event}))
    assert code == 0, code
    return json.loads(out) if out else None


class StopWaitingTest(unittest.TestCase):
    def test_a_waiting_only_ending_is_sent_back_once(self):  # AC-1
        for text in ("I'll wait for the agent to finish.",
                     "The review is running in the background. I will keep waiting until it reports.",
                     "Standing by for the CI run.",
                     "Waiting on the subagent; I'll check back once it finishes."):
            with self.subTest(text=text):
                out = stop(text)
                self.assertEqual(out["decision"], "block")
                self.assertIn("Keep working", out["reason"])
                self.assertIn("name that task in one line", out["reason"])

    def test_an_ending_that_hands_back_is_not_blocked(self):  # AC-2
        for text in ("I'll wait for your answer: should the hook also run in Codex?",
                     "While the agent runs, here is what waits on you:\n- merge batch #454",
                     "Delivered https://github.com/plaktoz/factory/pull/469; I'll wait for its checks.",
                     "Opened PR #469 and I will wait for auto-merge.",
                     "Done. All tests pass."):
            with self.subTest(text=text):
                self.assertIsNone(stop(text))

    def test_a_second_stop_in_a_row_is_never_blocked(self):  # AC-3
        self.assertIsNone(stop("I'll wait for the agent to finish.", stop_hook_active=True))

    def test_bad_input_and_non_owner_processes_pass_silently(self):  # AC-4
        self.assertEqual(run("not json"), (0, ""))
        self.assertEqual(run("[]"), (0, ""))
        self.assertEqual(run(json.dumps({"hook_event_name": "Stop"})), (0, ""))
        self.assertEqual(run(json.dumps({"last_assistant_message": 3})), (0, ""))
        waiting = json.dumps({"last_assistant_message": "I'll wait for the agent."})
        self.assertEqual(run(waiting, FACTORY_TASK_DIR="/tmp/t"), (0, ""))
        self.assertEqual(run(waiting, ADVERSARIAL_REVIEWER="1"), (0, ""))

    def test_settings_run_the_hook_on_stop_after_the_review_gate(self):  # AC-5
        settings = json.loads((HOOK.parents[1] / "settings.json").read_text())
        commands = [h["command"] for group in settings["hooks"]["Stop"] for h in group["hooks"]]
        self.assertIn("review.py\" gate", commands[0])
        self.assertTrue(commands[-1].endswith("stop_waiting.py\""))


if __name__ == "__main__":
    unittest.main()
