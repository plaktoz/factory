---
name: adversarial-review
description: Adversarial review of the branch's changes by reviewers on another model (Codex, falling back to Claude), with a verdict and your judgment on each finding. Run it before handing control back to the owner on changed work, before opening a pull request, or when the Stop hook says the diff is unreviewed.
---

Reviewers attack the change from fixed lenses; you then judge their findings. The reviewers run on Codex, so the model that wrote the work is not the one checking it. A lens falls back to a fresh Claude session only when Codex fails, and the verdict says so.

## Steps

1. **State the intent.** One or two sentences: what the change is for, from the brief or the issue. Reviewers judge whether the work achieves it, not whether it is the right goal.
2. **Run the reviewers.** `python3 -I .claude/skills/adversarial-review/review.py run "<intent>"` from the worktree root. It snapshots everything since `origin/main` (commits, edits, untracked files), picks the lenses by size (skeptic always; architect and minimalist as the change grows, see `lenses_for`), runs them in parallel, and prints the folder under `.scratch/adversarial-review/` and which CLI each lens used. Run it in the background; it can take several minutes. Each batch of lenses gets a time limit that grows with the diff (15 minutes up to an hour, see `time_limit`; `REVIEW_TIMEOUT` seconds overrides it). Done when it prints the folder. Exit 1 means a lens wrote nothing on either model (its `<lens>.<cli>.log` says why), or a Claude lens timed out: its `<lens>.md` then starts with `PARTIAL` and keeps the findings it wrote, and `meta.json` marks it `timed_out`. Check those findings, and say in the verdict that the lens is incomplete. The gate stays shut until a run succeeds; if the reviewers cannot run at all, the second stop lets the turn end, and the verdict must say the work is unreviewed.
3. **Check every finding.** Read each `<lens>.md`. The skeptic also checks each choice made without the owner (the `docs/decisions.md` lines the diff adds, and any unrecorded choice in the diff) against the stop triggers in `AGENTS.md`; a stop trigger decided without the owner is a high finding, fixed by moving it to a `proposed` ADR. For each finding, open the file and line, and run what settles it (the test, the command, a grep). Done when every finding is marked confirmed, refuted with the evidence, or unverifiable.
4. **Write the verdict** in the format below, in your reply to the owner.
5. **Act on it.** Fix each accepted high or medium finding, with a test where it is logic. A fix changes the diff, so the Stop hook asks once more; a second review is needed only when a fix changes behavior beyond the finding, otherwise end the turn and list the fixes in the verdict.

## Verdict

```
## Adversarial review: PASS | CONTESTED | REJECT
Intent: <one line>
Reviewers: skeptic=codex, architect=claude (codex failed) ...

1. [high|medium|low] <finding>, file:line. Lens: <lens>. Evidence: <what you ran>.
   Judgment: accept, fixed in <commit or file> | reject, <why>
...

What held up: <one to three things no reviewer could break>
```

PASS: no confirmed high finding. CONTESTED: a high finding you reject, with the reason. REJECT: a confirmed high finding left unfixed; say what it needs.

Reviewers are adversarial on purpose. Reject a finding that mistakes style for substance, asks for scope the intent excludes, or that your check refutes, and say which.

## Stop hook

`review.py gate` runs as this repo's Claude Stop hook (`.claude/settings.json`). It blocks the end of a turn while the branch's diff differs from the last one `run` reviewed (the fingerprint is kept in the worktree's git folder, never committed). It blocks once per unreviewed diff: if the turn continues and stops again on the same diff, it lets the turn end with a warning. It records its own block (the diff's fingerprint, beside the review stamp) instead of trusting `stop_hook_active`, which another Stop hook's block also sets (`.claude/hooks/stop_waiting.py`). It lets a turn end on a catch-up branch (a merge commit whose parents are an `integration-*` tip and `origin/main`, whose tree is their clean merge, with nothing else changed, committed or not), because such a branch adds no work to review. A catch-up that resolves a conflict is reviewed. Reviewer processes carry `ADVERSARIAL_REVIEWER=1`, so their own hooks never gate them. Codex sessions have no hook; they follow the rule in `AGENTS.md`.

Tests: `python3 -I .claude/skills/adversarial-review/test_review.py`.
