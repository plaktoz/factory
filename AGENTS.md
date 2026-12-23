# Factory

This repo builds a reusable factory for delegated work. It starts with software. A deterministic Python engine turns a request into reviewed work. LLM workers do bounded tasks.

Read [`docs/vision.md`](docs/vision.md) next. It states where this project is going. When no rule settles a choice, use `docs/vision.md` to decide which way to lean.

The spec has one OpenSpec capability per folder under `openspec/specs/`:

- `roadmap-phase-1` is the overview.
- Each module is its own capability.
- `shared-contracts` holds the shared contracts.
- `dependencies` holds the dependency map.

Before you change a module, read the `## Contract` section and the scenarios of its capability. Find what to work on next in `docs/tasks.md`.

`factory/` is the kit. Other repos get a copy of it. Do not reference this repo's `docs/` from any file in `factory/`. The paths `docs/adr` and `docs/research` in `delivery.py` are not references to this repo. They name folders in the target repo. A run puts its deliverables in those folders.

`factory init` creates `.factory/`. Do not commit `.factory/` to this repo.

## Building a module

- When both of these are true, a module is done:
  - Every acceptance criterion in its capability spec has a passing test.
  - Its public functions match the contract signatures.
- If you change a module's behavior, change its capability spec in the same commit.
- Make module dependencies follow [the dependency map](openspec/specs/dependencies/spec.md).
- Do not import `engine.py` or `api.py` from a module. Compose modules only in drivers.
- Test against the fakes: `FakeWorkerAdapter`, `FakeTracker`, `FakePullRequests` and `FakeClock`.
- Add a test for new logic.
- Do not hard-code a secret.
- Write `run.json` and `task.json` only from the process that holds the run's lock.
- Give every state file a JSON Schema in `factory/schemas/`. Make the dataclasses mirror that schema.
- Tick an acceptance criterion only with evidence on the same line. Example: `- [x] AC-2 Export runs async (test: test_export_async, commit 3f9a1c)`.
- If you cannot tick an acceptance criterion, leave it unticked. Write the reason in one line.

## Deciding

- **Decide by default. Keep working.** Stop for the owner only on a **stop trigger**. If a choice does one of these things, it is a stop trigger:
  - It deletes data.
  - It rewrites published history.
  - It adds a dependency or a licence.
  - It spends money.
  - It posts anything public under the owner's name. To file or comment on an issue in this repo is not a stop trigger.
  - It touches secrets, credentials or the sandbox.
  - It changes a data format or shared contract that other work reads.
  - It reopens a `Decisions` row.
  - It changes scope or phase.

  Decide every other choice yourself ([why](openspec/specs/process/spec.md)). Use this order to choose between options:

  1. Follow an existing `Decisions` row.
  2. Follow the spec in `openspec/specs/`.
  3. Take the option that serves the higher principle in [vision section 5](docs/vision.md).
  4. If the options are still tied, take the option that is cheaper to undo.
- **Record a choice in proportion to its cost.**
  - If the choice is a bug fix, a test or record upkeep, record it only in the commit message.
  - If a reversible choice is larger than these, write one line in [`docs/decisions.md`](docs/decisions.md). The adversarial review reads this file. List the same slugs under `## Decided without you` in the pull request body. The owner can then reopen the choice with "undo `<slug>`".
  - If the choice is a stop trigger, write a `proposed` ADR. Add a card for it to the next decision page. Use the `decision-page` skill for the page. Make at most one decision page a day. Put at most five cards on a decision page.
- **Do not wait on an answer.**
  - Ask the owner a question only about a reversible choice. Put the recommended option first.
  - If no answer comes, take the recommended option. Record that choice by the rules above.
  - If a choice is a stop trigger, do not wait in chat for an answer. Write its ADR. Park that piece of work. Continue the work that the stop trigger does not block.
  - Before you park work or file an issue as a question for the owner, check the choice against the stop triggers. If no trigger applies, or one option avoids every trigger, decide it by the order above. Then work on it in the same session. An issue you raise is work you carry on, not a wait.
- **`kiv` means the owner holds the issue.** The owner labels an issue `kiv` when its blocker is on the owner's side. Leave a `kiv` issue out of plans, batches and goals, and leave it as it is. When the owner removes the label, it is open work again.
- **An ADR is a pending question.**
  - Keep only `proposed` ADRs in `docs/adr/`.
  - Name each ADR file `<date>-<slug>.md`.
  - Give each ADR YAML front matter with these fields: `scope` (`global` or `repo`), `repo`, `topic`, `status` and `supersedes`.
  - Set `supersedes` to a list of ADR ids. An ADR id is the file name without `.md`.
  - When the owner accepts an ADR, add its rule as a row (Rule, Why, Not chosen, Id) to a `## Decisions` table:
    - If the rule is about how this repo is built, use the table in `openspec/specs/process/spec.md`.
    - Otherwise, use the table in the capability spec that the rule belongs to.
  - Delete the ADR file in the same commit as its new row.
  - Take Why and Not chosen from the ADR's `Source`. If the ADR file or the file that `Source` names was deleted, read it from git history.
  - If the source gives no reason, write `None recorded: <what the source says>`.
