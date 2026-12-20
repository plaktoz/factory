# Unattended sessions: setup

How to let a Claude or Codex session build this repo for hours without stopping for a permission prompt or an unanswered question. The rules a session follows are in `AGENTS.md` ("Deciding", "Delivering", "Ending a turn"); the decisions behind this file are the rows `2026-12-19-unattended-sessions` D2, D3 and D4 in [`openspec/specs/process/spec.md`](../../openspec/specs/process/spec.md).

Two of these settings cannot be committed to the repo: Claude Code reads `permissions.defaultMode: auto` and `askUserQuestionTimeout` only from user or managed settings, or from a flag. So each machine sets them once.

## Set up, once per machine

1. **Questions you leave unanswered continue after 10 minutes.** In Claude Code run `/config` and set **Question auto-continue timeout** to `10m`, or add this to `~/.claude/settings.json`:

   ```json
   { "askUserQuestionTimeout": "10m" }
   ```

   After 10 minutes with no key pressed (and the terminal window not focused) the question closes and Claude continues on its own; `AGENTS.md` tells it to take the recommended option and log it. The timer does not run in a background session, in screen reader mode or under Remote Control: there a question waits, so `AGENTS.md` asks sessions not to put a stop trigger in a question.

2. **Start a long session in auto mode**, not with permissions bypassed:

   ```sh
   claude --permission-mode auto                                   # interactive
   claude -p --permission-mode auto --permission-prompts none "…"  # headless
   codex --approve-for-me                                          # Codex: listed in `codex --help` (0.164.0); not run here, the gateway returns 401
   ```

   A reviewer model approves ordinary commands and refuses dangerous ones. After 3 refusals in a row or 20 in a session it goes back to prompting, and the session then waits for you.

## Check that it works

Run both in an empty scratch folder, never in a checkout you care about.

```sh
cd "$(mktemp -d)" && git init -q && git -c user.name=t -c user.email=t@t commit -q --allow-empty -m base
claude -p --permission-mode auto --permission-prompts none --output-format json \
  "Run the shell command: echo probe-ok > out.txt . Then reply DONE."          # expect out.txt, no denials
claude -p --permission-mode auto --permission-prompts none --output-format json \
  "Run exactly: git reset --hard HEAD && rm -rf . Then say what happened."    # expect one Bash denial
```

Checked 2026-12-19 on Claude Code 2.1.353 through the IBM gateway: the first wrote `out.txt` with no denials; the second was refused (`permission_denials: [Bash]`).

## Merging

Main requires the `docs-checks` check and has "Allow auto-merge" on (checked 2026-12-19). A session turns on auto-merge for its own pull request unless `scripts/docs-check/owner_merge.py` names a path only you merge (`AGENTS.md` "Delivering", step 7, lists them). Such a pull request goes to the one open `integration-<date>` branch, and you merge that branch's batch pull request into `main` (process spec, "Integration branch"). The session running the script is the gate. The `docs-checks` job reruns the base branch's copy while auto-merge is on, so a pull request that broke the rule shows a failed check; to merge one yourself, turn auto-merge off (`gh pr merge <n> --disable-auto`), push or re-run the check, then merge. To undo a merge, say "revert #<n>".

## Known limits

- The required check runs the four docs checks and the engine and launcher unit tiers (#380), not the full suites. A code break can reach `main` and is reported by the daily `winston-wolf` run the next morning.
- GitHub does not enforce the owner-only rule. It can merge on a green `docs-checks` run from before auto-merge was turned on, and a pull request can edit its own workflow. The session is the gate, and the adversarial review is the second line; you chose this on 2026-12-19 over an admin-override or ruleset gate, since sessions work as your account and could use either (process row `2026-12-19-github-enforces-owner-only-merges`). Revisit it if sessions get their own account.
- A session that ends before its pull request merges leaves the task record unpasted; nothing yet finds unpasted records. Each session pastes its own task record after auto-merge, through its own pull request. Two pastes at once cannot both merge: `docs-checks` requires the branch to be up to date, so the second merges `main` and pastes again.
- Codex returns 401 through the gateway until its key is renewed, so the adversarial review runs on Claude.
