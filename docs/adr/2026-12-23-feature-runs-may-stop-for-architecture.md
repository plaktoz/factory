---
scope: repo
repo: factory
topic: feature-runs-may-stop-for-architecture
status: proposed
supersedes: []  # it amends one row of 2026-12-03-feature-workflow-on-openspec (module 5) and supersedes no ADR as a whole
---

# A feature run whose request is labelled `architecture` asks the owner an architecture choice before it builds

## Decision

May a feature run stop to ask the owner an architecture choice, such as a stack or a datastore, before any code is planned or written, when its request is labelled `architecture`?

Spec #476 asks for this, and the owner approved it on 2026-12-23 (the comment on #476 that ends `decision-sweep: decided 2026-12-23 D4`). That page did not say that this changes the module 5 `Decisions` row `2026-12-03-feature-workflow-on-openspec`. The row lists the feature stages and says "No architecture stage", and only the owner may change a row (AGENTS.md, Deciding). This ADR asks that question alone. How the stop is built belongs to #476, which is built only if the answer is yes.

Recommended: option 1.

## Context

- Module 11 (`openspec/specs/human-stops/spec.md`) says an architecture stage runs "in feature only when a rule fires: an architecture label, a new language, framework, datastore or service, or more than a set number of modules touched". No code checks any of these. The engine never raises an architecture decision: `decisions.request` is called only for `triage`, `approval` and `blocked` (checked 2026-12-22).
- Module 5 (`openspec/specs/workflows-and-plugins/spec.md`) says the same in its body ("No architecture stage"), and so does its row, whose Not chosen cell names an `architecture` stage.
- Delivery has a rule for an approved decision whose stage is `architecture`: `never_auto_if.architecture_decision` turns auto-merge off (`delivery.py`). `delivery.write_adr`, which would commit `docs/adr/<date>-<run id>.md` to the target repo, has no caller outside its tests. Both match the stage id `architecture`, which #476 would have to use.
- `feature.yaml` already has one owner stop before code: the `plan` approval, where the owner approves `tasks.md` before `implement` runs (module 5, "the one approval stop"). `feature-oneshot.yaml` has no stop before the pull request.
- A request's labels are read when its run is created. A GitHub issue that only gains a label keeps its `body_sha`, so it is taken for a duplicate and changes nothing. A markdown request's `labels:` line is part of its hash, so a change there is a changed request, which an active run notes but does not restart (`intake.py`).
- There are two feature files. `feature.yaml` has a `plan` stage, and `feature-oneshot.yaml` (a request that names no runbook) has none.

## Options considered

1. **A feature run, in either file, stops for the owner's choice when its request is labelled `architecture` at creation (recommended).** The answer reaches the first worker that builds: `plan` in `feature`, `implement` in `feature-oneshot`.
   - For: the owner chooses when to be asked (P3). A label is a rule code can check, with no guess (P2). The choice is a separate, structured decision (options, pros, cons), not a line inside a plan.
   - Against: it amends the row, including its "`plan` ... the one approval stop" wording. The workflow format cannot express a stop that depends on a label (a stage has no condition field, and a task's `when` holds for every key but `confidence_below`), so #476 must either add a stage condition to `workflow.schema.json` (a shared format) or add workflow files that triage picks. A labelled `feature` run asks the owner twice before any code: the architecture choice, then the `plan` approval. A label added after the run starts has no effect. A labelled one-shot run no longer "asks the owner nothing until the pull request".
2. **No new stop: a labelled `feature` run's `plan` worker writes the architecture choice as a section of `tasks.md`, which the owner already approves.** `feature-oneshot` never asks.
   - For: no row change in the stage list, and no second question (P3). It uses a stop that exists.
   - Against: the choice is free prose in a plan, not a checked decision with options, and delivery's architecture rule never fires. A labelled one-shot run is not asked. The 2026-12-03 row's "No architecture stage" still holds, but module 11's trigger line must be reworded.
3. **Only `feature` runs stop. `feature-oneshot` never asks.**
   - For: one-shot keeps its promise to ask nothing before the pull request.
   - Against: a labelled one-shot request gets no stop, so the label means two things, and the owner must remember which workflow triage picked.
4. **Keep the row: a feature run never stops for an architecture choice.** Module 11's trigger line is reworded to say so, and #476 is closed.
   - For: no row and no format change. Only module 11's sentence is reworded.
   - Against: no stop is ever a structured choice. In `feature` the owner can still reject a stack at the `plan` approval. In `feature-oneshot` a worker makes it, and the owner sees it only in review.
5. **The full module 11 rule** (the label, or a new language, framework, datastore or service, or a module count).
   - For: it catches a missed label.
   - Against: more to build and to decide. Before code exists, a check can read only the merged OpenSpec change and its runbooks (for example, more than N runbooks, or a runbook for a language with no profile), and the owner must set N. Nothing can show a new datastore or service before `plan` without a model (P2).

## Why

Option 1 meets #476's goal as approved, with the one rule a check can settle, in both feature files. Option 2 is close behind: it costs no new stop, and for `feature` it may serve P3 better. The difference is whether the owner wants a structured choice or a plan section to approve. Option 4 is the only option that keeps the module 5 row as it is. Module 11's trigger sentence is reworded under every option, because today it describes a rule no code checks. Only the owner can weigh these against each other.

## Consequences

- If option 1 or 3 is accepted, the fold adds a new row to module 5's `Decisions` table, with Id `2026-12-23-feature-runs-may-stop-for-architecture`. It amends the 2026-12-03 row in two places: "No architecture stage" becomes "see `2026-12-23-feature-runs-may-stop-for-architecture`", and "the one approval stop" becomes "the one approval stop, except a labelled run's architecture choice (same row)". The fold is part of the owner's acceptance, so it needs no second ADR. That row's Not chosen cell stays as the record of 2026-12-03. The other specs' rows with the 2026-12-03 id do not change. The same commit rewrites module 5's "No architecture stage" paragraph and module 11's trigger sentence to the label rule, both marked **Not built** until #476 lands. Module 11's "build-file gate" promise stays as it is, unbuilt and out of #476's scope. The commit deletes this file.
- If option 2 is accepted, the fold adds the same new row. The 2026-12-03 row stays as written, and module 11's trigger sentence says that feature asks through the `plan` approval. #476 is rewritten to that scope.
- Then #476 is built. Its pull request owns the mechanism (how the stop is raised, its stage id, what happens when no packet is written) and every test and spec line that names the stage lists. Its acceptance criteria already cover a labelled run, an unlabelled run, an answer that resumes the run, and a bad packet that blocks.
- If option 4 is chosen, #476 is closed as not planned, and module 11's trigger sentence says that feature never stops.
- If option 5 is chosen, the fold is option 1's, plus a value of N in the new row. #476 is rewritten to add the runbook and language checks.
- This ADR builds nothing. #476 stays open until it is answered.

## Source

Written on 2026-12-23 by the session that planned the round of 2026-12-23 (`plaktoz/round-2026-12-23`). That round parked #476 when its adversarial review found the row conflict. The owner's spec approval is on #476 (the comment that ends `decision-sweep: decided 2026-12-23 D4`). Three reviews of earlier drafts priced the mechanism options. That detail now goes to #476, so an answer here does not lock in a build design.
