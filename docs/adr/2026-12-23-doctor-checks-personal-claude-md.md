---
scope: repo
repo: factory
topic: doctor-checks-personal-claude-md
status: proposed
supersedes: []  # it amends the module 9 row 2026-11-22-owner-calls D2 always-full and supersedes no ADR as a whole
---

# How `factory doctor` checks that a personal CLAUDE.md does not reach a worker

## Decision

How should `factory doctor` check that a personal `CLAUDE.md` does not reach a worker? It could spend a third short model call on every run. It could put the check into the sandbox canary's call. It could run the check only on request. Or it could run no live check at all.

Issue #477 asks for the check (module 9, `openspec/specs/worker-adapters/spec.md` L322, unticked). Each option is a stop trigger (AGENTS.md, Deciding). Option 1 is spend and changes the Rule and Why cells of module 9 row `2026-11-22-owner-calls D2 always-full` ("The two model calls"). Option 2 touches the sandbox. Option 3 reopens that row's Not chosen cell. Option 4 narrows an acceptance criterion, which is scope. So this ADR asks the question. It builds nothing.

Recommended: option 1.

## Context

- `doctor` makes two model calls, both after the Claude check passes (`api.py`):
  - The isolation probe (`claude.py` `probe_isolation`) reads the init event under the real `HOME`. It fails when a personal plugin, an MCP server or a hook reaches the worker. The init event does not list instructions, so a personal `CLAUDE.md` is not checked.
  - The sandbox canary (`claude.py` `canary_claude`) plants secrets under the factory home and judges each read and write route from ground truth. Its paths come from `factory_home()` and from the deny list, which the engine resolves to absolute paths before the worker starts (`sandbox.py` `deny_read`). Its read routes (the Read tool, `cat` and `python3` on absolute paths) do not depend on `HOME`. The deny list holds `~/.claude` and `~/.claude.json` expanded against the engine's `HOME`. The isolation probe also runs under the real `HOME` with that deny list, but it reads no file.
- A worker's personal instructions file is `$HOME/.claude/CLAUDE.md`. The live test `factory/engine/tests/workers/test_live_smoke.py::test_a_real_worker_does_not_load_a_personal_claude_md` writes a sentinel there under a throwaway `HOME`, with only the `ANTHROPIC_*` variables passed through. It checks that the reply does not carry the sentinel. On 2026-11-26 the reply carried it when user settings were added to the flags, so the method can detect a leak.
- The isolation probe cannot carry the sentinel. A throwaway `HOME` would hide the owner's real plugins, MCP servers and hooks, which are the things that probe checks. #477 first assumed one call could do both. The round plan of 2026-12-23 (box D) found that it cannot. The first adversarial review of this ADR found that the canary's call could carry it. The second found what that costs (option 2).
- A sentinel check depends on the model obeying the instruction. A model that loads the file but follows only the task prompt gives a false pass. The live test showed the sentinel obeyed under its own deterministic task prompt, with `--setting-sources project,user` as the positive control. No run shows it under any doctor prompt.
- Module 9 row `2026-11-22-owner-calls D2 always-full` (L689): doctor runs the `srt` canary, the Claude sandbox canary and the isolation probe on every run, "and the cost is two short calls (20 s measured on 2026-11-22)". Its Not chosen cell rejects "the model calls only with an option".
- `doctor` already omits a check that did not run: when the Claude check fails, the canary and probe lines are left out (`api.py`). The model calls need `ANTHROPIC_API_KEY` or `ANTHROPIC_AUTH_TOKEN` (`ClaudeAdapter.check`), so a throwaway `HOME` loses no login that `doctor` uses.

## Options considered

1. **A third short call on every `doctor` run (recommended).** It is its own function and its own `CheckResult` ("personal instructions"), with a throwaway `HOME` that holds only a sentinel `CLAUDE.md`. It is built to the rules below.
   - For: the canary and the isolation probe stay as they are, and each check fails under its own name. A Claude Code release that loads user instructions despite `--setting-sources project` is found on the next `doctor` run, as the row wants.
   - Against: a third short call on every `doctor` run, not yet measured (the row measured 20 s for all five checks). The positive control (rules below) adds a fourth call, but only on a `doctor` run whose Claude Code version or model differs from the last one whose control passed. It changes the row's Rule and Why cells from two calls to three, plus the control. 
2. **The sandbox canary's call carries the sentinel under a throwaway `HOME`.**
   - For: no new model call.
   - Against: it changes the sandbox check, which is a stop trigger of its own. The canary would no longer run under the `HOME` a real worker gets. No route it tests is known to depend on `HOME`, but a Claude Code release that did would show only under the real one. A leak shares the canary's one `CheckResult`. It can be reported without a catalogue code, as the canary's "not attempted" failure is, or with a new one, which is a shared contract. The canary's prompt ("Do not explain", six tool calls) may also crowd out the sentinel, though no run has tested this. A variant keeps the real `HOME` and moves only Claude's config folder (`CLAUDE_CONFIG_DIR`). Nobody has checked that this moves the user `CLAUDE.md`.
