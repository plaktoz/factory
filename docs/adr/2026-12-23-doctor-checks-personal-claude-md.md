---
scope: repo
repo: factory
topic: doctor-checks-personal-claude-md
status: proposed
supersedes: []  # it may amend the module 9 row 2026-11-22-owner-calls D2 always-full and supersedes no ADR as a whole
---

# How `factory doctor` checks that a personal CLAUDE.md does not reach a worker

## Decision

How should `factory doctor` check that a personal `CLAUDE.md` does not reach a worker? It could run the sandbox canary under a throwaway `HOME` that holds a sentinel. It could spend a third short model call on every run. It could run the check only on request. Or it could run no live check at all.

Issue #477 asks for the check (module 9, `openspec/specs/worker-adapters/spec.md` L322, unticked). Each route either changes how the sandbox canary runs, adds a model call to every `doctor` run, or changes the module 9 row `2026-11-22-owner-calls D2 always-full`. All three are stop triggers (AGENTS.md, Deciding: the sandbox, spend, a `Decisions` row), so this ADR asks the question. It builds nothing.

Recommended: option 1.

## Context

- `doctor` makes two model calls, both after the Claude check passes (`api.py`):
  - The isolation probe (`claude.py` `probe_isolation`) reads the init event under the real `HOME`. It fails when a personal plugin, an MCP server or a hook reaches the worker. The init event does not list instructions, so a personal `CLAUDE.md` is not checked.
  - The sandbox canary (`claude.py` `canary_claude`) plants secrets under the factory home and judges each read and write route from ground truth. Its paths come from `factory_home()` and from the deny list, which the engine resolves to absolute paths before the worker starts (`sandbox.py` `deny_read`). Nothing in it reads the worker's `$HOME`.
- A worker's personal instructions file is `$HOME/.claude/CLAUDE.md`. The live test `factory/engine/tests/workers/test_live_smoke.py::test_a_real_worker_does_not_load_a_personal_claude_md` writes a sentinel there under a throwaway `HOME`, with only the `ANTHROPIC_*` variables passed through. It checks that the reply does not carry the sentinel. On 2026-11-26 the reply carried it when user settings were added to the flags, so the method can detect a leak.
- The isolation probe cannot carry the sentinel. A throwaway `HOME` would hide the owner's real plugins, MCP servers and hooks, which are the things that probe checks. #477 first assumed one call could do both. The round plan of 2026-12-23 (box D) found that it cannot. The adversarial review of this ADR found that the canary can carry it.
- A sentinel check depends on the model obeying the instruction. A model that loads the file but follows only the task prompt gives a false pass. The live test has the same limit.
- Module 9 row `2026-11-22-owner-calls D2 always-full` (L689): doctor runs the `srt` canary, the Claude sandbox canary and the isolation probe on every run, "and the cost is two short calls (20 s measured on 2026-11-22)". Its Not chosen cell rejects "the model calls only with an option".
- `doctor` already omits a check that did not run: when the Claude check fails, the canary and probe lines are left out (`api.py`). The model calls need `ANTHROPIC_API_KEY` or `ANTHROPIC_AUTH_TOKEN` (`ClaudeAdapter.check`), so a throwaway `HOME` loses no login that `doctor` uses.

## Options considered

1. **The sandbox canary runs under a throwaway `HOME` that holds only a sentinel `CLAUDE.md` (recommended).** The canary's verdicts stay as they are. It also fails when the reply carries the sentinel, and its result names both parts.
   - For: no new model call and no change to the row. The check runs on every `doctor` run, so a Claude Code release that loads user instructions despite `--setting-sources project` is found at once, as the row wants.
   - Against: it touches the sandbox check. The canary no longer runs under the `HOME` that real workers get. Its deny paths are absolute, so the routes it tests do not change, but a sandbox fault that shows only under the real `HOME` would go unseen. It also gives a false pass when the model ignores the sentinel.
2. **A third probe call on every `doctor` run,** under a throwaway `HOME` with the sentinel. This is its own function and its own `CheckResult`, so its failure does not hide the isolation probe's result.
   - For: the canary stays as it is.
   - Against: a third short call on every `doctor` run, not yet measured. The row measured 20 s for all five checks. It amends the row's "two short calls". It has the same false-pass limit.
3. **Opt-in: `doctor --deep` runs option 2's call.** Without the flag, the line reads "personal instructions: not checked (run with --deep)". It leaves `ok` true, or omits the line, as `doctor` does for a check that did not run.
   - For: no spend on a normal `doctor` run, and no change to `CheckResult`.
   - Against: it reopens the row's Not chosen cell ("the model calls only with an option"). A leak stays unseen until someone passes the flag.
4. **No live check in `doctor`.** L322 is reworded to what is proven: the attempt's argv carries `--setting-sources project` (a unit test), and a real worker under that flag does not load a personal `CLAUDE.md` (the live smoke test). #477 is closed.
   - For: no spend and no change to the canary or the row.
   - Against: it narrows an acceptance criterion, which is a scope change. A Claude Code release that changes how instructions load is found only when someone runs the live smoke test by hand.

## Scope of every option that checks

A sentinel checks one file: `$HOME/.claude/CLAUDE.md`, the user instructions that `--setting-sources project` leaves out. A `CLAUDE.md` in a folder above the worktree, a managed policy file and a config folder moved by a variable such as `CLAUDE_CONFIG_DIR` are not covered. The fold rewords L322 to name that one file. The other paths go to their own issue if the owner wants them checked.

## Why

Option 1 meets the row's aim (find a fault at once) with no new spend. Its cost is that the canary runs in a slightly different environment from a real worker. Option 2 keeps the canary as it is and pays one short call for that. Option 4 is the cheapest. It is fair if the owner trusts the flag, because the plugin and hook checks already watch the same `--setting-sources` flag, but only when the owner has a personal plugin or hook. Option 3 reopens what the row rejected. Only the owner can weigh sandbox fidelity against spend and detection.

## Consequences

- Every option: the fold adds a module 9 row with Id `2026-12-23-doctor-checks-personal-claude-md`. It rewords L322 as the scope section says (option 4 rewords it to the two existing tests). #477 is then built or closed.
- Option 1: `canary_claude` takes a throwaway `HOME` for its worker. A stub test shows that a reply carrying the sentinel fails the canary, and another shows that the routes are still judged. Module 9's canary text says which `HOME` the canary runs under. L322 is ticked after a live `doctor` run.
- Option 2: a new function in `claude.py`, its stub test, `doctor`'s list in `api.py`, the L689 row's "two short calls" changed to three, and the drivers spec's `doctor` line.
- Option 3: option 2's function, plus a `--deep` flag in both doctor front ends (`factory_engine/cli.py`, `factory_launcher/cli.py`). The L689 row's Not chosen cell changes.
- Option 4: #477 is closed as not planned.
- This ADR goes on the next decision page as a card. Until it is answered, #477 stays open and parked, and L322 stays unticked.

## Source

Issue #477 (`drift`, filed by the decision-sweep of 2026-12-22). Its "What happened" says the probe "already runs one real worker ... so a sentinel check adds no model call". The round plan `docs/plans/plaktoz-round-2026-12-23.md` (branch `plaktoz/round-2026-12-23`, box D) found that this is not so for the isolation probe. The adversarial review of this ADR (2026-12-23) found that the sandbox canary can carry the sentinel, which is option 1.
