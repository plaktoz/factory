"""Plan files follow AGENTS.md Delivering step 2 (issue #367).

A plan is `docs/plans/<branch>.md`. The rules a check can decide:

- A ticked box carries its evidence on the same line, as an acceptance criterion does: a parenthesised group that
  starts with `test:`, `commit`, `command:` or `evidence:`, such as `(test: test_export_async, commit 3f9a1c)`.
- A parked box, `[-]`, names the issue that blocks it (AGENTS.md, Delivering: a problem outside the file scope).
- A plan whose every box is ticked is finished, so it must not reach `main`: the pull request that finishes the task
  deletes it. A plan with an open or parked box may stay between the pull requests of one task.

Lines inside a fenced code block are examples, not boxes.

`plan_problems` is pure: it takes a file's name and text and returns one problem per broken rule.
"""
from __future__ import annotations

import re

BOX = re.compile(r"^\s*[-*]\s+\[([ xX-])\]\s+(.*)$")
ISSUE = re.compile(r"#\d+|/issues/\d+")
EVIDENCE = re.compile(r"\((?:test:|commit\s+[0-9a-f]{6,}|command:|evidence:)[^)]*\)", re.I)


def plan_problems(name: str, text: str) -> list[str]:
    """One problem per ticked box with no evidence, and one when every box is ticked."""
    problems, boxes, ticked, fenced = [], 0, 0, False
    for n, line in enumerate(text.split("\n"), 1):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        m = BOX.match(line)
        if fenced or not m:
            continue
        boxes += 1
        if m.group(1) == "-":
            if not ISSUE.search(m.group(2)):
                problems.append(f"{name}:{n}: a parked box [-] names the issue that blocks it, such as #123")
        elif m.group(1) in "xX":
            ticked += 1
            if not EVIDENCE.search(m.group(2)):
                problems.append(f"{name}:{n}: a ticked box needs its evidence on the line, "
                                f"such as (test: <name>), (commit <sha>) or (command: <cmd>)")
    if boxes and ticked == boxes:
        problems.append(f"{name}: every box is ticked, so the task is done; delete the plan in the pull request "
                        f"that finishes it (AGENTS.md, Delivering step 2)")
    return problems
