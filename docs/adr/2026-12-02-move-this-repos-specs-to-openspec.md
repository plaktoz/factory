---
scope: repo
repo: factory
topic: move-this-repos-specs-to-openspec
status: proposed
supersedes: [2026-11-14-one-file-per-module, 2026-11-21-spec-rules-live-in-agents-md-and-issue-form]
---

# This repo's specs move from docs/design/ to OpenSpec, every module at once

## Decision

The owner decided on 2026-12-02 to move every spec in this repo to OpenSpec now, in one migration, on OpenSpec 2.2.0. The owner chose this over the recommendation, which was to wait until the first live feature run.

This ADR is `proposed` because the decision changes two `Decisions` rows in `docs/process.md`. `2026-11-14-one-file-per-module` says each module has a file in `docs/design/modules/`. `2026-11-21-spec-rules-live-in-agents-md-and-issue-form` says a ticket's spec is its GitHub issue and there is no `specs/` folder, and after the migration a spec change is a folder in `openspec/changes/`. The rule in `docs/process.md` says a row changes only through a `proposed` ADR. The commit that does the migration folds this ADR into the new `process` spec's `## Decisions` table and deletes this file.

What holds after the migration:
- Every spec is `openspec/specs/<capability>/spec.md`. The 16 module files, `shared/18` to `shared/20`, `phase-1.md`, `phase-2.md` and `docs/process.md` become capability specs.
- Each spec keeps a `## Contract` section, a `**Test:**` line in each scenario, a `## Depends on` section, a `## Decisions` table with the same four columns, and front matter for its wave and phase.
- A spec change is a folder in `openspec/changes/<id>/`. The GitHub issue form stays for a ticket's request, and its Goal, Not included, Contracts and Acceptance fields become the change's `proposal.md` and deltas. Whether the issue form is kept or retired is an open point.
- `docs/adr/` keeps the fold rule: a `proposed` ADR is a question, and an accepted one becomes a row in its spec's `## Decisions`.
- Every docs check reads `openspec/specs/` and reports the same totals as before.

## Context

Checked on 2026-12-02 on `main` at `f8f6dea`.

- **Today.** 16 module files in `docs/design/modules/`, and shared, phase and process files. `criteria.py` counts 259 acceptance criteria, 242 ticked and 17 open. 116 `Decisions` rows. 184 `def` and `class` lines in the module files. 14 Mermaid blocks.
- **Readers of `docs/design`.** 21 files name it: `AGENTS.md` in 9 places, 8 scripts (`records.py`, `criteria.py`, `contracts.py`, three in `spec-contracts/`, `task-record.py` and its test), 4 skill files (`decision-page`, and `revise-spec` with its precheck and a calibration note), and 8 other docs.
- **OpenSpec 2.2.0 keeps the extra sections.** `validate --strict` passes a spec with `## Contract`, `## Evidence` and `## Decisions` sections, and a `**Test:**` line in a scenario. `archive` keeps them and puts a new requirement before `## Contract`. A requirement with no scenario fails, and so does a `###` heading under `## Requirements` that is not a requirement. These ten tests gave the same result on 1.6.0 and 2.2.0.
- **Front matter, `## Depends on` and a `## Decisions` table also pass.** On 2026-12-02 a spec with `wave` and `phase` front matter, a `## Depends on` list and a four-column `## Decisions` table passed `validate --strict` on 1.6.0 and 2.2.0. `archive` kept all three and put a new requirement before them.
- **OpenSpec checks only its own grammar.** A missing `**Test:**` line, or a decision with no Why, still passes `validate --strict` (tested on 1.6.0). So this repo's checks stay, pointed at the new paths.
- **A change with no spec delta fails** `validate` on both versions, so a process change becomes a delta to the `process` spec.
- **Item 12 of `docs/tasks.md`** (a full live run) is in "Resume here" and is not ticked done. `AGENTS.md` says new process work needs the owner's request until it is. The owner's answer is that request.

## Options considered

1. **Migrate every module now (chosen by the owner).** For: one spec system across this repo and every target repo, and the factory reads and writes one format. Against: costs a lot to reverse, replaces the way four docs checks find specs, and is done before OpenSpec has run live on any repo.
2. **Keep `docs/design/` and look again after the first live feature run (recommended).** For: follows the rule to build product before process, and judges the format on a real run first. Against: two spec systems for a while.
3. **Trial one spec (live view and steering) now, decide the rest later.** For: shows the format on a real module, small if it fails. Against: the docs checks must read two formats, and it is still new process work before a live run.

## Why

The owner wants one spec format for the factory and its target repos, now. The tests show that OpenSpec 2.2.0 keeps every section this repo's checks need, so nothing is lost if each check moves with the specs.

## Consequences

The migration is its own work, in this order. Each step ends in a state the docs checks verify.

1. Pin and prove: done (2.2.0, ten tests).
2. A converter: one module file to one spec. A criterion it cannot turn into WHEN and THEN goes on a list for a person. A person writes it as a scenario, or keeps it as a `**Rule:**` line under the requirement with its own `**Test:**` line. Either way it counts as one criterion, and it is ticked the same way: a test path on the same line, or a reason it has none.
3. Convert module 12 (live view) first, and check that `validate --strict` passes and the spec reads well.
4. Point `criteria.py`, `records.py`, `contracts.py` and `spec-contracts/` at `openspec/specs/`. They must report the same totals as before the move: 259 criteria, of which 242 are ticked and 17 are open, and 116 decision rows. A criterion still on the person's list at that point is counted as open, so the totals do not match until the list is empty, and step 5 waits for that.
5. Convert the rest in one commit and delete `docs/design/` in the same commit.
6. Update the 21 readers in that commit, including `AGENTS.md` and `revise-spec`.
7. The first commit after the move is the baseline. Every later spec change goes through `openspec/changes/`.

Not built by this ADR. Open points: where `shared/21-decisions-and-sources.md` and `shared/appendix-a-operator-walkthrough.md` go, and how many criteria convert to scenarios without a person (a rough count on 2026-12-01 found 43 of 259 that mention a condition). Every open branch that edits `docs/design/` must land or rebase before step 5. The `.claude/skills/` links need symlinks, which waits for Windows in phase 2.

The plan in full is section 5H of `docs/proposals/feature-openspec.md`.

## Source

Written on 2026-12-02 by a session, from the owner's answer on the decision page "Feature workflow on OpenSpec: the five open items", decision D5, option `migrate-all` (not the recommendation). The plan and counts come from a migration draft of 2026-12-01 that was never committed, re-counted on 2026-12-02 against `main` at `f8f6dea`. The page is `.scratch/feature-openspec-open.json`.
