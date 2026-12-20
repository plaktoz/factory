---
scope: repo
repo: factory
topic: exit-2-stays-on-main
status: proposed
supersedes: []
---

# A pull request whose merge gate keeps exiting 2 waits on `main`, not on the integration branch

## Decision

When `owner_merge.py` exits 2 again after a fix and a re-run, or gives any other result that means the gate did not run, the session leaves auto-merge off and lists the pull request under what waits on the owner, on `main`. Only exit 1 sends a pull request to the integration branch.

This ADR is `proposed` because it changes the rule in row `2026-12-20-agents-md-review D2 integration-branch` of `openspec/specs/process/spec.md`, which today says "A pull request that `owner_merge.py` flags (exit 1, or exit 2 that persists after a fix and a re-run) is high risk and goes to the one open `integration-<date>` branch".

What the row would say after acceptance:
- Rule: "A pull request that `owner_merge.py` flags (exit 1) is high risk and goes to the one open `integration-<date>` branch. Exit 2 that persists after a fix and a re-run waits for the owner on `main` with auto-merge off." The rest of the Rule cell stays.
- The Why and Not chosen cells stay. Not chosen adds: "Exit 2 to the integration branch (the CI step exits 2 as well there, so the item never merges and nobody watches it)."
- Row `2026-12-19-github-enforces-owner-only-merges`: "leaves auto-merge off on any non-zero exit" becomes "leaves auto-merge off on any non-zero exit for a pull request into `main`; on exit 1 it moves the pull request to the integration branch (row `2026-12-20-agents-md-review D2`)". Row `2026-12-19-unattended-sessions D4`: "`docs-checks` reruns the base branch's copy while auto-merge is on" adds "(for an `integration-*` base, `main`'s copy whatever the auto-merge state)". Today only the "Integration branch" section says the route replaces their waiting clause; the fourth and fifth reviews of #364 asked for the rows themselves to say so.
- `AGENTS.md` step 7: the exit 2 bullet says "If it exits 2 again, leave auto-merge off and list the pull request under what waits on the owner" instead of "do as for exit 1".

## Context

Issue #364 put the integration route in force. Its CI step checks a pull request into `integration-*` with `main`'s copy of `owner_merge.py --item`. The adversarial review of that change (skeptic, finding 2) traced exit 2 through the route:

- If git still cannot list the paths in CI, `--item` exits 2, so the required `docs-checks` check is red.
- If git can list them in CI and none is flagged, `--item` exits 1, because a low-risk pull request goes to `main`.

Either way the item sits on the integration branch with auto-merge on and a red check. `AGENTS.md` step 7 lists only the batch pull request under what waits on the owner, so nobody sees the stuck item. Before the route, exit 2 that persisted meant "do as for exit 1", which was "leave auto-merge off and wait for the owner", and that worked.

## Options considered

1. **Exit 2 waits on `main` (recommended).** For: the gate did not run, so nothing says the pull request is high risk, and the owner sees it directly. It is the rule that held before the route. Against: one more pull request the owner merges by hand, outside the batch. Exit 2 that persists has not happened in a recorded run.
2. **Keep exit 2 on the integration branch.** For: no rule change. Against: the item can never pass CI there, as traced above.

## Source

The adversarial review of branch `plaktoz/integration-route-in-force` (issue #364), skeptic finding 2, 2026-12-20. The rule it would change is row `2026-12-20-agents-md-review D2 integration-branch`.
