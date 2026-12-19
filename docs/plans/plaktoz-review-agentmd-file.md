# Plan: AGENTS.md rules for plans, risk-based merging and bug issues

Goal: add three owner rules (plan file per task, high-risk changes go to an integration branch, file an issue for each bug found) and four clean-ups to `AGENTS.md`, with their Decision rows. Owner answers: chat 2026-12-20, Q1 to Q32.

- [x] Defer Q31 and Q32 (who merges into `integration-*`, two sessions creating it) to an issue (inline: one command) (issue #363)
- [x] Write this plan (inline: one file) (this file)
- [x] Edit `AGENTS.md`: plan rule, issue rule and its stop-trigger exception, step 2 wording, step 7 split, `## Ending a turn` (inline: one file, and the next item depends on its wording) (diff of `AGENTS.md`; docs checks 0 problems)
- [x] Add Decision rows and the integration lifecycle to `openspec/specs/process/spec.md` (inline: depends on the item above) (rows `2026-12-20-agents-md-review` D1 to D4)
- [x] Create labels `flaky` and `drift`; `bug` exists (inline: two commands) (`gh label list`)
- [x] File the follow-up issue for the five tools that assume `main` (inline: one command) (issue #364)
- [ ] Run the docs checks and the adversarial review (inline: the review skill fans out its own reviewers)
- [ ] Cost file, push, PR, merge (inline: owner said to merge to `main`, 2026-12-20)

No subtask runs in a subagent: every edit touches `AGENTS.md` or the process spec, so none are disjoint.
