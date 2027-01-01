"""Runs check.mjs, the decision page's browser check, on a one-card and a two-card page (#568).

Run: python3 -I .claude/skills/decision-page/scripts/test_check_mjs.py

It needs node, the repo's pinned puppeteer (`npm ci` at the repo root) and a Chrome that puppeteer finds. Without any
of them every test skips, so on a machine or a CI runner with no browser it proves nothing: the docs-checks workflow
does not run it for that reason. Headless Chrome also hangs under load (#371), so a run that times out is skipped, not
failed; only a checker that runs to the end and reports FAIL fails the test.
"""
import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
RENDER, CHECK = HERE / "render.py", HERE / "check.mjs"
TIMEOUT = 90

CARD = {
    "id": "D1", "title": "Branch name", "ref": "Working rules",
    "trigger": "reopens-decision", "trigger_detail": "Changes the naming rule.",
    "question": "What should a new branch be called?",
    "today": "Branches are named after the issue.", "after": "Branches are named after the run.",
    "preview": "plaktoz/run-42",
    "options": [
        {"id": "run", "name": "Run name", "recommended": True, "see": "Branch names match the run.",
         "asks": "nothing", "pros": ["One name to search"], "cons": ["Old branches differ"]},
        {"id": "issue", "name": "Issue name", "see": "Branch names match the issue.",
         "asks": "nothing", "pros": ["No change"], "cons": ["Two names"]},
    ],
    "why": "One name is easier to find.",
}


def _page(cards: int) -> dict:
    decisions = []
    for n in range(1, cards + 1):
        card = copy.deepcopy(CARD)
        card["id"] = f"D{n}"
        decisions.append(card)
    return {"title": "T", "intro": "I", "target": "AGENTS.md", "storage_key": "k", "decisions": decisions}


def _check(cards: int) -> tuple[int, str]:
    with tempfile.TemporaryDirectory() as d:
        src = Path(d) / "page.json"
        src.write_text(json.dumps(_page(cards)), encoding="utf-8")
        # render.py writes the .html beside the json and prints one status line; never redirect that line into the file.
        subprocess.run([sys.executable, "-I", str(RENDER), str(src)], check=True, capture_output=True)
        try:
            r = subprocess.run(["node", str(CHECK), str(src.with_suffix(".html"))], cwd=REPO, capture_output=True,
                               text=True, timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            raise unittest.SkipTest(f"headless Chrome did not finish in {TIMEOUT}s (#371)")
        return r.returncode, r.stdout + r.stderr


def _browser_or_skip() -> None:
    if not shutil.which("node"):
        raise unittest.SkipTest("node is not installed")
    if not (REPO / "node_modules" / "puppeteer").is_dir():
        raise unittest.SkipTest("puppeteer is not installed: run `npm ci` at the repo root")


def _env_problem(out: str) -> bool:
    """A launch failure (no Chrome, a sandbox that forbids it) says nothing about the page."""
    return any(s in out for s in ("Could not find Chrome", "Failed to launch", "No usable sandbox", "ECONNREFUSED"))


class CheckMjsTests(unittest.TestCase):
    def setUp(self):
        _browser_or_skip()

    def _assert_passes(self, cards: int):
        code, out = _check(cards)
        if code != 0 and _env_problem(out):
            self.skipTest("Chrome could not start here")
        self.assertEqual(code, 0, f"check.mjs failed on a {cards}-card page:\n" + "\n".join(
            l for l in out.splitlines() if l.startswith("FAIL")))
        self.assertIn("ALL CHECKS PASSED", out)

    def test_a_one_card_page_passes_the_checker(self):
        """#568: the checker changed the only card and marked it NOT SURE, so the second click undid the first."""
        self._assert_passes(1)

    def test_a_two_card_page_still_passes_the_checker(self):
        self._assert_passes(2)


if __name__ == "__main__":
    unittest.main()
