---
scope: repo
repo: factory
topic: crash-state-marker
status: proposed
supersedes: []
---

# A marker for a crash between the feedback record and the saved reset

## Decision

Pending. The engine must re-apply a saved rework route when it died after writing the feedback record but before `run.json` holds the reset (#548). That same on-disk state also occurs when the engine dies inside an owner reset (#414). Re-applying there would rerun kept work. This ADR asks only: **what marks the first crash, so the engine can tell the two apart?**

Recommended: **option 1, a marker file written by `_route_back` before its record write, and removed once `_apply` has saved `run.json`.**

## Context

Facts checked on 2027-01-01 by running the tests in the repo's own test tiers, on `main` and on a WIP branch that re-applies the saved route on any `running` run.

- The **#548 case** leaves `run.json` as `running` at the failed stage, with `pending-route.json` present and its loop count not yet moved. Re-applying it is correct.
- The **#414 owner-reset case** (`test_a_crash_inside_the_owner_reset_converges_on_the_next_run`, parametrised over `frontend`, `docs` and `branches`) leaves `run.json` as `running` at the failed stage too. Its route is also still present, because the reset runs before the route file is cleared. Re-applying it reruns the kept tracks `frontend` and `docs`. The test expects them to keep their work, and the WIP branch fails it with starts `[2, 2, 2]` where `[2, 1, 1]` is required.
- A human rework's wait (`test_a_human_rework_wait_does_not_apply_a_route_left_by_an_earlier_gate_route`) must not apply a saved route at all. The spec's Errors paragraph says a pass on another operation's wait deletes it. The WIP branch also fails this test.

So the run file and the route file alone cannot distinguish a lost reset from a half-done one. Nothing in `run.json` records whether the reset began. The engine must record that itself.

Because `run.json` and `pending-route.json` are both data formats, a new marker is a stop trigger: it changes a data format other work reads. That is why this is an ADR and not a commit.

## Options considered

1. **A marker file `route-applying.json` in the run folder**, written under the run lock by `_route_back` just before the feedback record, and deleted after `_apply` has saved `run.json`. `_recover_route` applies `pending-route.json` only when the marker is present. Pros: it does not touch `run.json`, so no existing reader changes; the marker's presence is the exact window of #548. Cons: one more file to keep in step; it needs its own schema file in `factory/schemas/`.
2. **A field in `pending-route.json`**, such as `reset_begun: true`, set before the owner reset. Pros: no new file. Cons: it changes the pending-route schema, which `read_pending_route` validates, so an existing file with no field must be handled; and the owner reset would have to write to the route file mid-reset, which it does not do today.
3. **A `reset_started` field in `run.json`.** Pros: one place for run state. Cons: `run.json` is read by the whole dashboard and by `state.read_run`; adding a field changes every reader's contract and the run schema, and a crash between the reset and the field write is the same problem again.
4. **Keep the route until the reset is finished, and never re-apply it.** Pros: simplest. Cons: this does not fix #548: a lost reset is then lost for good, which is the bug the issue describes.
5. **Ask `git` whether the reset branches still exist.** Rejected: the #414 test deletes the branch and dies before `run.json` is written, so the branch alone cannot say whether the reset was half done or not started.

## Why

Option 1 is the only one that adds a fact without changing a format another reader already uses. Its marker is set in the same step that the reset depends on, so the two crashes leave different files. It also matches the rule that state files get a JSON Schema in `factory/schemas/` and dataclasses that mirror it.

## Consequences

If accepted: `factory/schemas/route-applying.schema.json` is added, with a dataclass that mirrors it. `_route_back` writes the marker before the record write and deletes it after `_apply`. `_recover_route` in `_drive` applies `pending-route.json` only when the marker exists, and deletes both when it does not. The gates-and-rework spec's Errors paragraph changes to name the marker, in the same commit as the fold. Tests: the #548 case re-applies once, the #414 cases rerun nothing they kept, and the human-rework test stays as it is. **Not built by this ADR.** The build is #548.

## Source

Written 2027-01-01 from the design comment on #548 (owner's design read, 2027-01-01) and the failing tests of the WIP branch `plaktoz/fix-route-crash-window`. Decision id: none yet; this is the question for the owner.
