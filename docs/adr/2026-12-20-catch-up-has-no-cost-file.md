---
scope: repo
repo: factory
topic: catch-up-has-no-cost-file
status: proposed
supersedes: []
---

# A catch-up pull request into an integration branch has no cost file and no adversarial review

## Decision

A `catch-up-<date>` pull request merges `origin/main` into the integration branch and changes nothing else. It commits no `docs/retro/<branch>.json` cost file and needs no adversarial review. The Stop hook lets a session end its turn on such a branch.

This ADR is `proposed` because it changes row `2026-12-19-trim-agents-md D4 keep-both` in `openspec/specs/process/spec.md`, which says "every pull request keeps its `docs/retro/<branch>.json` cost file".

What changes after acceptance:
- Row D4: "every pull request keeps its cost file, except a catch-up into an integration branch (process spec, \"Integration branch\")". Why and Not chosen stay.
- The "Integration branch" section: the "Keeping the batch up to date with `main`" bullet says who makes a catch-up (each session that adds an item, and the session that lists the batch for the owner, when the batch pull request is `BEHIND`) and that it has no cost file or review.
- `.claude/skills/adversarial-review/review.py gate`: on a branch whose tree is the clean merge of an `integration-*` branch and `origin/main`, the gate does not block.

## Context

`main`'s branch protection needs a pull request to be up to date before it merges. The `integration-*` rule refuses a direct push, and GitHub's "Update branch" on the batch pull request is refused as well (HTTP 422, "Changes must be made through a pull request", probed 2026-12-20). So the batch can only catch up with `main` through a pull request into the integration branch. The CI step for `integration-*` (issue #364) passes a pull request that only merges `origin/main`.

The second adversarial review of issue #364's change (architect finding 2, skeptic findings 2 and 5) showed two problems with that pull request:

- `task-record.py write` diffs against `origin/main`. On a catch-up branch that diff is the whole batch, so the cost file would bill every item's commits, lines and `Agent-Run:` sessions a second time. With `--base origin/<integration>` it bills `main`'s commits instead. Either way the retro double-counts.
- `review.py`'s Stop hook diffs against `origin/main` too, so it blocks the session until it reviews the whole batch.

A cost file in the catch-up would also make it more than a merge of `origin/main`, so the CI step would classify it as low-risk work and fail it.

Until this ADR is settled, no session makes a catch-up. A session that lists the batch for the owner says when the batch is `BEHIND`, and the owner decides.

## Options considered

1. **No cost file and no review for a catch-up (recommended).** For: the catch-up adds no work, so there is nothing to bill or review, and the CI step can stay strict (no change of its own). Against: one exception to D4, and a small change to `review.py`'s gate.
2. **Teach `task-record.py` and `review.py` to measure a catch-up against the integration branch and to skip `main`'s commits.** For: D4 holds without an exception. Against: more code in two owner-only tools for a record that would still be empty, and the CI step must then allow the cost file.
3. **The owner makes each catch-up by hand.** For: no rule change. Against: an interruption each time `main` moves before the owner merges the batch, which is what the batch exists to remove.

## Source

The second adversarial review of branch `plaktoz/integration-route-in-force` (issue #364), 2026-12-20, architect finding 2 and skeptic findings 2 and 5. The live probe of PRs #406 and #407, 2026-12-20. The rule it would change is row `2026-12-19-trim-agents-md D4 keep-both`.
