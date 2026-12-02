---
scope: repo
repo: factory
topic: feature-workflow-on-openspec
status: proposed
supersedes: [2026-11-24-the-feature-workflow-stage-list]
---

# The feature workflow starts from an OpenSpec change and plans in tracks

## Decision

A feature run starts from an OpenSpec change that the owner wrote and merged, and not from a request that a `propose` worker turns into a plan. The factory validates the change, plans tasks from it, builds one task per approved track, tests each track and then the whole feature, reviews and security-checks the result, and archives the change into `openspec/specs/` in the same branch.

What holds after this ADR is accepted:

- **The stages.** `spec` (a command task: `openspec validate --strict`), `plan` (a worker writes `tasks.md`; the owner approves it), `implement` (one task per track), `verify`, `review` (standards, spec and a doubt agent), `security` (required, not skippable) and `archive` (a command task: `openspec archive`). `propose` leaves `feature.yaml` and stays in `bug-fix.yaml`.
- **One approval stop,** on `tasks.md` at the end of `plan`. The spec gets its own approval through its pull request, before any run.
- **The engine is the orchestrator.** The `plan` worker proposes tracks, the owner approves them, and the engine builds one task per track from a runbook. No model decides what runs after the approval (vision P2).
- **A runbook is a named task template** in `factory/runbooks/<name>.yaml`, with a repo override in `.factory/config/runbooks/`. It names a role (`contract`, `backend`, `frontend`), not a language. The language comes from the files the track changes, through the existing profile and practice-pack layers.
- **A problem goes back only to the track that owns it** (the router, `route: owning-tracks`). A problem in a spec file, or in a file no track's scope covers, blocks the run for the owner.
- **Gates at an approval stage run before the stop** (E1), so the owner sees only a plan that already passed its checks.
- **A request names its change and its runbooks** (`change:` and `runbooks:`). A request that names no runbook is one-shot: it takes a second workflow file, `feature-oneshot.yaml`, with no `plan` stage and no approval stop.
- **OpenSpec 2.2.0 is the pinned CLI.** The owner installs it, `factory doctor` checks it, and the factory never installs it. Its seven shipped skills are committed from `openspec init --tools claude --scope project`, and the rules that teach them this repo's format sit in `openspec/config.yaml`.
- **Scope.** Feature only, first. `bug-fix`, `chore` and `_triage` keep their behavior.

The owner decided each of these over eighteen rounds, recorded in section 3 of `docs/proposals/feature-openspec.md`. This ADR is `proposed` because it reopens a `Decisions` row (`2026-11-24-the-feature-workflow-stage-list`), changes a shared contract and adds a dependency. All three are stop triggers (`AGENTS.md`).

## Context

Checked on 2026-12-03 on `main` at `c4d2b98`.

- **The row this supersedes.** Module 5 says the feature workflow has four stages: `propose` (a human approves the plan), `implement`, `verify` and `review`, with no architecture stage. The shipped `factory/workflows/feature.yaml` has those four stages. Two tests assert the shape and fail by design under this ADR: `test_feature_matches_the_owner_decided_shape` and `test_feature_has_no_architecture_stage` (`factory/engine/tests/workflow/test_workflow.py`).
- **Problem 1: the plan is hard to read.** The owner reads `plan.json` only in the decision file. The approval packet is fixed template text (`decisions.py:89`) and `page.py` renders only the packet.
- **Problem 2: no later worker gets the approved plan.** The prompt builder has no section for earlier artifacts (`prompt.py:92`), and the sandbox blocks reads of the factory home, where `plan.json` lives. So `implement` works from the request body.
- **Problem 3: a vague request produces guesses.** The `propose` worker cannot ask. No gate marks which parts are guesses, and the stage has no schema gate, because `approval: human` skips gates (`engine.py:600-607`).
- **OpenSpec 2.2.0 holds up.** The ten pin tests give the same result on 1.6.0 and 2.2.0, and `RENAMED` works on both (section 11 of the proposal, run 2026-12-02). OpenSpec checks only its own grammar, so a scenario with no `**Test:**` line still passes `validate --strict`. This repo's checks therefore stay, and `review-spec` covers the rest (Q27).
- **One 2.2.0 difference.** `openspec init` defaults to a global scope and writes into `~/.agents/skills/`. It must always run with `--scope project` (Q48). A first test run without the flag wrote seven skills and seven lock entries into the home folder, and was undone by hand.
- **Section 5H of the proposal** moves this repo's own specs to OpenSpec. That has its own ADR, `2026-12-02-move-this-repos-specs-to-openspec`. The two ADRs do not block each other, except that both use the 2.2.0 pin and the skills of Q48.

