"""Plan files follow AGENTS.md Delivering step 2 (issue #367).

A plan is `docs/plans/<branch>.md`. Two rules a check can decide:

- A ticked box carries its evidence on the same line, as an acceptance criterion does: a parenthesised group that
  starts with `test:`, `commit`, `command:` or `evidence:`, such as `(test: test_export_async, commit 3f9a1c)`.
- A plan whose every box is ticked is finished, so it must not reach `main`: the pull request that finishes the task
  deletes it. A plan with an open box may stay between the pull requests of one task.

`plan_problems` is pure: it takes a file's name and text and returns one problem per broken rule.
"""
from __future__ import annotations

import re

BOX = re.compile(r"^\s*[-*]\s+\[([ xX])\]\s+(.*)$")
EVIDENCE = re.compile(r"\((?:test:|commit\s+[0-9a-f]{7,}|command:|evidence:)[^)]*\)", re.I)


def plan_problems(name: str, text: str) -> list[str]:
    """One problem per ticked box with no evidence, and one when every box is ticked."""
    problems, boxes, ticked = [], 0, 0
    for n, line in enumerate(text.split("\n"), 1):
        m = BOX.match(line)
        if not m:
            continue
        boxes += 1
        if m.group(1) in "xX":
            ticked += 1
            if not EVIDENCE.search(m.group(2)):
                problems.append(f"{name}:{n}: a ticked box needs its evidence on the line, "
                                f"such as (test: <name>), (commit <sha>) or (command: <cmd>)")
    if boxes and ticked == boxes:
        problems.append(f"{name}: every box is ticked, so the task is done; delete the plan in the pull request "
                        f"that finishes it (AGENTS.md, Delivering step 2)")
    return problems
