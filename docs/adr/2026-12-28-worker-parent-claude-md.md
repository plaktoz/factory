---
scope: repo
repo: factory
topic: worker-parent-claude-md
status: proposed
supersedes: []
---

# How a worker stops loading a `CLAUDE.md` from the folders above its worktree

## Decision

Pending. Recommended: **worktrees outside home** (option 1). The factory's default `worktree_root` moves out of `~`, to a folder with no `$HOME` above it (for example `/Users/Shared/factory-worktrees/<user>` on macOS and `/var/tmp/factory-worktrees-<user>` on Linux, made 0700 at `init`; the exact path is the building lane's to choose under a test), and `doctor` fails when the configured root sits under `$HOME`.

## Context

Module 9 says a worker loads none of the owner's personal instructions. `--setting-sources project` keeps out `~/.claude/CLAUDE.md` and the user rules files, and `doctor` now checks that on every run (#477, row `2026-12-23-doctor-checks-personal-claude-md`).

Claude Code also reads `CLAUDE.md` files from every folder above the working folder, as project memory. The default `worktree_root` is `~/.factory/worktrees` (`gitops.py`, `intake.py`, `housekeeping.py`), so `$HOME` is a parent of every worktree, and `~/CLAUDE.md` is loaded into every worker.

Shown live on 2026-12-24 with Claude Code 2.1.358 (#486, `tests/workers/test_live_smoke.py::test_a_worker_under_the_default_worktree_root_loads_no_parent_claude_md`, a strict `xfail` naming #486). A throwaway `HOME` held a distinct sentinel in `$HOME/CLAUDE.md`, `$HOME/.factory/CLAUDE.md`, `$HOME/.factory/.claude/CLAUDE.md`, `$HOME/.claude/CLAUDE.md` and `$HOME/.claude/rules/s.md`, and a worker ran through `ClaudeAdapter.start` in `$HOME/.factory/worktrees/repo/task`. In two runs the worker ended `ok` and its reply carried `$HOME/CLAUDE.md`'s sentinel and no other. The control with `--setting-sources project,user` showed the two `$HOME/.claude` sentinels, and plain `claude -p` showed the parent one, so the test sees what it checks.

This is a stop trigger twice over: the fix changes a default other work reads (`worktree_root`), and it touches the sandbox (the worktree's place in the sandbox's read and write lists).

## Options considered

1. **Worktrees outside home** (recommended). Move the default `worktree_root` to a folder that has no `$HOME` above it, and make `doctor` fail when the configured root is under `$HOME`. Existing worktrees are left where they are and `gc` removes them as runs end; new runs use the new root. Asks of the owner: a new default folder on disk, and the sandbox's allow lists name it instead of `~/.factory/worktrees`. Cost: the module 9 sandbox notes and the `kit-and-configuration` default change, and a folder outside `~` needs its own cleanup on reboot if it is under temp space.
2. **A throwaway `HOME` for each worker.** The worker runs with `HOME` set to an empty folder under the attempt folder, so no `$HOME/CLAUDE.md` is above anything it reads. Cost: every tool that reads `~` in a worker (git's global config, `gh` auth, language caches, the Claude credentials file) needs its own route, and the live sentinel test would still fail for a `CLAUDE.md` anywhere else above the worktree, such as `/Users/CLAUDE.md`.
3. **`--safe-mode` on every worker.** Claude Code 2.1.x turns off all CLAUDE.md discovery. Cost: it also turns off the target repo's own `CLAUDE.md` and skills, which workers rely on, so the factory would have to pass the repo's instructions by `--append-system-prompt-file` and its skills by another route.
4. **`--bare` on every worker.** Also turns off CLAUDE.md discovery. Cost: auth is then only `ANTHROPIC_API_KEY` or an `apiKeyHelper`, so the gateway token this machine uses (`ANTHROPIC_AUTH_TOKEN` with `ANTHROPIC_BASE_URL`) stops working, and the repo's `CLAUDE.md` and skills go too.
5. **Accept it as a known limit.** Document that a `~/CLAUDE.md` reaches every worker, and have `doctor` warn when one exists. Cost: module 9's isolation rule stays broken for anyone with a home-folder `CLAUDE.md`.

## What every option must keep

- The target repo's own `CLAUDE.md`, `AGENTS.md` and skill shims reach the worker.
- The worker's sandbox still allows reads and writes only in its worktree and task folder.
- `test_a_worker_under_the_default_worktree_root_loads_no_parent_claude_md` passes with its controls, and its `xfail` marker is removed.

## Why

Option 1 removes the cause: nothing of the owner's is above the worktree. Options 3 and 4 also remove the repo's own instructions, and option 4 breaks gateway auth. Option 2 moves many tools at once and still leaves other parent folders. Option 5 leaves a known leak in a rule the owner set.

## Consequences

Option 1: `worktree_root`'s default and the sandbox notes in module 9 change, `doctor` gains a check, and the strict `xfail` becomes a passing live test. Runs started before the change keep their worktrees until `gc` removes them.

## Source

#486; the live test and its result in commit 98cd096 on branch `plaktoz/round-2026-12-23` (merged into that round at e47cc4e); `claude --help` for 2.1.x (`--safe-mode`, `--bare`).