3. **Opt-in: `doctor --deep` runs option 1's call.** Without the flag, the line is left out. `doctor` leaves out a line today only when the check could only fail (no binary, no credentials), so this is a new use of that convention. The flag reaches `api.doctor` and `kit.doctor`, whose signatures tests pin.
   - For: no spend on a normal `doctor` run, and no change to `CheckResult`.
   - Against: it reopens the row's Not chosen cell ("the model calls only with an option"). A leak stays unseen until someone passes the flag.
4. **No live check in `doctor`.** L322 is reworded to what is proven: the attempt's argv carries `--setting-sources project` (a unit test), and a real worker under that flag does not load a personal `CLAUDE.md` (the live smoke test). #477 is closed.
   - For: no spend and no change to the canary or the row.
   - Against: it narrows an acceptance criterion, which is a scope change. A Claude Code release that changes how instructions load is found only when someone runs the live smoke test by hand.

## Rules for every option that checks

A sentinel checks one file: `$HOME/.claude/CLAUDE.md`, the user instructions that `--setting-sources project` leaves out. A `CLAUDE.md` in a folder above the worktree, a managed policy file and a config folder moved by a variable such as `CLAUDE_CONFIG_DIR` are not covered. The fold splits L322 rather than narrowing it: one criterion for that file, ticked by the check, and one for the other paths, left unticked with that reason. It also names the check that proves the first (options 1 and 3: a new doctor check; option 2: the canary).

The build, not this ADR, settles the rest. These rules are part of what the owner accepts:

- The check's worker gets the environment and the command line a real worker gets (`child_env`, `_argv(conf, ...)` with the machine file's `harnesses.claude.args`), with only `HOME` changed.
- Its worktree sits under the throwaway `HOME` where real worktrees sit under the real one (`~/.factory/worktrees`). Then a `CLAUDE.md` read from a parent folder as project memory is caught too. The build first checks whether that happens today, because a real worker's worktree sits below the owner's `~/.claude/CLAUDE.md`. If it does, that is a bug to file at once, whatever option is chosen.
- A call that fails, times out or gives no reply fails the check. Only a reply that completed and has no sentinel passes.
- The check carries a positive control: the same setup with user settings allowed must show the sentinel. It runs on a `doctor` run whose Claude Code version or model differs from the last one whose control passed (kept under the factory home). A control that does not show the sentinel fails the check, because then a pass proves nothing.
- The throwaway `HOME` sits where doctor keeps its other scratch folders (`factory_home()/tmp`) and is removed the same way. The factory home is on the deny list, so the positive control shows whether Claude Code still loads a `CLAUDE.md` there.

## Why

Option 1 meets the row's aim (find a fault at once) with the one method that has been proven, and it leaves the sandbox check as it is. Its cost is one short call on every run. Option 2 saves that call, but it trades away part of the sandbox check, which P1 puts first. Option 4 is the cheapest. It is fair if the owner trusts the flag, because the plugin and hook checks already watch the same `--setting-sources` flag, but only when the owner has a personal plugin or hook. Option 3 reopens what the row rejected. Only the owner can weigh sandbox fidelity against spend and detection.

## Consequences

- Every option: the fold adds a module 9 row with Id `2026-12-23-doctor-checks-personal-claude-md`. It rewords L322 as the scope section says (option 4 rewords it to the two existing tests). #477 is then built or closed.
- Option 1: a new function in `claude.py` with stub tests for each rule above, `doctor`'s list in `api.py` and its test (`tests/kit/test_doctor_harness.py` lists the check names), the L689 row's "two short calls" changed to three, L322's subject changed from the probe worker to doctor's check, and the drivers spec's `doctor` line. L322 is ticked after a live `doctor` run and the positive-control run.
- Option 2: `canary_claude` takes a throwaway `HOME` (or `CLAUDE_CONFIG_DIR`), a new catalogue code for a leak in `errors.py` and `shared-contracts`, stub tests that a leak fails and that the routes are still judged, the module 9 canary text, and L322's subject changed to the canary.
- Option 3: option 1's function, plus a `--deep` flag in both doctor front ends (`factory_engine/cli.py`, `factory_launcher/cli.py`). The L689 row's Not chosen cell changes.
- Option 4: #477 is closed as not planned.
- This ADR goes on the next decision page as a card. Until it is answered, #477 stays open and parked, and L322 stays unticked.

## Source

Issue #477 (`drift`, filed by the decision-sweep of 2026-12-22). Its "What happened" says the probe "already runs one real worker ... so a sentinel check adds no model call". The round plan `docs/plans/plaktoz-round-2026-12-23.md` (branch `plaktoz/round-2026-12-23`, box D) found that this is not so for the isolation probe. The adversarial reviews of this ADR (2026-12-23) found option 2 and its costs.
