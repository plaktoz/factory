# Insights

One file per insight that a session stated while it worked (a `★ Insight` block of the Explanatory output style), kept so the retro can read what sessions learned (issue #458). No session reads this folder by default. Only the `retro` skill reads it. An insight is never a rule: to promote one to a rule, the retro and the owner use a `proposed` ADR or a `Decisions` row, as for any rule.

## How a file gets here

1. **Spool.** An async `Stop` and `SessionEnd` hook, `.claude/hooks/insights.py`, reads the session's transcript and appends each whole `★ Insight` block to a spool in the common git folder (`<git common dir>/factory-insights/`). A block is spooled once, by a hash of its normalised text. A `git worktree remove` does not lose the spool. The hook needs no model, and it never fails or blocks a session. Reviewer, factory worker and judging-run sessions are skipped.
2. **Judge.** Once a day, `scripts/insights-daily.sh run` gives the spool to one headless `claude -p` with read-only tools. The model only judges. It keeps an insight that is specific to this repo or harness and not already here, rewrites it to stand alone with its evidence, and marks it `encoded` when a test or rule already enforces it. Code writes the files.
3. **Check.** `python3 -I scripts/docs-check/records.py --insights <file>` checks every file before the commit. The front matter must be complete and the evidence paths must exist. No machine path, e-mail address or token shape is allowed. A refused file is not committed. Its entry goes back to the spool with the reason, and the run sends one Telegram line that names it. A change outside `docs/insights/` or a failed model run pushes nothing.
4. **Merge.** The run commits on `insights/<date>`, gets the normal adversarial review, writes the cost file and opens one pull request a day with auto-merge off. Each insight is public, so nothing reaches `main` until the owner merges it (owner decision 2026-12-22, decision-sweep D2 on #458).

The owner installs the daily job once with `bash scripts/insights-daily.sh install` and then `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.factory.insights-daily.plist`. The job runs `origin/main`'s copy of the script. Model spend starts only when the job is loaded.

## File format

`docs/insights/<date>-<slug>.md`, with a lower-case kebab-case slug:

```markdown
---
date: 2026-12-21
agent_run: <session id of the judging run>
evidence: [PR #453, scripts/docs-check/records.py]
status: observed
---
Two to five sentences that stand alone.
Candidate rule: <optional, one line>
```

- `status` is `observed`, `encoded` or `promoted`. An `encoded` insight is already enforced by a test or rule. A `promoted` one became a rule. Both name that test or rule in `encoded_in` (`path::test_name` or a file path), and an `observed` one has no `encoded_in`.
- A promoted insight keeps its file, with `status: promoted`, so the retro sees the history (owner decision 2026-12-22, D2).
- `records.py` (check 12) holds every file here, except this README, to these rules.
