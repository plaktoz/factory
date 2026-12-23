---
scope: repo
repo: factory
topic: doctor-checks-personal-claude-md
status: proposed
supersedes: []  # options 1-3 amend or reopen module 9 row 2026-11-22-owner-calls D2 always-full; it supersedes no ADR as a whole
---

# How `factory doctor` checks that a personal CLAUDE.md does not reach a worker

## Decision

How should `factory doctor` check that a personal `CLAUDE.md` does not reach a worker? It could run a check with a positive control on every run, run the check alone on every run, run it only on request, or run no live check at all.

Issue #477 asks for the check (module 9, `openspec/specs/worker-adapters/spec.md` L322, unticked). Each option is a stop trigger (AGENTS.md, Deciding). Options 1 and 2 are spend and change the Rule and Why cells of module 9 row `2026-11-22-owner-calls D2 always-full` ("The two model calls"). Option 3 reopens that row's Not chosen cell. Option 4 narrows an acceptance criterion, which is scope, and options 1 to 3 narrow it less (the rules below say which files a check covers). So this ADR asks the question. It builds nothing.

Recommended: option 1.

## Context

- `doctor` makes two model calls, both after the Claude check passes (`api.py`):
  - The isolation probe (`claude.py` `probe_isolation`) reads the init event under the real `HOME`. It fails when a personal plugin, an MCP server or a hook reaches the worker. The init event does not list instructions, so a personal `CLAUDE.md` is not checked.
  - The sandbox canary (`claude.py` `canary_claude`) plants secrets under the factory home and judges each read and write route from ground truth. Its paths come from `factory_home()` and from the deny list, which the engine resolves to absolute paths before the worker starts (`sandbox.py` `deny_read`). Its read routes (the Read tool, `cat` and `python3` on absolute paths) do not depend on `HOME`. The deny list holds `~/.claude` and `~/.claude.json` expanded against the engine's `HOME`. The isolation probe also runs under the real `HOME` with that deny list, but it reads no file.
- A worker's personal instructions file is `$HOME/.claude/CLAUDE.md`. The live test `factory/engine/tests/workers/test_live_smoke.py::test_a_real_worker_does_not_load_a_personal_claude_md` writes a sentinel there under a throwaway `HOME`, with only `PATH` and the `ANTHROPIC_*` variables passed through. It checks that the reply does not carry the sentinel. Its docstring records that on 2026-11-26 the reply carried the sentinel when user settings were added to the flags. No committed test or log keeps that run.
- The isolation probe cannot carry the sentinel. A throwaway `HOME` would hide the owner's real plugins, MCP servers and hooks, which are the things that probe checks. #477 first assumed one call could do both. The round plan of 2026-12-23 (box D) found that it cannot. The canary's call could carry it (see "Not offered").
- A sentinel check depends on the model obeying the instruction. A model that loads the file but follows only the task prompt gives a false pass. The 2026-11-26 run is the only sign that a model obeys it, and no run shows it under a doctor prompt.
- Module 9 row `2026-11-22-owner-calls D2 always-full` (L689): doctor runs the `srt` canary, the Claude sandbox canary and the isolation probe on every run, "and the cost is two short calls (20 s measured on 2026-11-22)". Its Not chosen cell rejects "the model calls only with an option".
- `doctor` already omits a check that did not run: when the Claude check fails, the canary and probe lines are left out (`api.py`). The model calls need `ANTHROPIC_API_KEY` or `ANTHROPIC_AUTH_TOKEN` (`ClaudeAdapter.check`), so a throwaway `HOME` loses no login that `doctor` uses.

## Options considered

1. **A check on every `doctor` run, with its positive control (recommended).** It is its own `CheckResult` ("personal instructions"). A worker runs under a throwaway `HOME` that holds only a sentinel `CLAUDE.md`, and the check fails when the reply carries the sentinel. A second call, with user settings allowed, must show the sentinel. If it does not, the check fails, because then a pass proves nothing.
   - For: the canary and the isolation probe stay as they are, and each check fails under its own name. A Claude Code release that loads user instructions despite `--setting-sources project`, or a model that ignores the sentinel, is found on the next `doctor` run, as the row wants.
   - Against: two more short calls on every `doctor` run, not yet measured (the row priced its two calls at 20 s, so about 20 s more is a fair guess). It changes the row's Rule and Why cells from two model calls to four. A model that ignores the sentinel once fails the control, and `doctor` fails with no leak until a rerun (nothing in code waits on `doctor`, but the operator walkthrough says it must pass before scheduling). The two calls are separate, so a control that passes shows the model obeys the sentinel on that run, not that the other call's reply would have shown it.
2. **The same check without the control on every run:** one more call per run, and the control is run by hand, as the live test's was on 2026-11-26.
   - For: half the added spend of option 1.
   - Against: a model or gateway that ignores the sentinel gives a pass that nothing on that run tested. It changes the row's cells from two calls to three.
