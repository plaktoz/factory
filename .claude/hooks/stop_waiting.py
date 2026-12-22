"""Stop hook: send back, once, a turn that ends only to say the session will wait.

AGENTS.md ("Ending a turn") lets a turn end only to ask a question, to list what waits on the owner, or to deliver a
pull request. The costing retro (#443 F6) found turns that ended just to say "I'll wait for the agent", so the owner
had to restart them. Owner decision: decision-sweep 2026-12-22, card D5 (build-the-hook), issue #468.

Reads the hook's JSON on stdin and prints a block decision or nothing. It never blocks twice in a row
(`stop_hook_active`), because a wait on a background task the harness reports on is a real reason to end a turn.
"""
import json
import os
import re
import sys

WAIT = re.compile(
    r"\b(?:I'?ll|I will|I am going to|I'm going to|let me|will|going to)\s+(?:now\s+)?"
    r"(?:keep\s+)?(?:wait|waiting|check back|poll|hold)\b"
    r"|\b(?:waiting|standing by|holding)\s+(?:for|on|until)\b"
    r"|\bonce (?:it|they|the \w+) (?:finish|finishes|complete|completes|report|reports|lands|land)\b",
    re.I)
HANDBACK = re.compile(
    r"\?\s*$"  # a line that ends in a question
    r"|\bwaits? on (?:you|the owner)\b|\bwhat waits\b|\bneeds? (?:you|the owner)\b|\byour (?:call|decision|answer)\b"
    r"|https://github\.com/[^\s)]+/pull/\d+|\bPR #\d+|\bpull request #\d+",
    re.I | re.M)
REASON = (
    "This turn ends only to say the session will wait. AGENTS.md lets a turn end only to ask a question, to list "
    "what waits on the owner, or to deliver a pull request. Keep working on what the wait does not block. If the "
    "only work left is a background task the harness will report on, name that task in one line and stop.")


def last_text(event):
    """The final reply's text. Only the documented field is read: the transcript's format is internal, and at Stop
    time it may not hold the final message yet."""
    text = event.get("last_assistant_message")
    return text if isinstance(text, str) else ""


def verdict(event):
    """The block decision for this Stop event, or None to let the turn end."""
    if event.get("stop_hook_active"):
        return None
    text = last_text(event)
    if not WAIT.search(text) or HANDBACK.search(text):
        return None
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
    out = verdict(event)
    if out:
        print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
