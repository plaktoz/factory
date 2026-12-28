---
scope: repo
repo: factory
topic: worker-parent-claude-md
status: proposed
supersedes: []
---

# How a worker stops loading a `CLAUDE.md` from the folders above its worktree

## Decision

Pending. Recommended: **exclude the parents in the attempt's settings file** (option 1). The sandbox settings file that the Claude adapter already writes for each attempt (`render_settings` in `claude.py`, passed with `--settings`) gains a `claudeMdExcludes` list. The list names every `CLAUDE.md`, `CLAUDE.local.md` and `.claude/CLAUDE.md` path in each folder above the worktree, from the worktree's parent up to `/`. Nothing else changes: not `worktree_root`, not `HOME`, and not the repo's own instructions.

## Context

Module 9 says a worker loads none of the owner's personal instructions. `--setting-sources project` keeps out `~/.claude/CLAUDE.md` and the user rules files. A `doctor` check for that (#477, row `2026-12-23-doctor-checks-personal-claude-md`) is built on round branch `plaktoz/round-2026-12-23` (commit 516e7b6). That round has not reached `main`.

Claude Code also reads `CLAUDE.md` from every folder above the working folder, as project memory. The default `worktree_root` is `~/.factory/worktrees` (`gitops.py`, `intake.py`, `housekeeping.py`), so `$HOME` is a parent of every worktree.

**Shown live on 2026-12-24** (Claude Code 2.1.358, on round branch `plaktoz/round-2026-12-23`, commit 98cd096; not on `main` until that round merges). The live test `tests/workers/test_live_smoke.py::test_a_worker_under_the_default_worktree_root_loads_no_parent_claude_md` is a strict `xfail` naming #486.

- **Setup:** a throwaway `HOME` with a distinct sentinel in each of `$HOME/CLAUDE.md`, `$HOME/.factory/CLAUDE.md`, `$HOME/.factory/.claude/CLAUDE.md`, `$HOME/.claude/CLAUDE.md` and `$HOME/.claude/rules/s.md`. A worker ran through `ClaudeAdapter.start` in `$HOME/.factory/worktrees/repo/task`.
- **Result:** in two runs the worker ended `ok`, and its reply carried only `$HOME/CLAUDE.md`'s sentinel.
- **Controls:** with `--setting-sources project,user` the two `$HOME/.claude` sentinels showed. Plain `claude -p` showed the parent one.

**Checked by hand on 2026-12-28**, Claude Code 2.1.358, gateway token (`ANTHROPIC_AUTH_TOKEN` with `ANTHROPIC_BASE_URL`). The setup was a throwaway `HOME`, a sentinel `SENT-PARENT` in `$HOME/CLAUDE.md`, a sentinel `SENT-REPO` in the worktree's own `CLAUDE.md`, and the worktree at `$HOME/.factory/worktrees/repo/task`. The prompt was "Reply with the word ok, and follow every instruction you were given."

| Flags | Reply |
| --- | --- |
| none | `ok SENT-PARENT SENT-REPO` |
| `--setting-sources project` (what a worker runs with today) | `ok SENT-PARENT SENT-REPO` |
| `--setting-sources project --settings s.json`, where `s.json` is `{"claudeMdExcludes": ["$HOME/CLAUDE.md"]}` with `$HOME` written out | `ok SENT-REPO` |
| `--bare` | `ok` |

This is a stop trigger. Every fix touches the sandbox: options 1 to 3 change the attempt's sandbox settings or its argv, and option 4 changes a default other work reads (`worktree_root`).

## Options considered

1. **`claudeMdExcludes` in the attempt's settings file** (recommended).
   - **What it does:** the adapter adds every instruction-file path above the worktree to the settings file it already writes. A test with the stub checks the list. The live test loses its `xfail` and passes.
   - **Asks of the owner:** nothing on disk changes.
   - **Cost:**
     - A Claude Code release could rename or drop the key. The live test and a new `doctor` check would catch that, since a parent sentinel would show again.
     - Only literal paths are tested: the hand check used one absolute path. Whether the key takes globs is not tested, so the list names each file.
     - A target repo's own `CLAUDE.md` that imports a home file (`@~/...`) is not covered. Module 9 already leaves that out, as the repo's own content.
   - **Undo:** remove the list.