## Options considered

1. **Plan from an OpenSpec change, in tracks (chosen by the owner).** For: the plan is grounded in a spec the owner already approved, `implement` reads it from the repo, the gates catch a plan that covers no scenario, and tracks run in parallel with their own scope and tests. Against: the owner writes a spec file for each feature, which spends the owner's attention (vision P3). It adds a Node dependency, new engine work (E1, E8 to E17) and a stop trigger for each piece.
2. **Keep `propose` and add a schema gate and a prompt section for the plan.** For: a small change that fixes problems 2 and 3 with no new dependency. Against: the plan is still a JSON file the owner reads in a decision file, a vague request still gets guesses, and there is no spec to check the code against.
3. **Only pass `plan.json` into the `implement` prompt.** For: the smallest change, and it fixes problem 2. Against: it fixes nothing else, and a worker can still not read the plan it was approved against in a readable form.

## Why

The owner wants a feature to start from a settled spec, so the owner's approval lands once, on a document a person can read, and each later worker reads the same document from the repo. The tests show OpenSpec 2.2.0 validates and archives what this repo needs. The engine already has parallel tasks with a scope each, `needs` ordering and `tasks_from`, so the track layout itself is mostly existing parts. What is new is large: the router, a gate and a retry on one task, runbooks, and gates at an approval stage touch ten modules (the build list below), and each piece is its own stop trigger.

Option 2 would fix problems 2 and 3 for far less work. It loses because the owner would still approve a JSON plan read in a decision file, a vague request would still reach the `propose` worker, and no spec would exist to check the code against. The owner judged those worth the extra work. The cost is real: it spends the owner's attention on a spec file for each feature, and the first live feature run has not happened. The owner accepted both.

## Consequences

**Rows this adds.** When the owner accepts this ADR, its rule folds into the `Decisions` tables of the modules named below, and this file is deleted in the same commit. The answers it carries are Q3 to Q10, Q11, Q14 to Q31, Q33 to Q40, Q42, Q47 to Q50 and G1 to G8 in the proposal. Q41, Q43 and Q46 belong to the migration ADR.

**What it builds.** Each row below changes a module file in the same commit as its code, and each is a stop trigger.

