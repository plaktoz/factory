---
scope: repo
repo: factory
topic: doctor-checks-personal-claude-md
status: proposed
supersedes: []  # it amends the module 9 row 2026-11-22-owner-calls D2 always-full and supersedes no ADR as a whole
---

# How `factory doctor` checks that a personal CLAUDE.md does not reach a worker

## Decision

Should `factory doctor` spend a third short model call on every run to prove that a personal `CLAUDE.md` does not reach a worker? Or should the check be opt-in, or stay a known limit?

Issue #477 asks for the check (module 9, `openspec/specs/worker-adapters/spec.md` L322, unticked). Every route either adds a model call to every `doctor` run, which is recurring spend, or changes the module 9 row `2026-11-22-owner-calls D2 always-full`, which runs the model calls on every run. Both are stop triggers (AGENTS.md, Deciding), so this ADR asks the question. It builds nothing.

Recommended: option 1.

## Context

- `doctor`'s isolation probe (`claude.py` `probe_isolation`) starts one worker with the attempt's flags under the real `HOME`. It reads the init event and fails when a personal plugin, an MCP server or a hook reaches the worker. The init event does not list instructions, so a personal `CLAUDE.md` is not checked (the function's docstring says so).
- A worker's personal instructions are `$HOME/.claude/CLAUDE.md`. The live test `tests/workers/test_live_smoke.py::test_a_real_worker_does_not_load_a_personal_claude_md` writes a sentinel there under a throwaway `HOME` and checks that the reply does not carry it. On 2026-11-26 the reply carried the sentinel when user settings were added to the flags, so the method detects a leak.
- The existing probe cannot carry that sentinel. A sentinel needs a `HOME` that the probe controls. A throwaway `HOME` also hides the owner's real plugins, MCP servers and hooks, which are the things the probe checks. #477 first assumed one call could do both. The round plan of 2026-12-23 (box D) found that it cannot.
- Module 9 row `2026-11-22-owner-calls D2 always-full` (L689): doctor runs the `srt` canary, the Claude sandbox canary and the isolation probe on every run, "and the cost is two short calls (20 s measured on 2026-11-22)". Its Not chosen cell rejects "the model calls only with an option".
- `CheckResult` (`types.py`) has `name`, `ok`, `detail` and `hint`. It cannot say "not checked". A skipped check reads as passed or as failed.

## Options considered

1. **A second probe call on every `doctor` run (recommended).** It uses a throwaway `HOME` that holds only a sentinel `CLAUDE.md`, with the `ANTHROPIC_*` variables passed through as the live test does, and it fails when the reply carries the sentinel. It runs only when the Claude check passes, as the other two calls do.
   - For: it follows the row's reason ("a sandbox that stopped working is found at once"). A Claude Code release that loads user instructions despite `--setting-sources project` is found on the next `doctor` run. L322 can be ticked.
   - Against: a third short call on every `doctor` run, not measured yet (the row measured 20 s for all five checks). It amends the row's "two short calls". A login kept under the real `HOME` rather than in `ANTHROPIC_*` variables does not reach the throwaway `HOME`; the build checks this and says in module 9 how such a machine is probed.
2. **Opt-in: `doctor --deep` runs the second probe.** Without the flag, the check shows "personal instructions: not checked".
   - For: no spend on a normal `doctor` run.
   - Against: it reopens the row's Not chosen cell ("the model calls only with an option"). `CheckResult` needs a way to say "not checked", which is a change to a shared type. A leak stays unseen until someone passes the flag.
3. **No live check in `doctor`.** L322 is reworded to what is proven: the attempt's argv carries `--setting-sources project` (a unit test), and a real worker under that flag does not load a personal `CLAUDE.md` (the live smoke test). #477 is closed.
   - For: no spend and no row change.
   - Against: it narrows an acceptance criterion, which changes scope. A Claude Code release that changes how instructions load is found only when someone runs the live smoke test by hand.

## Why

Option 1 is the owner's earlier choice applied to one more check: always run the check, and pay a short call to find a broken sandbox at once. Option 3 is the cheapest. It is a fair choice if the owner thinks the flag is safe enough, because the plugin and hook checks already watch the same `--setting-sources` flag. They do this only when the owner has a personal plugin or hook. Option 2 costs a shared-type change and reopens what the row rejected. Only the owner can weigh spend against detection.

## Consequences

- Option 1: the fold adds a module 9 row with Id `2026-12-23-doctor-checks-personal-claude-md`. It changes the L689 row's "two short calls" to three, and the L689 row's Why keeps its measured 20 s, marked as before this row. #477 is built: a second function in `claude.py` (or a second step in `probe_isolation`), its stub test, `doctor`'s list in `api.py`, and the module 9 and drivers specs. L322 is ticked after a live `doctor` run.
- Option 2: the same new row, plus a change to the L689 row's Not chosen cell and to `CheckResult` in `types.py` and in `shared-contracts`. Both doctor front ends (`factory_engine/cli.py`, `factory_launcher/cli.py`) get the flag.
- Option 3: the new row says that `doctor` does not check instructions and why. L322's criterion is reworded and ticked from the two tests. #477 is closed as not planned.
- Until it is answered, #477 stays open and parked, and L322 stays unticked.

## Source

Issue #477 (`drift`, filed by the decision-sweep of 2026-12-22). Its "What happened" says the probe "already runs one real worker ... so a sentinel check adds no model call". The round plan `docs/plans/plaktoz-round-2026-12-23.md` (branch `plaktoz/round-2026-12-23`, box D) refutes that and parks #477 for this ADR.
