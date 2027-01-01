---
name: plan-round
description: Collect every open GitHub issue and internal task that a session can start now, group them into lanes that touch disjoint files so they run in parallel, write the round plan, and hand the owner a /goal line that works round after round to merge until no ready work is left. Use when the owner asks to plan or batch the open work, pick up everything that is ready, run the backlog in parallel, or resume a round that is not merged.
---

A **round** is every ready item, split into **lanes**. A lane is a set of items that share a file, so they run in order. Lanes share no file, so they run at the same time, each in its own worktree. A lane's file list is its **claim**: the proof that parallel is safe. Work that is not ready belongs to someone else: `kiv` to the owner, a decision to `decision-sweep`, a blocker to whatever blocks it.

A round is one task with one plan, one branch, one review and one pull request (decision `a-round-is-one-task`). The plan is a map, not a spec. How to build each item is in its issue. Plan time is spent on getting the claims right.

## Steps

1. **Resume or collect.** Run `git fetch -q --prune origin`, then run the `close-batch` skill's list (`python3 -I scripts/close-batch.py`, which only reads). If it lists an issue, follow that skill now and close each one by hand after reading its comment, so a finished issue never shows as `ready`. Then `mkdir -p .scratch/plan-round`. With `--prune`, a deleted round branch claims nothing. From the repo root run `python3 -I scripts/open-work.py collect --json > .scratch/plan-round/items.json`, then run it without `--json` to print the table.
   - A `skip` row that says `in flight: round branch <b> plans it` names an open round. Its items are claimed, and the other ready items are free for a new round. When the owner asked to pick up or resume the open work, resume the oldest open round first. Check out `<b>` and hold its plan to steps 5 and 6: if a box breaks the shape in step 5 or the plan has no review, fix that and push before step 7. Then go to step 7 with that plan, and say in the hand-over which round you resumed.
   - A `skip` row that says `delivered it; it waits on that round's merge` names a round whose pull request is open or sits in an integration batch. Leave it alone.
   - If a `ready` reason names an open pull request, that pull request changes the item's files. Put the item last in its lane, or leave it out.

   Done when the table prints and you know which round you resume, if any.
2. **Judge the `judge` rows.** Each row is a `docs/tasks.md` item or a plan box written in prose. Read it, then set its `bucket` in `items.json` to `ready`, `decision`, `blocked` or `skip`. Give a one-line `reason` that quotes what it waits on.
   - Use `blocked` for an item that needs the owner, a live machine, a login or days of daily runs.
   - Use `decision` for an item whose remaining work is only a decision.
   - Use `skip` for an item that a box of an unmerged round's plan already covers. The collector claims only issue numbers, so check each `docs/tasks.md` row against those plans yourself.

   Done when no row is `judge`.
3. **Claim each ready item's files.** The script's `files` are a first draft: the paths the issue names in backticks. Read the issue and its comments (`gh issue view <n> --comments`). For an approved spec, the owner's approval comment and any decision-sweep block can change the spec, so read them. Then grep for the code the issue describes and open it. List every file the fix will edit:
   - the code and its tests;
   - the capability spec in `openspec/specs/` that changes with it (`AGENTS.md`, Building a module);
   - each skill or doc the issue names.

   Leave out the **shared records** that most lanes write: `docs/decisions.md`, `docs/tasks.md`, the `integration_tests.txt`, `slow_tests.txt` and `flaky_under_load.txt` lists, and `docs/retro/`. A lane hands back its lines for these files, and the merge box writes them. If you claim them, every lane collapses into one.

   While you read, check the fix against the stop triggers in `AGENTS.md` (Deciding). If the only fix adds a dependency, changes a file in `factory/schemas/` that the owner has not approved, or reopens a `Decisions` row, the item is a `decision`, not lane work. Park it as step 8 says for an item that needs the owner, so the collector also sees it as a `decision`.

   Done when each ready item's `files` lists only paths you opened, and no ready item hits a stop trigger that the owner has not cleared.
