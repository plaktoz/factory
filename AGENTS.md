# Factory

A reusable factory for delegated work, software first: a deterministic Python engine that turns a request into reviewed work, with LLM workers doing bounded tasks. Read [`docs/vision.md`](docs/vision.md) next: it says where this is going and which way to lean when no rule settles a choice. The spec is one OpenSpec capability per folder under `openspec/specs/`: `roadmap-phase-1` is the overview, each module is its own capability, and `shared-contracts` and `dependencies` hold the shared contracts and the dependency map. Read a capability's `## Contract` and scenarios before you touch its module. What to work on next is in `docs/tasks.md`.

`factory/` is the kit that gets copied into other repos, so nothing in it may reference this repo's `docs/`. The paths `docs/adr` and `docs/research` in `delivery.py` are not references: they name folders in the target repo where a run's deliverables go. `.factory/` is created by `factory init` and is not committed here.

## Building a module

- A module is done when every acceptance criterion in its spec has a passing test and its public functions match the contract signatures. Change the spec in the same commit as the code that changes its behavior.
- Module dependencies follow [the dependency map](openspec/specs/dependencies/spec.md). No module imports `engine.py` or `api.py`; only drivers compose modules. Test against the fakes (`FakeWorkerAdapter`, `FakeTracker`, `FakePullRequests`, `FakeClock`).
- Add a test for new logic. Never hard-code a secret.
- Only the process holding a run's lock writes `run.json` and `task.json`.
- Every state file has a JSON Schema in `factory/schemas/`, and the dataclasses mirror it.
- Tick an acceptance criterion only with evidence on the same line, for example `- [x] AC-2 Export runs async (test: test_export_async, commit 3f9a1c)`. If you cannot tick it, leave it unticked and say why in one line.

## Deciding

- **Decide by default.** Take the recommended option and keep working. Stop for the owner only on a **stop trigger**: the choice reopens a row in a `Decisions` table; changes scope or phase; costs a lot to reverse (a public post under the owner's name, a data format or shared contract other work reads, a new dependency); or has no option that is clearly better ([why](openspec/specs/process/spec.md)).
- **Record a choice at its cost.** A bug fix, a test or record upkeep: the commit message only. A reversible choice: one line in [`docs/decisions.md`](docs/decisions.md). A stop trigger: a `proposed` ADR and a card on the next decision page (the `decision-page` skill: at most one page a day, at most five cards). Keep working on what the open ADRs do not block.
- **An ADR is a pending question.** `docs/adr/` holds only `proposed` ADRs, named `<date>-<slug>.md`, with YAML front matter `scope` (`global` or `repo`), `repo`, `topic`, `status` and `supersedes` (a list of ADR ids; an id is the file name without `.md`). When the owner accepts one, the same commit adds its rule as a row (Rule, Why, Not chosen, Id) to the `## Decisions` table of the capability spec it belongs to, or of `openspec/specs/process/spec.md` for how this repo is built, and deletes the ADR file. Take Why and Not chosen from the ADR's `Source`, from git history if that file was deleted; if the source gives no reason, write `None recorded: <what the source says>`.
- Change a `Decisions` row only through a `proposed` ADR. Leave another author's `proposed` ADR as it is: write a new one with `supersedes` set to its id.

## Delivering

1. Work in your own worktree, on the one task in your brief, and edit only the files in its scope. Leave `main` alone; whoever integrates merges ([approval](docs/approvals.md)).
2. A ticket larger than a chore has its spec in its GitHub issue, written with `.github/ISSUE_TEMPLATE/spec.yml` (Goal, Not included, Contracts, Acceptance). Get the spec approved before you write code.
3. Every commit ends with an `Agent-Run: <run id>` trailer, plus `Decision: <id>` when it writes or changes a decision.
4. **Before you hand control back to the owner on changed work, run the `adversarial-review` skill** and put its verdict in your reply. The merge of `origin/main` and the cost file in step 5 do not need a new review. In Claude a Stop hook enforces this; in Codex it is this rule.
5. Before the push, merge `origin/main` into the branch, then run `python3 -I scripts/task-record.py write` and commit the one file it writes, `docs/retro/<branch>.json`. Write nothing in that file by hand.
6. Push the branch and open its pull request. Its body names each issue it finishes with `Closes #<n>` (an issue it only touches: `Refs #<n>`), and the title names an issue only when the pull request finishes it. A task is done when its issue is closed: if the merge did not close it, close it by hand and say so in the task record.
7. **Do not edit `docs/tasks.md`**: branches that all edit it conflict. End the pull request body with `## Task record`: one dated Log line (the task, decision ids, evidence, anything left), the items it finishes or changes with their new text, and any issue closed by hand. The merger pastes it into `docs/tasks.md` and moves the oldest Log entries to `docs/tasks-archive.md` to keep 12.

End a turn only for the owner: to ask a question, to list what waits on them, or to deliver a pull request. A progress update goes in the next message, and you keep working.

A stage is complete when its decision commits are merged to `main` and its gate passes. Before you finish one, report each decision id you wrote, and each criterion with its evidence or its reason for being unticked.