- Change a `Decisions` row only through a `proposed` ADR.
- Leave another author's `proposed` ADR as it is. Write a new ADR instead, with `supersedes` set to the other ADR's id.
- **File what you find. Then keep working.** This rule applies to a defect, a flaky test, or docs that disagree with the code, when you find it outside your brief.
  - Search for an open issue about it. If there is none, file one. Give it the label `bug`, `flaky` or `drift`.
  - In the issue, write what happened, how to reproduce it, and the task in which you found it. Do not put a secret, a token or a machine path in the issue.
  - Then continue your task.
  - If the problem blocks your task and it is inside your file scope, fix it in this pull request. If it is outside your file scope, mark that subtask `[-]` with the issue link in your plan, or name the issue in the task record if the task has no plan. Do the work that it does not block.
  - If you find a bug inside your brief, fix it there. Record it in the commit message.

## Delivering

1. Work in your own worktree. Work only on the one task in your brief. Edit only the files in the task's scope. Do not push to `main`. Every change must reach `main` through a pull request.
2. If a ticket is larger than a chore, put its issue spec in its GitHub issue. Write the issue spec with `.github/ISSUE_TEMPLATE/spec.yml` (Goal, Not included, Contracts, Acceptance). The owner approves the issue spec before you write code. Until the owner approves it, park the task and do work that it does not block.
   - After the owner approves the issue spec, make a plan the first commit of the task: `docs/plans/<branch>.md`, with each `/` in the branch name changed to `-`.
   - Write the goal in one line. Then write one checkbox for each subtask. For each subtask, give its files, `subagent` or `inline: <reason>`, and what it waits on.
   - Run a subtask in a subagent only when all of these are true: its files are not shared with other subtasks, it ends in a state you can check, and it is worth the brief. Give each subagent that writes code its own worktree.
   - Tick a box only with evidence on the same line, as for an acceptance criterion.
   - Delete the plan in the pull request that finishes the task. If the task takes more than one pull request, keep the first plan's name and delete it in the last one.
3. End every commit with an `Agent-Run: <run id>` trailer. If a commit writes or changes a decision, also add a `Decision: <id>` trailer.
4. **Before you hand control back to the owner on changed work, run the `adversarial-review` skill.** Put its verdict in your reply. The merge of `origin/main` in step 5 does not need a new adversarial review. The cost file in step 5 does not need one either. A catch-up pull request, which only merges `origin/main` into an integration branch with no conflict, needs no review and no cost file (process spec, "Integration branch"). In Claude, a Stop hook enforces this step. In Codex, only this rule enforces it.
5. Before the push, merge `origin/main` into the branch. Run `python3 -I scripts/task-record.py write`. It writes one file, the cost file `docs/retro/<branch>.json`. Commit that file. Do not write anything in the cost file by hand.
6. Push the branch. Open its pull request.
   - Write `Closes #<n>` in the pull request body for each issue that the pull request finishes. A pull request into an integration branch writes `Refs #<n>` instead and names no issue in its title, because that merge closes nothing.
   - Write `Refs #<n>` in the pull request body for each issue that the pull request touches but does not finish.
   - If the pull request does not finish an issue, do not name that issue in the title.
   - When a task's issue is closed, the task is done. If a merge into `main` did not close the issue, close it by hand. Say in the task record that you closed it by hand. An item's issue is closed when its batch is closed out.
7. **If the pull request is low risk, merge it yourself.** Run `main`'s copy of the merge gate: `git show origin/main:scripts/docs-check/owner_merge.py | python3 -I - --base origin/main`. With `main`'s copy, an edit on your branch does not change what the merge gate checks.
   - Exit 0 with the line `owner-merge: 0 paths need the owner` means low risk. Turn on auto-merge with `gh pr merge <n> --auto --merge`. Wait for auto-merge with `gh pr checks <n> --watch`. Do step 8 next.
   - Exit 1 means high risk. The merge gate names each owner-only path and the reason for it. Send the pull request to the one open `integration-<date>` branch. Follow the process spec, "Integration branch", for each step. List the batch pull request under what waits on the owner.
   - Exit 2 means the merge gate did not run: git failed to list the paths, or the arguments were wrong. Fix the cause and run the merge gate again. If it exits 2 again, leave auto-merge off and list the pull request under what waits on the owner.
   - Any other result (exit 0 without that line, for example when `git show` failed, or any other exit code): the merge gate did not run. Do as for exit 2.
   - This step is the merge gate. The check on the pull request only signals its result.
   - Put a stop-trigger ADR in a pull request of its own to `main`, never in a batch. This way, it does not hold back other work. Leave auto-merge off for it, and list it under what waits on the owner.
8. **Do not edit `docs/tasks.md` on your branch.** Branches that all edit this file conflict. End the pull request body with a `## Task record` section. Put these items in it:
   - One dated Log entry. Give the task, the decision ids, the evidence and any work left.
   - Each item in `docs/tasks.md` that the pull request finishes or changes, with its new text.
   - Each issue that you closed by hand.

   If auto-merge merged the pull request into `main`, the session that opened it is its merger. For an item in an integration branch, see the process spec, "Integration branch". When the pull request is merged and you are its merger, do these steps:
   - Paste the task record into `docs/tasks.md` through a separate pull request.
   - Move the oldest Log entries to `docs/tasks-archive.md`. Keep only the 12 newest Log entries in `docs/tasks.md`.

## Ending a turn

End a turn only for the owner, for one of these reasons:

- To ask a question.
- To list what waits on the owner.
- To deliver a pull request.

Put a progress update in the next message. Keep working after it. When you leave a session to run for hours, start it in auto mode (`docs/setup/unattended-sessions.md`).

When both of these are true, a stage is complete:

- Its decision commits are merged to `main`.
- Its gate passes.

Before you finish a stage, report these items:

- Each decision id that you wrote.
- Each ticked acceptance criterion, with its evidence.
- Each unticked acceptance criterion, with the reason it is unticked.
