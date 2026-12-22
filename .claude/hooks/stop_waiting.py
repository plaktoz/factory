"""Stop hook: send back, once, a turn that ends only to say the session will wait.

AGENTS.md ("Ending a turn") lets a turn end only to ask a question, to list what waits on the owner, or to deliver a
pull request. The costing retro (#443 F6) found turns that ended just to say "I'll wait for the agent", so the owner
had to restart them. Owner decision: decision-sweep 2026-12-22, card D5 (build-the-hook), issue #468.

Reads the hook's JSON on stdin and prints a block decision, a warning, or nothing. It never blocks two stops in a row
of one session, because a wait on a background task the harness reports on is a real reason to end a turn. It keeps
its own record of that block instead of reading `stop_hook_active`: Claude Code runs a group's Stop hooks in
parallel and sets that flag after any of them blocks, so the review gate's block would otherwise switch this hook
off, and this hook's block would switch the gate off.
"""
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

ME = r"(?:I'll|I will|I'm going to|I am going to|I'm|I am|let me|I'd|we'll|we will)"
WAIT = re.compile(
    ME + r"\s+(?:now\s+|just\s+|then\s+)?(?:keep\s+|be\s+)?"
    r"(?:wait|waiting|check back|checking back|poll|polling|stand by|standing by|hold off|notified|pick (?:it|this) up)\b"
    r"|^\s*(?:still\s+)?(?:waiting|standing by)\s+(?:for|on|until)\b"
    r"|" + ME + r"\s+(?:continue|resume|carry on)\s+(?:when|once|after)\b",
    re.I | re.M)
HANDBACK = re.compile(
    r"\?\s*$"  # a line that ends in a question
    r"|\bwhat waits on (?:you|the owner)\b|\bwaits? on (?:you|the owner)\b"
    r"|\b(?:needs|waits for) your (?:call|decision|answer|approval|merge|review)\b"
    r"|\b(?:opened|delivered|merged|pushed|sent)\b[^\n]{0,80}?(?:https://github\.com/\S+/pull/\d+|\bPR #\d+|\bpull request #\d+)",
    re.I | re.M)
REASON = (
    "This turn ends only to say the session will wait. AGENTS.md lets a turn end only to ask a question, to list "
    "what waits on the owner, or to deliver a pull request. Keep working on what the wait does not block. If the "
    "only work left is a background task the harness will report on, name that task in one line and stop.")
NO_TEXT = "Waiting-only check: the Stop event had no last_assistant_message, so nothing was checked."


def marker(event):
    """This session's record that the hook blocked its last stop, in the system temp folder."""
    session = str(event.get("session_id") or "")
    key = hashlib.sha256(session.encode()).hexdigest()[:32]
    return Path(tempfile.gettempdir(), f"claude-stop-waiting-{key}")


def verdict(event):
    """The hook's output for this Stop event, or None to let the turn end in silence."""
    text = event.get("last_assistant_message")
    if not isinstance(text, str):
        return {"systemMessage": NO_TEXT}
    text = text.replace("\u2019", "'")
    mark = marker(event)
    if mark.exists():
        mark.unlink(missing_ok=True)  # it blocked the last stop: let this one end
        return None
    if not WAIT.search(text) or HANDBACK.search(text):
        return None
    mark.write_text("blocked\n")
    return {"decision": "block", "reason": REASON}


def main():
    if os.environ.get("ADVERSARIAL_REVIEWER") or os.environ.get("FACTORY_TASK_DIR"):
        return 0  # a reviewer or a factory worker: not an owner-facing turn
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(event, dict):
        return 0
    try:
        out = verdict(event)
    except OSError:
        return 0  # the marker could not be read or written: never stop a turn over this hook's own state
    if out:
        print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
