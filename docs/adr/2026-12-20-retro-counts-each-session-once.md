---
scope: repo
repo: factory
topic: retro-counts-each-session-once
status: proposed
supersedes: []
---

# The retro counts each session once, and a cost file keeps whole sessions

## Decision

When one Claude session works on several branches, which cost file pays for it? Recommended: a cost file `docs/retro/<branch>.json` keeps every session that touched its branch, as today, and `task-record.py facts` counts each session once across the files it reads. The other option slices each session by branch, which changes what every new cost file's numbers mean.

This ADR is `proposed` because the choice is between keeping and changing a data format other work reads (the cost file, read by `task-record.py facts`, the `retro` skill and `docs/tasks.md`), and option 1 also refines the line `task-cost-is-one-derived-file-per-branch` in `docs/decisions.md`.

## Context

Checked on 2026-12-20 against the 137 cost files and the 22 transcripts they name (issue #403, with the script and its output in an issue comment):

- `find_sessions` takes a session if any one line has the branch, and `build_record` adds the whole session. Session `49d45b31` has entries on 20 branches (472 of its 1,037 user and assistant entries on `main`) and is in 11 cost files in full.
- Summed over the files, wall time is 308.9 hours. With each of the 22 transcripts read once, it is 222.7 hours. The files hold 137 owner answers. Read once per transcript, the sessions hold 68 answers. The 2026-11-24 surge is 83 in the files and 25 in the transcripts.
- Most product work runs inside long orchestrator sessions on other branches. 69 of the 95 empty cost files have no transcript entry on their own branch at all. For `plaktoz/standing-auto-merge`, the entries on its own branch add up to about 1 minute of active time, against 1.8 hours of wall time in its file.
- These figures cover only the sessions the current lookup finds. Issue #403's lookup fix will add sessions, so they are a lower bound.

## Options considered

1. **Count each session once in the retro, and keep whole sessions in each file (recommended).** For: the retro's totals become right with a change to `facts()` only, and no data format changes. It was done by hand in the 2026-12-20 retro. It is the cheaper option to undo. Against: a single cost file still shows the whole of every session that touched it, so it overstates one task's cost when the session did other work.
2. **Charge each cost file only its branch's entries.** For: a task done in its own session gets a true cost. Against: a task done inside an orchestrator session reads as almost free (about 1 minute against 1.8 hours in the example above), so the file still does not say what that task cost. Time on `main` or between tasks belongs to no file, so the retro must still read the transcripts on the machine that holds them, as in option 1. Old files keep whole sessions and carry no marker, so a retro over the folder mixes two meanings. These rules are not settled yet: who gets the gap between an entry on one branch and the next entry on another, a subagent's tokens on its own worktree branch, and a question asked on one branch and answered on another.
3. **Leave it.** For: no work. Against: every retro overcounts, up to 11 times for one session.

## Why

Neither change makes one file say what an orchestrated task cost. Option 1 makes the totals right without changing the format, and it is cheaper to undo.

## Consequences

- With option 1, cost files do not change. `facts()` takes each session id once. The `retro` skill says that a single file's figures include whole sessions.
- Not built by this ADR: the lookup and dropped-field fixes, which are bug fixes in issue #403 and need no decision.
- If the owner picks option 2, the rules listed under option 2 are settled first, the rule lands in the same commit as the `build_record` change, and the cost file gets a field that tells old files from new ones.
- On acceptance, the same commit adds a row to the `Decisions` table of `openspec/specs/process/spec.md` and deletes this file.

## Source

Written 2026-12-20 by a Claude session on `plaktoz/task-retro-costing`, from a retro of `docs/retro/`. The figures and the script that makes them are in a comment on issue #403. The retro report and the decision page were working copies in `.scratch/` and are not kept. The decision page was `.scratch/retro-costing-decisions.json`, decision `D2`.