4. **Make the lanes.** Run `python3 -I scripts/open-work.py lanes .scratch/plan-round/items.json`. Items that share a file, directly or through another item, land in one lane.
   - Exit 1 names each ready item that has no files. Go back to step 3 for it: an item with no files cannot be shown to share none.
   - Then predict the round's merge route. Run `python3 -I scripts/docs-check/owner_merge.py --paths <every claimed file>`. Exit 1 means the round's pull request goes to the integration branch. The output names the paths that send it there.

   Done when `lanes` exits 0 and you know the route.
5. **Write the plan** as `docs/plans/plaktoz-round-<date>.md` on a new branch `plaktoz/round-<date>`, cut from `origin/main` (`git switch -c plaktoz/round-<date> origin/main`), never from the previous round's branch. Use `<date>` from `date +%F`. If `git ls-remote --heads origin plaktoz/round-<date>` prints a line, a round of that name exists, so add `-b`, `-c` and so on to the date. The collector parses the plan, so keep this exact shape:

   ```
   Goal: <one line: the items, the lane count, the route>.

   - [ ] A1 (#475): <one sentence of what is built>. Files: `a.py`, `tests/test_a.py`, `x` spec. subagent (lane A). Waits on: nothing.
   - [ ] A2 (#474): <...>. Files: <...>. subagent (lane A). Waits on: A1 (shares `workflow.py`).
   - [ ] B (#452): <...>. Files: <...>. subagent (lane B). Waits on: nothing.
   - [ ] Merge the lanes, write the handed-back records, run the suites, one adversarial review, deliver. inline: it joins the lanes. Waits on: A2, B.

   Left out: <each item with its bucket and reason>.
   ```

   - Put the issue number before the box's first colon. The collector reads that number to keep this round's items out of the next round, and it reads `Waits on:` to block a box.
   - Keep each box under about 600 characters. If an item needs more detail, the detail is missing from its issue. Add it to the issue as a comment and link the comment.
   - `docs/plans/plaktoz-round-2.md` in git history is a finished example (`git show c98e875:docs/plans/plaktoz-round-2.md`).

   Commit the plan alone, with the `Agent-Run:` trailer, and push the branch. A pushed round branch is what claims its items. Done when the plan is pushed and each box names its lane.
6. **Review the plan once.** The Stop hook asks for an adversarial review before you hand over. Run it once. Apply each finding that changes a claim, a bucket, a stop trigger or a wait. A finding about how to build an item is a line for that lane's brief, not a change to the plan. This is the plan's only review: the round's final review covers what the lanes build. Done when the claim findings are fixed and pushed, and the other findings are written down for the briefs.
7. **Hand over.** `/goal` is a command that only the owner types. Print it ready to paste, under 4000 characters, with a condition that a check can judge:

   ```
   /goal Work the open work round by round with the plan-round skill, steps 8 and 9, starting with the round in docs/plans/plaktoz-round-<date>.md on branch plaktoz/round-<date>: at most two lane subagents at a time, each in its own worktree, items in a lane in order. Each round ends with every box ticked with evidence or parked [-] with its issue, and its PR carrying the adversarial review verdict and routed per AGENTS.md step 7. Done when steps 1 to 4 leave no ready item, or a round ends with no item built; then report what waits on the owner. Skip kiv issues; park any item that hits a stop trigger, label it question, and keep going.
   ```

   Under the line, print one line per lane (lane, items, files), the predicted route from step 4, and every item left out with its bucket and reason. Done when the owner has all four in one message.