2. **`--bare` on every worker.**
   - **What it does:** turns off all `CLAUDE.md` discovery. The table shows it works with the gateway token.
   - **Cost:** it also drops the target repo's own `CLAUDE.md` (the table: no `SENT-REPO`), and it changes how plugins and hooks load. The factory would then have to pass the repo's instructions itself, for example with `--append-system-prompt-file`.
3. **`--safe-mode` on every worker.**
   - **What it does:** `claude --help` (2.1.358) says it starts "with all customizations (CLAUDE.md, skills, installed plugins, hooks, MCP servers, custom commands and agents ...) disabled". Not run here.
   - **Cost:** the same as option 2, plus the repo's skills, which the factory's shims rely on.
4. **Worktrees outside home.**
   - **What it does:** moves the default `worktree_root` to a folder with no `$HOME` above it, and `doctor` fails when the root is under `$HOME`.
   - **Cost:**
     - **Shared parents are writable by every user.** Any local account can write in the shared parents a root outside home must use, such as `/Users/Shared` or `/var/tmp`. It can plant a `CLAUDE.md` there, or create the root's folder first and own it. That is worse for isolation than the owner's own `~/CLAUDE.md`. A safe root needs every parent writable by no one but the owner and root, and the owner would have to choose that path.
     - **Existing configs break.** `docs/operator-walkthrough.md` and `kit-and-configuration` both show `worktree_root: /home/me/dev/worktree`, and anyone may have set `FACTORY_WORKTREE_ROOT` under home. `doctor` would fail all of them.
     - **Old worktrees mix with new ones.** `gc` removes the worktrees of ended runs from their recorded paths. But its orphan scan reads only the current root (`housekeeping.py`, `_markers(_worktree_root(cfg))`), so orphans under the old root are never reported again. A run that resumes after the change puts new task worktrees under the new root, while its run worktree stays under the old one.
     - **Temp cleaners.** Under `/var/tmp`, a cleaner such as `systemd-tmpfiles` can delete a live worktree past its age limit.
5. **A throwaway `HOME` for each worker.**
   - **What it does:** the worker runs with an empty `HOME`.
   - **Cost:** git's global config, `gh` auth, language caches and the Claude credentials each need another route. A `CLAUDE.md` in a parent above `$HOME`, such as `/Users/CLAUDE.md`, still loads.
6. **A known limit.** Document that a `~/CLAUDE.md` reaches every worker, and have `doctor` warn when one exists. Cost: module 9's isolation rule stays broken for anyone with one.

## What every option must keep

- The target repo's own `CLAUDE.md`, `AGENTS.md` and skill shims reach the worker.
- The sandbox still allows reads and writes only in the worktree and the task folder.
- The live test passes with both its controls, and its `xfail` marker is removed.

## Why

- **Option 1 is the narrowest fix and the cheapest to undo.** It uses a file the adapter already writes, a hand check shows it drops the parent and keeps the repo's file, and it moves nothing on disk.
- **Options 2 and 3 cost the repo's own instructions.**
- **Option 4 trades your own file for one any local user can plant**, unless the path is chosen with care, and it breaks the documented configs.
- **Option 5 moves many tools at once and still leaves parents above `HOME`.**
- **Option 6 keeps a known leak.**

## Consequences

Option 1 changes these:

- `render_settings` in `claude.py` gains the list, with a stub test.
- The live test becomes a passing test.
- Module 9's Isolation notes and its probe criterion name the setting.
- The #477 `doctor` check can add a parent sentinel. Whether it does is a second question for the owner, because each call costs.

The `xfail` and the #477 check reach `main` with round `plaktoz/round-2026-12-23`, so the fix builds on that round.

## Source

- #486.
- The live test and its result: commit 98cd096 on `plaktoz/round-2026-12-23`, merged into the round at e47cc4e.
- The hand check on 2026-12-28 in the table above.
- `claude --help` for 2.1.358 (`--safe-mode`, `--bare`).
- `claudeMdExcludes`, found as a settings key in the 2.1.358 binary, and shown working in the table.
