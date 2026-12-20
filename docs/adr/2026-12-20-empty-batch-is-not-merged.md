---
scope: repo
repo: factory
topic: empty-batch-is-not-merged
status: proposed
supersedes: []
---

# A new integration branch with no item yet is open, not a merged batch

## Decision

A listed `integration-*` branch is a merged batch, closed out and not joined, only when its batch pull request into `main` is merged. A branch with no merged batch pull request is open and is joined, even when its tip is in `origin/main`.

This ADR is `proposed` because it changes row `2026-12-20-integration-branch-calls D2 join-any-open` in `openspec/specs/process/spec.md`, which says "A branch whose tip is in `origin/main` is a merged batch: it is closed out, not joined".

What changes after acceptance:
- Row D2's Rule: "joins the oldest branch whose batch pull request is not merged ... A branch whose batch pull request into `main` is merged is a merged batch: it is closed out, not joined." Why and Not chosen stay; Not chosen adds "The tip test alone (a new branch before its first item has its tip in `origin/main`, so the next session deletes it)."
- The "One at a time" bullet in "Integration branch" follows, and drops the interim line.
- A session that makes a branch opens the batch pull request at once, as a draft, so the test has a pull request to read. This replaces "the session whose item is the first to merge opens the batch pull request", and comments then go on the draft.

## Context

Issue #364 put the route in force. Its third adversarial review (skeptic finding 1) traced a session that makes `integration-<date>` from `origin/main` and moves its item there. CI takes a minute or two. A second session that lists the branches in that window finds a tip in `origin/main`, reads it as a merged batch, sends the open item back to `main` and deletes the branch. The fourth review (architect and minimalist, finding 1) noted that the spec's first fix for this contradicted row D2, which only a `proposed` ADR may change.

Until this is settled, the spec keeps row D2's tip test and tells a session that makes a branch to move its item there in the same turn. That shortens the window but does not close it.

The fourth review (architect finding 2) also showed that a merged-pull-request test keyed on the branch name alone would match an earlier batch of the same day's name. Opening the batch pull request at creation, and testing that pull request's number, avoids that.

## Options considered

1. **Merged means the batch pull request merged, opened as a draft at creation (recommended).** For: the record is GitHub's own, and a branch of any age reads right. Against: one more `gh` call when a branch is made, and the D3 wording on who opens the batch pull request changes.
2. **Keep the tip test and add a grace period (a branch younger than an hour is open).** For: no new pull request. Against: a clock rule, and a slow CI run still loses its batch.
3. **Keep row D2 as written.** For: no change. Against: the race above stays.

## Source

The third and fourth adversarial reviews of branch `plaktoz/integration-route-in-force` (issue #364), 2026-12-20: skeptic finding 1 (third), architect findings 1 and 2 and minimalist finding 1 (fourth). The rule it would change is row `2026-12-20-integration-branch-calls D2 join-any-open`.
