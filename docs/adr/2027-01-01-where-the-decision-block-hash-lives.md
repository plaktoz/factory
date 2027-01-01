---
scope: repo
repo: factory
topic: where-the-decision-block-hash-lives
status: proposed
supersedes: []
---

# Where the hash over an architecture decision block lives

## Decision

Pending. The owner decided on 2026-12-31 (decision-sweep D4, `hash-decision-block`) that the architecture decision file carries a hash over its decision block (`choices`, `questions`, `notes`, `by`), so an edited note no longer reaches the builders. The `Decisions` row in `openspec/specs/human-stops/spec.md` says "the hash's place in the file and the schema change are not decided here". This ADR asks only that: **where does the hash live?**

Recommended: **option 1, a new key `block_sha` inside `decision`** in `factory/schemas/decision.schema.json`.

## Context

Facts checked on 2027-01-01 by running the engine's own validator (`factory_engine.validate.validate(obj, "decision")`) on a valid decision file:

- The control, a valid approved file, passes.
- A new key inside `decision` (`block_sha`), a new top-level key (`decision_sha`) and a new key inside `packet` are each rejected with "Additional properties are not allowed". The schema sets `additionalProperties: false` at all three levels, and the packet's own schema (`packet.schema.json`) is a separate file.
- A hash written into the `notes` text is accepted, because `notes` is a free string. It would then sit inside the text it is meant to protect.

So every honest place is a change to `factory/schemas/`, which `AGENTS.md` lists as a stop trigger (it changes a data format that other work reads). Readers of the file, from `grep`: `decisions.py` (about a dozen places, all by key name), `engine.py` line 378, `page.py` line 154, `summary.py` line 71, and the launcher's `server/views.py` line 167. By reading those lines, none iterates over the keys of `decision`, so a new key would be ignored by every reader except the validator. This was read from the code and not run: the build's tests must show it.

`decisions.record` (line 343) builds the whole `decision` dict in one place, so the hash is computed there. `chosen_lines` (line 487) is where it is checked. `packet.sha` already covers the packet (`hash_packet`, line 51).

## Options considered

1. **`decision.block_sha`** (recommended). One new optional string key in the `decision` object. Pros: the hash sits beside what it covers, and a hand edit of the block that leaves it stale is visible in one object. Cons: the schema changes, and a file written before this rule has no key, so `chosen_lines` gives it no builder lines (the row already says so).
2. **A top-level `decision_sha` beside `packet` and `decision`.** Pros: the block can be hashed whole without the hash being inside it. Cons: the same schema change, at a level other files treat as exactly `packet` and `decision`, and it separates the hash from its block.
3. **`packet.block_sha`.** Pros: it rides next to `packet.sha`. Cons: `packet` is the skill's artifact with its own schema file, and the decision block is not part of the packet, so the hash would live in the wrong object and a second schema changes.
4. **Keep the hash out of the file**: write it to the run's event log (`decision_recorded` carries it) and have `chosen_lines` read the log. Pros: no schema change. Cons: `chosen_lines` takes a parsed file today (`doc`), not a run, so its signature changes for every caller, and a file copied between runs loses its check. This was not chosen by the owner's row, which says the hash is "written when the answer is recorded" in the file.
5. **A hash inside `notes`.** Rejected: it lives under the text it protects, and the page renders `notes` back into a textarea (`page.py` line 167).

## Why

Option 1 is the smallest change that keeps the row's words ("the architecture decision file carries a hash") true, and it needs one optional key and one line in `record`.

## Consequences

If accepted: `decision.schema.json` gains an optional `block_sha` string. `decisions.record` writes it. `chosen_lines` checks it and logs `decision_invalidated`. The `human-stops` row changes from "not decided here" to naming the key, in the same commit as the ADR's fold. Tests: a file with an edited `notes` or `by` gives the builders nothing, and a file with no `block_sha` gives nothing. **Not built by this ADR.** The build is #518.

## Source

Written 2027-01-01 by a plan-round session for #518, after the whole-round review of round `plaktoz/round-2027-01-01` found that the row leaves the schema change open. Decision id: the owner's card D4 of the 2026-12-31 decision-sweep page; the page is not kept.
