---
scope: repo
repo: factory
topic: raised-issues-keep-moving
status: proposed
supersedes: []
---

# A raised issue keeps moving when no stop trigger applies

## Decision

Before a session parks work or files an issue as a question for the owner, it checks the choice against the stop triggers in `AGENTS.md`. When no trigger applies, or one option avoids every trigger, the session decides it by the decision order and keeps working on it in the same session. An issue it raises is work it carries on, not a wait.

## Source

The owner in chat, 2026-12-20: "lesson for Issues #396 and #397 can be handled by agents. means once the ticket is raised, the session needs to continue working on it instead of waiting. add a rule for this."

## Context

#396 was filed as a question for the owner, though the owner's 2026-12-02 `accept-router` answer and the `cmd-task-non-zero-exit-is-a-check-failure` row already settled it. #397 named a `.github/` job, though its other option, a recorded Linux run, needed no owner. A session in round 1 checked both against the stop triggers and did each without the owner.

## Options considered

1. **Check the triggers, then keep working (chosen by the owner).**
2. **Park every question issue until the owner answers.** Rejected: it is the wait this rule removes.
