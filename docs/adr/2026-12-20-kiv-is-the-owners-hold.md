---
scope: repo
repo: factory
topic: kiv-is-the-owners-hold
status: proposed
supersedes: []
---

# An issue labelled `kiv` is held by the owner

## Decision

The owner labels an issue `kiv` when its blocker is on the owner's side. A session leaves a `kiv` issue out of its plans, batches and goals, and does not change it. When the owner removes the label, the issue is open work again.

## Source

The owner in chat, 2026-12-20: "add a rule that when the ticket is labelled with kiv. it is intentionally marked by user that this is a blocker at user end and agent will continue when user remove the kiv label."

## Context

#359 needs a gateway key only the owner can get. The owner labelled it `kiv` the same day, and round 1 left it out.

## Options considered

1. **A `kiv` label (chosen by the owner).**
2. **A comment on each held issue.** Rejected: a session has to read every thread to find it.
3. **Close the issue.** Rejected: the work is lost from the open list.