8. **Work the round** (under `/goal`). Run at most two lane subagents at a time (decision `two-agents-three-workers`). The cap counts every agent on the machine, so when `pgrep -fl pytest` shows another session's suite, run one lane at a time. Start the longest lane first, and start the next lane when one returns. Give each subagent a brief that holds:
   - the plan boxes of its lane, the issue numbers, and the review lines from step 6;
   - its claim: it edits only those files. If it needs another file, it stops that box, names the file and returns;
   - its tests: the affected test files with `-n 3`. In the engine and launcher suites, run them with `FACTORY_TIER_RECORD=<file>` so that a test that starts a process is recorded, not failed (`factory/engine/tests/tiers.py`). The `scripts` suite has no tier guard, so a lane there hands back no record file;
   - what it hands back: its branch, its commit hashes, the green test command, the tier-record file, each `docs/decisions.md` line, and each renamed or deleted test that a marker list names.

   When a lane returns, merge its branch into the round branch. Tick its boxes with the evidence it returned, and push the round branch. A session that resumes the round reads only what is pushed. If a subagent needs a file outside its claim, move the item to the lane that owns the file, or run it after that lane. If an item turns out to need the owner, park it as `[-]` with its issue, comment on the issue with what the owner must decide, and add the `question` label (`gh issue edit <n> --add-label question`). If the choice is a stop trigger, also write its `proposed` ADR in a pull request of its own to `main`, as `AGENTS.md` (Deciding) says. The label puts it in the `decision` bucket, so the next round does not plan it again, and `decision-sweep` removes the label when the owner decides.

   The merge box then adds the recorded tests to `integration_tests.txt` and writes the decision lines. It runs the engine, launcher and scripts suites and each `test_*.py` under `.claude/skills` and `.claude/hooks`, runs the adversarial review on the round's whole diff, and delivers as `AGENTS.md` (Delivering) says. In the same pull request, it deletes the plan. Done when every box is ticked with evidence or parked `[-]`, and the round's pull request is merged into `main`, merged into the integration branch, or listed as waiting on the owner (exit 2 twice, or a conflict or red check that a fix cannot clear). A round in any of these states is unmerged into `main`, so the round branch still claims its items.
9. **Close out, then continue** (under `/goal`).
   - **Close out the round.** If it merged into `main`, check that each issue its boxes finish is closed (`gh issue view <n> --json state`). Close any that the merge did not close, and say so in the task record. Then paste the task record into `docs/tasks.md` through a separate pull request, as `AGENTS.md` (Delivering, step 8) says for the merger. If the round went to the integration branch, its issues stay open until the owner merges the batch: list the batch pull request under what waits on the owner.
   - **Look for more.** Wait for the task-record pull request to merge (`gh pr checks <n> --watch`), so the next paste does not conflict with it. Then run `git fetch -q --prune origin` and `git switch --detach origin/main`, so the collector reads `main`'s `docs/tasks.md`, and go back to step 1. The round you just delivered still claims its items until `main` merges it, so they show as `skip`. If an open round's items show in flight, resume it as step 1 says.
   - **Continue or stop.** Run steps 2 to 4. If they leave a `ready` item and the last round built at least one item, plan the next round with steps 5 and 6, then work it with step 8 at once: the running goal covers it, so skip step 7. Otherwise stop, without pushing a plan: either no item is `ready`, or the last round ended with every box parked.
   - **Report** in one message: each round's pull request and route, each issue closed, each item parked with its question, the `decision` rows for `decision-sweep`, and the `blocked` rows with what they wait on.

   Done when steps 1 to 4 leave no `ready` item or a round built nothing, and the owner has the report.

## Rules

- Do not read, plan, comment on or close a `kiv` issue (`AGENTS.md`). The collector drops it before you see it.
- An item is in flight, and not planned again, when an open pull request closes it or an unmerged round branch's plan names it. A pull request that only writes `Refs #n` leaves the issue open. A parked `[-]` box leaves it open too, so its `question` label is what keeps it out of the next round.
- The collector's rules live in `scripts/open-work.py`, with tests in `scripts/test_open_work.py`. When a bucket is wrong, fix the rule and add a test there. Do not add a note here.
