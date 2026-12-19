---
scope: repo
repo: factory
topic: process
status: proposed
supersedes: []
---

# AGENTS.md review: plan files, risk-based merging, filing what you find

## Source

The owner's answers in a grilling session in chat, 2026-12-20, on branch `plaktoz/review-agentmd-file`. The owner asked for three rules and accepted every recommendation ("yes to all your recommendations", "yes as recommended"). The owner deferred Q31 and Q32 to issue #363. The owner accepted this ADR in the same session, and it is folded into `openspec/specs/process/spec.md` rows `2026-12-20-agents-md-review` D1 to D4.

## The owner's three requests

1. Plan each task by checking whether it can be broken into subtasks that run in subagents. Write the plan as a markdown file, and tick each part when it is done.
2. Sort merges to `main` by risk. A low-risk change merges automatically. A high-risk change goes to an integration branch named `integration-<slug>`, with a PR, and all high-risk items share that one branch.
3. For bugs and issues, raise a GitHub issue before you continue to work.

## Answers (all at the recommendation)

- Q1: record the answers as Decision rows, not as a separate proposed-ADR round.
- Q2: the plan is `docs/plans/<branch>.md`, one file per branch, like `docs/retro/<branch>.json`. Not chosen: a `## Plan` section in the PR body (it only exists once a PR does); `.factory/` (lost with the worktree).
- Q3: the plan holds the goal, then one checkbox per subtask with its files, inline or subagent, and what it waits on. A box is ticked only with evidence. The PR that finishes the task deletes the plan.
- Q4: a subtask runs in a subagent only when its files are not shared with other subtasks, it ends in a state that can be checked, and it is worth the brief. Each subagent that writes code gets its own worktree. Not chosen: always split (spends tokens briefing work that shares files).
- Q5: plans only for tasks larger than a chore.
- Q6: to file or comment on an issue in this repo is not a stop trigger. The repo is public, so without this exception every issue would be a stop.
- Q7: a finding outside the brief gets an issue, then work continues. A blocking finding is fixed if it is inside the file scope, otherwise its subtask is parked. A bug inside the brief is fixed in place with no issue. Not chosen: an issue for every bug (noise).
- Q8: defects, flaky tests and doc or spec drift, labelled `bug`, `flaky` and `drift`. No issues for style nits.
- Q10: reopen the 2026-12-19 rejection of an integration branch. Its costs still hold and are taken on: tools that read `origin/main` must change (#364), and a rejected item means a revert plus rework.
- Q11: `owner_merge.py` stays the only classifier. Exit 1 is high risk, exit 0 is low.
- Q12: at most one `integration-<YYYY-MM-DD>` branch is open at a time, cut from `origin/main`. `origin/main` is merged into it whenever an item is added. A single batch PR goes to `main`, the owner merges it, and the branch is deleted afterwards.
- Q13: one PR per item into the integration branch, so "undo `<slug>`" reverts one merge commit.
- Q14: low-risk work that depends on an item still in the batch is parked until the batch reaches `main`.
- Q15: item PRs say `Refs`. The batch PR carries the `Closes` lines. Task records are pasted after the batch merges.
- Q16: stop-trigger ADRs, and the PR that brings in this rule, skip the batch.
- Q17: the tooling change is a follow-up issue (#364).
- Q18: AGENTS.md stays short, with the lifecycle detail in the process spec.
- Q19: the session decides at the gate and retargets the PR's base.
- Q21: the batch PR opens with the first item. It is listed under what waits on the owner, with no size threshold.
- Q22: the batch PR body is a list that sessions only append to.
- Q23: the batch merges into `main` with a merge commit, never a squash.
- Q24: the plan is the first commit after the spec is approved. The owner does not approve the plan.
- Q25: AGENTS.md sets the issue body format. There is no template, because `.github/` is owner-only. The labels are created.
- Q26: a parked subtask is marked `[-]` with the issue link.
- Q27: the owner approves the spec. Until then, the task is parked.
- Q28: add an `## Ending a turn` heading.
- Q29: split step 7 by exit code.
- Q30: dropped, because the adversarial-review skill already says to fix blocking findings.
- Q20, Q31, Q32 (how an item merges into `integration-*` without breaking vision P2, and how two sessions share the branch): deferred by the owner to #363. Until #363 is decided, the integration route is not in force.
