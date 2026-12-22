---
name: plan-round
description: Collect every open GitHub issue and internal task that a session can start now, group them into lanes that touch disjoint files so they run in parallel, write the round plan, and hand the owner a /goal line that works the round to merge. Use when the owner asks to plan or batch the open work, pick up everything that is ready, or run the backlog in parallel.
---

A round is every item that is ready, split into **lanes**. A lane is a set of items that share a file, so its items run one after another. Different lanes share no file, so they run at the same time in their own worktrees. The work that is not ready belongs to someone else: `kiv` to the owner, a decision to `decision-sweep`, a blocker to its blocker.

## Steps

1. **Collect.** From the repo root run `python3 -I scripts/open-work.py collect --json > .scratch/plan-round/items.json` (create `.scratch/plan-round/` first), then `python3 -I scripts/open-work.py collect` for the table. Done when the table prints and every open issue appears in exactly one bucket. A ready item whose reason names an open pull request shares files with it: put it last in its lane, or leave it out of the round.
2. **Judge the `judge` rows.** Each is a `docs/tasks.md` item or a plan box in free prose. Read the item and set its `bucket` in `items.json` to `ready`, `decision`, `blocked` or `skip`, with a one-line `reason` quoting what it waits on. An item that needs the owner, a live machine, a login or days of daily runs is `blocked`. An item whose remaining work is only a decision is `decision`. Done when no row is `judge`.
3. **Read each ready item and fix its `files`.** The script's `files` are the paths an issue names in backticks: a first draft. Read the issue or the task, then `grep` and open the code it describes, and list every file the fix will edit: code, its tests, the capability spec in `openspec/specs/` that `AGENTS.md` says changes with it, and the skill or doc it names. A fix that turns out to need a decision moves to `decision`. Done when each ready item's `files` lists paths you opened, not paths you guessed.
4. **Make the lanes.** Run `python3 -I scripts/open-work.py lanes .scratch/plan-round/items.json`. Items that share a file, directly or through another item, land in one lane. It exits 1 and names each ready item with no files: go back to step 3 for it, since an item with no files cannot be shown to share none. Done when it exits 0 and each lane prints with its files.
5. **Check each item against the stop triggers** in `AGENTS.md` (Deciding). An item whose only fix adds a dependency, changes a schema in `factory/schemas/`, or reopens a `Decisions` row is a decision, not lane work: move it, and run step 4 again. A spec issue (a `[Spec]` title, or a body with all four spec fields) is ready only when the owner approved it (the collector reads that). Done when every lane item can be built without the owner.
6. **Write the round plan** as `docs/plans/<branch>.md` on a branch `plaktoz/round-<date>`, in the shape `AGENTS.md` (Delivering, step 2) gives: the goal in one line, then one box per item with its files, `subagent` (one per lane, its own worktree) or `inline: <reason>`, and what it waits on (the item before it in its lane, or nothing). End with the box that merges the lanes, runs the suites and the adversarial review, and delivers. Commit it first, with the `Agent-Run:` trailer. `docs/plans/plaktoz-round-2.md` in git history (`git log --all -- docs/plans/plaktoz-round-2.md`) is a finished example. Done when the plan is committed and each box names its lane.
7. **Hand over the `/goal` line.** `/goal` is a command only the owner types, so print it ready to paste, under 4000 characters, with the condition a check can judge:

   ```
   /goal Work the round in docs/plans/plaktoz-round-<date>.md on branch plaktoz/round-<date>: one subagent per lane in its own worktree, items in a lane in order. Done when every box in the plan is ticked with evidence, the adversarial review verdict is in the PR, and the PR is merged or sent to the integration branch per AGENTS.md step 7. Skip kiv issues; park any item that hits a stop trigger and keep going.
   ```

   Then list the lanes, one line each (lane, items, files), and every item left out with its bucket and reason. Until the round's pull request is open, a second `plan-round` run sees the same items as ready, so start the next round only after this one's pull request is open. Done when the owner has the line, the lanes and the left-out list in one message.
8. **When the goal runs**, the round is one task under `AGENTS.md` (Delivering), with one pull request (decision `a-round-is-one-task`). One subagent per lane works in its own worktree and returns its branch; you merge the lane branches into the round branch. An item that turns out to need the owner is parked under `[-]` with its reason and becomes a card for `decision-sweep`.

## Rules

- A `kiv` issue is not read, planned, commented on or closed (`AGENTS.md`). The collector drops it before you see it.
- An issue an open pull request closes is in flight, so it is not planned again. A pull request that only writes `Refs #n` leaves the issue open work.
- A lane's file list is the claim that makes parallel safe. When a subagent needs a file outside its lane, it stops that box, says which file, and you move the item to the lane that owns the file.
- The collector's rules live in `scripts/open-work.py` and its tests in `scripts/test_open_work.py`. When a bucket is wrong, fix the rule and add a test there, not a note here.
