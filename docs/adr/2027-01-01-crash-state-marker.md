---
scope: repo
repo: factory
topic: crash-state-marker
status: proposed
supersedes: []
---

# A marker for a crash between the feedback record and the saved reset

## Decision

Pending. On `main`, `_route_back` clears `pending-route.json` after it writes the feedback record and before `_apply` saves `run.json`. A crash in that gap (#548) leaves the record written, the route gone, and the run still at the failed stage, so the next pass runs the check again and may write a second record. The issue's fix is to keep the route until `_apply` has saved. That fix, tried on a WIP branch, also keeps a route where it must not be applied: a crash inside an owner reset (#414), a blocked run after an expired wait, and a human-rework wait. This ADR asks only: **what records that the route is still owed, so that the engine applies it in the #548 gap and nowhere else?**

Recommended: **option 1, a marker file, with the caveat in that option: its design is not yet shown to match the #548 gap and no other.**

## Context

Facts checked on 2027-01-01 by running the tests in the repo's own test tiers, on `main` and on a WIP branch that re-applies the saved route on any `running` run.

- On `main`, the #548 gap and a crash inside the owner reset look the same on disk: the record is written, the route is already cleared, and the run still names the failed stage. The owner reset can die after it has begun changing tasks, and `run.json` is saved only after it ends. So the state alone cannot tell "the reset has not begun" from "the reset is half done", and that is the fact any marker has to supply.
- The WIP branch that keeps the route until `_apply` has saved fails three existing tests. Two are #414 cases (`test_a_crash_inside_the_owner_reset_converges_on_the_next_run`, `frontend`, `docs` and `branches`), where the run is `running` at the failed stage and the kept tracks rerun (starts `[2, 2, 2]`, expected `[2, 1, 1]`). One is the human-rework wait (`test_a_human_rework_wait_does_not_apply_a_route_left_by_an_earlier_gate_route`), where a gate route is applied before the human answer is read.
- The WIP branch's `_recover_route` also resumes with `_apply` and no `owners`, so an owner-scoped route is widened to every task of the stage. That is a second cause of the #414 failure, separate from the window.
- A blocked run (an expired feedback wait) keeps its route if the engine dies after it saves `blocked`. `factory retry` then sets `running` without clearing the file (`_unblock`), and the next drive applies a route the spec says must be discarded.

So the run file and the route file alone cannot tell the #548 gap from the states above. The engine must record a fact that those states lack. Any such record is a new state file or a new field, which is a data-format change.

Because `run.json` and `pending-route.json` are both data formats, a new marker is a stop trigger: it changes a data format other work reads. That is why this is an ADR and not a commit.

## Options considered

1. **A marker file `route-applying.json` in the run folder**, written under the run lock by `_route_back` after the record, and deleted in the same step as `pending-route.json`. `_recover_route` applies `pending-route.json` only when the marker is present. Pros: it does not touch `run.json`. Cons: one more file to keep in step, and a new schema file in `factory/schemas/`. **Untested:** the marker's window must be shown to match the #548 gap and no other before it is built. The ADR review found that a marker deleted after `_apply` also spans the #414 window, so where it is deleted needs a design of its own, and the build must pass the three failing tests above.
2. **A field in `pending-route.json`**, such as `reset_begun: true`, set before the owner reset. Pros: no new file. Cons: it changes the pending-route schema, which `read_pending_route` validates, so an existing file with no field must be handled; and the owner reset would have to write to the route file mid-reset, which it does not do today.
3. **A `reset_started` field in `run.json`.** Pros: one place for run state. Cons: `run.json` is read by the whole dashboard and by `state.read_run`; adding a field changes every reader's contract and the run schema, and a crash between the reset and the field write is the same problem again.
4. **Keep the route until the reset is finished, and never re-apply it.** Pros: simplest. Cons: this does not fix #548: a lost reset is then lost for good, which is the bug the issue describes.
5. **Ask `git` whether the reset branches still exist.** Rejected: the #414 test deletes the branch and dies before `run.json` is written, so the branch alone cannot say whether the reset was half done or not started.

## Why

Option 1 is the only one that adds a fact without changing a format another reader already uses. It is a recommendation to pursue, not a finished design: no marker lifetime tried so far separates the #548 gap from the #414 reset. A marker deleted after `_apply` is still present after a crash inside `_reset_owners`, so it marks both. A marker deleted before `_apply` begins is gone in the #548 gap, so it marks neither. The open design question is which step can be the last one before the reset begins and the first one after the record is written, and the owner's answer should say whether to pursue a marker at all. It also matches the rule that state files get a JSON Schema in `factory/schemas/` and dataclasses that mirror it.

## Consequences

If the owner accepts option 1: the build (#548) first designs the marker's lifetime and shows, with a test for each of the #548 gap, the #414 owner-reset crash and the blocked-run retry, that it is present only in the #548 gap. Only then are `factory/schemas/route-applying.schema.json` and its dataclass added, and `_route_back` and `_recover_route` changed. The gates-and-rework spec's Errors paragraph changes to name the marker, in the same commit as the fold. The existing tests named above must pass unchanged. If no lifetime passes, the build records that in a new ADR and #548 stays open. **Not built by this ADR.** The build is #548.

## Source

Written 2027-01-01 from the design comment on #548 and the failing tests of the WIP branch `plaktoz/fix-route-crash-window` (an uncommitted working tree; tests run from `factory/engine` with `python -m pytest tests -m unit` and `-m integration`, `git` on the path). An adversarial skeptic on Codex found that the first draft's marker spans the #414 window and that it misstated `main`'s clear order; corrected here. Decision id: none yet; this is the question for the owner.