| Module | Change | Source |
| --- | --- | --- |
| 5 (workflows) | New `feature.yaml` and `feature-oneshot.yaml`. A `runbook` file type with `extends`. A `tasks_from: tracks` source that refuses a plan with no track (`plan.no_tracks`). The `plan` gate also needs a task for each `REMOVED` requirement. | E7, E8, E9, Q34, Q49 |
| 5, 8, 18 | The router: a `route` field on a failure edge, a task-level reset, `classname` kept in the test report and a test-file rule in each language profile, and an optional `findings` list in `feedback.schema.json`. | G1 to G8, E14 to E17 |
| 6 (engine core) | An approval stage joins its tasks and runs its gates before it stops. A gate on a task, and a retry for one task. The engine ticks `tasks.md`. | E1, E11 to E13 |
| 4 (intake) and 18 (contracts) | Two request fields, `change` and `runbooks`. A request that names no runbook is one-shot. | E3, Q8, Q28 |
| 8 (gates) | A gate runs the base branch's copy of the check script and test config. `implement` cannot edit the specs or the checks that judge it. | Q30, E5 |
| 10 (skills) | New skills `plan`, `doubt` and `review-security`. `review-spec` checks the deltas, scenario coverage and a dependency change with no named decision. A track gets only the practice packs its scope matches. The `review.md` bug is fixed on the way. | E7, Q27, Q36, Q40 |
| 11 (human stops) | The approval page shows the change's files. | E2 |
| 13 (delivery) | `openspec archive` runs in the branch. The pull request carries code, tasks and specs. | E6 |
| 17A (toolchains) | A track's test command comes from the profile of its files, with a repo override. A profile may name a `root` folder (already a row in module 17A, with the build to do). | Q33, Q35, Q50 |
| 3 (kit) | OpenSpec 2.2.0 pinned in config. `factory doctor` checks the CLI and its version, refuses an `openspec/` folder with no skills, and refuses a `feature` workflow with no `review-security` task before `archive`. | Q7, Q9, Q48 |
| Runbooks | Three shipped files: `contract`, `backend`, `frontend`. Language-neutral, with safe default scopes. | Q17, Q21 |

**Order of work.** The ADR first (Q29: feature, then document, then deck). Then E1, E11 and E12, because the track gate needs all three and E1 alone is testable with the shipped `bug-fix` unchanged. Then the request fields and the `spec` stage. Then runbooks and `tasks_from: tracks`. Then `plan`, `archive` and the new `review-spec` checks. Last, a live feature run on a pilot repo.

**What changes with it.** Module 5's `Decisions` row and its feature section, and the two tests named above. Module 5's acceptance criteria for the feature workflow, which are ticked against the old shape and need new evidence. `docs/design/phase-1.md` (the pilot line and the feature row). `docs/decisions.md`, for any line that records the old feature choice.

**Not built by this ADR.**
- The document and deck workflows. Each needs its own ADR, a gate and a sink first (section 5C).
- The architecture stage, which stays out as decided on 2026-11-24. `delivery.write_adr` stays unwired, because wiring it needs that stage.
- A stricter bar for the `security` gate. `no-blocking-findings` lets a low finding pass, and a stricter bar needs its own check name.
- Moving this repo's own specs to OpenSpec, which is the migration ADR.

**Risks the owner accepted.**
- The Node floor rises from 22.12 (`srt`, the sandbox runner) to 22.20, which OpenSpec 2.2.0 needs. A machine on an older Node cannot run a feature.
- Feature has no live proof yet. The pilot is a chore, and feature work stays out of the pilot until the new workflow lands (`phase-1.md:59`).
- A one-shot request gets no plan review. Naming runbooks is how the owner asks for one (Q28).
- A wrong route sends a problem to a track that cannot fix it. The track loops to its limit and the run then blocks for the owner. The router has not run on the engine, and a join conflict after a partial rerun (G8) is not tested.
- Two open changes to one capability conflict at the GitHub merge on `openspec/specs/<cap>/spec.md`. That is not tested.
- A rule in `openspec/config.yaml` that holds a colon and a space must be quoted. OpenSpec otherwise drops every rule of that artifact without failing.

## Source

Written on 2026-12-03 by a session, from `docs/proposals/feature-openspec.md` (sections 3, 4B, 5A to 5H, 6 and 11), where the owner answered the questions over rounds 1 to 18 between 2026-11-30 and 2026-12-03. The proposal holds the evidence, the tested results on OpenSpec 1.6.0 and 2.2.0, and the engine facts with their file and line references. The proposal stays in place while other files link to it. Whoever folds this ADR decides whether to delete it then. The superseded row is in `docs/design/modules/05-workflows-and-plugins.md`, in the `Decisions` table, id `2026-11-24-the-feature-workflow-stage-list`.
