---
scope: repo
repo: factory
topic: github-enforces-owner-only-merges
status: proposed
supersedes: []
---

# GitHub, not only the session, keeps an owner-only pull request from merging itself

## Decision

Should GitHub enforce that a pull request changing an owner-only path (the list in `scripts/docs-check/owner_merge.py`) never merges without the owner? Today only the session enforces it: it runs the script and leaves auto-merge off. The `docs-checks` job reruns the script while auto-merge is on, but that is a signal, not a guarantee.

Recommended: **option 1, a bot account for sessions plus required code-owner review.** If the owner accepts it, sessions push and open pull requests as a separate GitHub account, `CODEOWNERS` names `@plaktoz` for every owner-only path, and `main` requires a code-owner review. GitHub then holds an owner-only pull request until the owner approves it, auto-merge or not, and an ordinary one still merges on `docs-checks` alone.

## Context

Checked on 2026-12-19:

- `main` requires the `docs-checks` check (strict) and enforces it on admins; it requires no review: the protection object has no `required_pull_request_reviews`, and PR #347 merged with 0 reviews. Auto-merge is allowed on the repo.
- Every one of the last 60 merged pull requests was opened and merged by `plaktoz`: sessions work under the owner's account.
- GitHub: "Pull request authors cannot approve their own pull requests." So a required review, of any kind, is impossible while sessions open pull requests as the owner: the owner could not approve their own sessions' work.
- GitHub's auto-merge "merges a pull request automatically after all required reviews and status checks pass". The `docs-checks` run can pass on `opened` (auto-merge still off) and the session can then turn auto-merge on; GitHub can merge on that green run before the `auto_merge_enabled` rerun fails. A `pull_request` workflow also runs the pull request's own copy of the workflow file, so a pull request can remove the step. The adversarial review of 2026-12-19 found both.

## Options considered

1. **A bot account for sessions, plus `CODEOWNERS` and a required code-owner review (recommended).** For: enforced by GitHub, which a pull request cannot edit (`CODEOWNERS` is read from the base branch); the owner approves exactly the owner-only pull requests, which is the rule; ordinary pull requests are unaffected. Against: a second GitHub account and its token on each machine that runs sessions; a secret to keep (a stop trigger, so the owner sets it up).
2. **Fail closed in the required check, with an owner bypass.** The `owner-merge` step fails on every owner-only pull request, auto-merge or not, and the owner merges with a ruleset bypass. For: no second account. Against: needs a repository ruleset with the owner on its bypass list in place of classic protection (`enforce_admins` blocks the owner today); every owner-only merge becomes a bypass, which is a heavier act than an approval.
3. **Keep the session as the gate.** For: nothing to set up. Against: a session that skips the step, or a pull request that edits the workflow, can still merge an owner-only change; the adversarial review is the only second line.

## Why

Option 1 makes the rule a GitHub fact rather than a session habit, keeps an approval as the owner's act, and leaves the many ordinary pull requests merging on their own.

## Consequences

If accepted: create the bot account and give it write access; set its token for `gh` and `git push` in the sessions' environment (outside the repo); add `.github/CODEOWNERS` listing the owner-only paths for `@plaktoz`, generated from `owner_merge.py` so the two cannot drift; turn on "Require review from Code Owners" on `main`. `owner_merge.py` and the `docs-checks` step then stay as the early signal. Not built by this ADR: all of it, since each step is the owner's (an account, a secret, a branch setting).

Until then the setup in `docs/setup/unattended-sessions.md` ("Known limits") says the session is the gate.

## Source

Written 2026-12-19 by the session applying decision D4 (`auto-merge-with-exceptions`) of the decision page "Sessions that keep working without you" (`.scratch/unattended-sessions.json`), after the second adversarial review of that change rated the CI-only gate high on the race and self-edit grounds above.
