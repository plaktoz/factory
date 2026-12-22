---
scope: repo
repo: factory
topic: question-timeout-reason-uses-real-waits
status: proposed
supersedes: []
---

# The 10-minute question rule keeps its rule, and its reason quotes the waits counted once

## Decision

The `Decisions` row `2026-12-19-unattended-sessions D2 timeout-then-recommend` in `openspec/specs/process/spec.md` keeps its Rule and Not chosen cells. Its Why cell changes from "The retro records count 52h48m of waiting on the owner's answer (each wait capped at 30 minutes)" to the waits counted once per session, marked as a lower bound.

This ADR is `proposed` because it changes a `Decisions` row, which only a `proposed` ADR may do (`AGENTS.md`, Deciding).

What the Why cell would say after acceptance: "In the 22 sessions the cost files found by 2026-12-20 (a lower bound, issue #403), 33 questions waited 32.8 hours, and 8 of them, each open over 30 minutes, held 31.4 hours (the longest 10.1 hours). Capped at 30 minutes each, the wait is 5.3 hours. Claude Code's timeout closes an unanswered question after the set time and lets Claude continue; it is read only from user or managed settings."

## Context

On 2026-12-20, a retro over `docs/retro/` checked the cost files against the transcripts they name. The 52h48m figure is the raw `wait_question` time summed over the 114 cost files at commit `9ce1425` (52.79 hours). Two defects in `scripts/task-record.py` (issue #403) inflate it:

- A session is charged in full to every cost file whose branch it touched. Session `49d45b31` is in 11 files. With each of the 22 transcripts read once by `read_session`, the bucket is 32.8 hours.
- The bucket is not capped. `question_wait_s`, which the cap reads, is dropped when a file is written, so no committed file holds it. Re-read from the transcripts, the capped figure is 5.3 hours. So the row's "(each wait capped at 30 minutes)" is not what 52h48m measured.

"Questions" here means `AskUserQuestion` calls: 33 of them. The 68 owner answers in the same sessions also count decision-page lines. The figures cover only the sessions the current lookup finds. 95 of 137 cost files find none, so the true figures are larger. Among the sessions found, none asked a question after the rule landed (commit `9ce1425`), and `askUserQuestionTimeout` was not set on the machine the retro ran on, so the rule's effect is not measured yet. The script and its output are in a comment on issue #403.

## Options considered

1. **Correct the Why cell and keep the rule (recommended).** For: the spec stops quoting a figure that was never capped and that counts sessions more than once. The rule's case stays, in plainer words: a few questions held a session for hours. Against: one ADR for a change that does not alter behaviour, and the new figures will move again once issue #403 is fixed.
2. **Leave the row as written.** For: no ADR. Against: a later retro that compares against 52h48m will report a false fall and credit the rule for it.

## Why

A `Decisions` row is read as fact. Its reason should name what it measured and say when it is a lower bound.

## Consequences

- No session behaves differently. Only the Why cell changes.
- Not built by this ADR: the cost-file fixes in issue #403. After they land, a retro may update the figures in a commit of record upkeep, because the rule does not change.
- On acceptance, the same commit edits the row and deletes this file. The row's Id stays `2026-12-19-unattended-sessions D2 timeout-then-recommend`.

## Source

Written 2026-12-20 by a Claude session on `plaktoz/task-retro-costing`, from a retro of `docs/retro/`. The figures and the script that makes them are in a comment on issue #403. The retro report and the decision page were working copies in `.scratch/` and are not kept. The decision page was `.scratch/retro-costing-decisions.json`, decision `D1`.
