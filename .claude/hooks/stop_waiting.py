"""Stop hook: send back, once, a turn that ends only to say the session will wait.

AGENTS.md ("Ending a turn") lets a turn end only to ask a question, to list what waits on the owner, or to deliver a
pull request. The rule and its reason: process spec row `2026-12-22-decision-sweep D5 build-the-hook`. How it
shares the Stop event with the review gate: `stop-hooks-block-once-per-chain` in docs/decisions.md. Issue #468.

Reads the hook's JSON on stdin and prints a block decision, a warning, or nothing.
"""
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

ME = r"(?:I'll|I will|I'm going to|I am going to|I'm|I am|let me|we'll|we will)"
WAIT = re.compile(
    ME + r"\s+(?:now\s+|just\s+|then\s+)?(?:keep\s+|be\s+)?"
    r"(?:wait|waiting|check back|checking back|poll|polling|stand by|standing by|notified|pick (?:it|this) up)\b"
    r"|^\s*(?:still\s+)?(?:waiting|standing by)\s+(?:for|on|until)\b"
    r"|" + ME + r"\s+(?:continue|resume|carry on)\b",
    re.I | re.M)
HANDBACK = re.compile(
    r"\?\s*$"  # a line that ends in a question
    r"|^(?!.*\b(?:nothing|no\b|none)\b)[^\n]*\b(?:waits?|waiting) on (?:you|the owner)\b"
    r"|\b(?:wait|waits|waiting|needs|need)(?: for)? your (?:call|decision|answer|approval|merge|review|go-ahead)\b"
    r"|\buntil you (?:say|decide|answer|approve|merge)\b"
    r"|(?:^|\bI |\band |[.;,]\s+)(?:opened|delivered|merged)\b[^\n]{0,80}?(?:/pull/\d+|\bPR #\d+|\bpull request #\d+)"
    r"|\bPR #\d+ is (?:open|merged|up)\b",
    re.I | re.M)
REASON = (
    "This turn ends only to say the session will wait. AGENTS.md lets a turn end only to ask a question, to list "
    "what waits on the owner, or to deliver a pull request. Keep working on what the wait does not block. If the "
    "only work left is a background task the harness will report on, name that task in one line and stop.")
NO_TEXT = "Waiting-only check: the Stop event had no last_assistant_message, so nothing was checked."


def marker(session):
    """This session's record that the hook blocked in the current chain of stops, in the system temp folder."""
    return Path(tempfile.gettempdir(), f"claude-stop-waiting-{hashlib.sha256(session.encode()).hexdigest()[:32]}")


def verdict(event):
    """The hook's output for this Stop event, or None to let the turn end in silence."""
    session = event.get("session_id")
    if not isinstance(session, str) or not session:
        return None  # no session to keep the once-only record for: never block
    mark = marker(session)
    if not event.get("stop_hook_active"):
        mark.unlink(missing_ok=True)  # a new chain of stops, cleared first: a record from an earlier turn never counts
    elif mark.exists():
        return None  # it already blocked in this chain
    text = event.get("last_assistant_message")
    if not isinstance(text, str):
        return None if event.get("stop_hook_active") else {"systemMessage": NO_TEXT}  # warn once per chain
    text = re.sub(r"`[^`]*`", "", text.replace("\u2019", "'"))  # a quoted phrase is not the session speaking
    if not WAIT.search(text) or HANDBACK.search(text):
        return None
    os.close(os.open(mark, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600))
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
        return 0  # the marker could not be read or written: a nudge fails open
    if out:
        print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