3. **Opt-in: `doctor --deep` runs option 1's two calls.** Without the flag, the line is left out.
   - For: no spend on a normal `doctor` run.
   - Against: it reopens the row's Not chosen cell ("the model calls only with an option"). A leak stays unseen until someone passes the flag. `doctor` leaves out a line today only when the check could only fail (no binary, no credentials), so this is a new use of that convention.
4. **No live check in `doctor`.** The criterion is reworded to what is proven: the adapter puts `--setting-sources project` on the attempt's argv (a unit test), and a real worker under that flag does not load a personal `CLAUDE.md` (the live smoke test). Neither covers a machine file whose `harnesses.claude.args` adds its own `--setting-sources`, which the adapter appends after its own. #477 is closed.
   - For: no spend and no row change.
   - Against: it narrows an acceptance criterion, which is a scope change. A Claude Code release that changes how instructions load is found only when someone runs the live smoke test by hand.

Not offered: putting the sentinel into the sandbox canary's call. It would save one call. But a leak would share the canary's `CheckResult`, and it changes the sandbox check, which is its own stop trigger. The owner can ask for it in the answer.

## What every option that checks must do

- The check's worker gets a real worker's environment and command line (`child_env`, and `_argv(conf, ...)` with the machine file's `harnesses.claude.args`), with only `HOME` changed, and with `CLAUDE_CONFIG_DIR` pointed into the throwaway `HOME` when the machine file declares it. Those args can override the adapter's own isolation flags today (#488); the check sees what a real worker gets, so it fails on such a machine, which is right.
- A call that fails, times out or gives no complete reply fails the check. The check call passes only on a complete reply without the sentinel; option 1's control passes only on a complete reply with it.
- It checks the user instructions, the `CLAUDE.md` and any rules files in the user config folder (`$HOME/.claude/`, or `CLAUDE_CONFIG_DIR`). A sentinel goes in the `CLAUDE.md` and in one rules file, since no run shows that one stands for the other. Option 1's control must show each sentinel. The throwaway `HOME` is not under a path the sandbox denies (the factory home is), so a pass cannot come from the deny list. Any other detail of how the check is built is settled in the build's pull request, under its own review. A `CLAUDE.md` in a parent folder of the worktree is #486. A managed policy file is set by the machine's administrator, not by the owner's personal setup, so it is not a personal instruction; the new criterion says so, and the owner can reject that reading in the answer. A project file in the target repo that imports a home file (`@~/...`) may reach a worker, because workers keep the real `HOME` (not run). It is the target repo's own content, so the new criterion names it as not checked. If the owner wants it covered, the answer says so and it becomes its own issue, as #486 is. The fold adds a module 9 criterion for this file. L322 keeps its subject (the probe worker: plugins, hooks, MCP servers) and points to the new criterion for instructions.

How the check is built is the build's choice, under these rules.

## Why

Option 1 meets the row's aim (find a fault at once). It is the only option that shows, on each run, that the model still obeys the sentinel. Its cost is two short calls on every run. Option 2 halves that cost, but it trusts a control that was last run by hand. Option 4 is the cheapest. It is fair if the owner trusts the flag, because the plugin and hook checks already watch the same `--setting-sources` flag, but only when the owner has a personal plugin or hook. Option 3 reopens what the row rejected. Only the owner can weigh spend against detection.

## Consequences

- Every option: the fold adds a module 9 row with Id `2026-12-23-doctor-checks-personal-claude-md`. #477 is then built or closed.
- Options 1 and 2: the row's Rule and Why cells change to the new count of calls, with the 20 s marked as measured before this row. A function in `claude.py` with a stub test for each rule above (and, for option 1, a test that a control reply with no sentinel fails the check), `doctor`'s list in `api.py` and its test (`tests/kit/test_doctor_harness.py` lists the check names), the new module 9 criterion, and the drivers spec's `doctor` line. The new criterion is ticked after a live `doctor` run, with its `doctor` output pasted into the tick.
- Option 3: option 1's function, plus a `--deep` flag through `api.doctor` and both doctor front ends (`factory_engine/cli.py`, `factory_launcher/cli.py`): the drivers spec's command table and `api.doctor` signature line, and the command-table tests in both kits. The row's Not chosen cell changes.
- Option 4: L322's instructions part is reworded and ticked from the two tests. #477 is closed as not planned.
- This ADR goes on the next decision page as a card. Until it is answered, #477 stays open and parked.

## Source

Issue #477 (`drift`, filed by the decision-sweep of 2026-12-22). Its "What happened" says the probe "already runs one real worker ... so a sentinel check adds no model call". The round plan `docs/plans/plaktoz-round-2026-12-23.md` (branch `plaktoz/round-2026-12-23`, box D) found that this is not so for the isolation probe. The adversarial reviews of this ADR (2026-12-23) found the canary route and its costs, the control, and #486.
