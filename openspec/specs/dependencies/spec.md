# dependencies Specification

## Purpose
Modules are built in five waves (0 to 4) after the shared contracts are frozen, and every module in a wave can be built at the same time against fakes of its upstream modules. The interface check below found 17 gaps; all are fixed in the module contracts above.

## Requirements

### Requirement: Bug-fix end to end with fakes, driven only through the CLI: issue, run, triage, approval through `factory deci
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Bug-fix end to end with fakes, driven only through the CLI: issue, run
- **CRITERION:** Bug-fix end to end with fakes, driven only through the CLI: issue, run, triage, approval through `factory decide`, one rework from verify, PR, human merge, cleanup. Cleanup means that after the merge the run is `done`, its run worktree is gone from disk and the `run_done` event is written. (test: factory/engine/tests/drivers/test_cli_end_to_end.py::test_a_bug_fix_run_that_starts_as_a_github_issue_is_synced_run_decided_merged_and_cleaned_up starts from a GitHub issue read by `factory sync` through a recorded `gh`, answers the propose stop with `factory decide`, reworks once from verify, merges as a person and checks the worktree is gone, `merged` and `run_done` once each, and the issue ends `factory:done` after `factory:needs-human`; ::test_a_bug_fix_run_with_one_rework_from_verify_ends_done_and_cleaned_up_after_the_human_merge runs the same chain from `add --type bug`. The new test fails with `Engine._tell_source` made a no-op and with `GitHubTracker.list_new` returning nothing, checked 2026-11-26)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/drivers/test_cli_end_to_end.py::test_a_bug_fix_run_that_starts_as_a_github_issue_is_synced_run_decided_merged_and_cleaned_up` passes
- **Test:** factory/engine/tests/drivers/test_cli_end_to_end.py::test_a_bug_fix_run_that_starts_as_a_github_issue_is_synced_run_decided_merged_and_cleaned_up

### Requirement: A small chore end to end with an explicit type auto-merges; the same chore typed by the triage LLM goes to hum
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A small chore end to end with an explicit type auto-merges; the same c
- **CRITERION:** A small chore end to end with an explicit type auto-merges; the same chore typed by the triage LLM goes to human review. (test: factory/engine/tests/engine/test_auto_merge_by_type_source.py::test_a_chore_with_an_explicit_type_is_merged_by_github_when_ci_turns_green runs a real chore through the engine to GitHub's auto-merge and `done`, and ::test_the_same_chore_typed_by_the_triage_model_is_left_for_a_person leaves it open with `auto.type_source` failed; with the `auto.type_source` rule forced to pass in `delivery.py`, the second test fails and the first still passes, checked 2026-11-26; both use `FakePullRequests`, so branch protection is not modelled, which module 13's own box covers)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_auto_merge_by_type_source.py::test_a_chore_with_an_explicit_type_is_merged_by_github_when_ci_turns_green` passes
- **Test:** factory/engine/tests/engine/test_auto_merge_by_type_source.py::test_a_chore_with_an_explicit_type_is_merged_by_github_when_ci_turns_green

### Requirement: Research end to end: read-only run, a branch only at delivery, report PR (1b, gates phase 1b, not 1a)
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Research end to end: read-only run, a branch only at delivery, report 
- **CRITERION:** Research end to end: read-only run, a branch only at delivery, report PR (1b, gates phase 1b, not 1a). (not ticked: no live research run yet. The workflow ships (`factory/workflows/research.yaml`, #474) and runs end to end against the fakes (factory/engine/tests/engine/test_research_run.py::test_a_research_run_gathers_each_question_and_delivers_one_report_pull_request), but a live run needs a repo whose `gather` stage names an MCP source server, since the worker has no web tool, and it opens a real report pull request; none has been run)
- **WHEN** the module is built
- **THEN** this criterion is met
- **Test:** none, because no live research run yet: the fake run passes, and a live run needs a repo whose `gather` stage names an MCP source server and opens a real report pull request

### Requirement: Kill the engine mid-fix, then let the next tick resume it: only unfinished tasks run
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Kill the engine mid-fix, then let the next tick resume it: only unfini
- **CRITERION:** Kill the engine mid-fix, then let the next tick resume it: only unfinished tasks run. (test: factory/engine/tests/engine/test_kill_and_resume.py::test_the_engine_a_tick_spawns_after_a_kill_finishes_the_run; a real engine child is SIGKILLed mid-worker, then a fresh engine process runs as the tick's spawn does; the tick's `spawn` is the subprocess here, not `tick` itself)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_kill_and_resume.py::test_the_engine_a_tick_spawns_after_a_kill_finishes_the_run` passes
- **Test:** factory/engine/tests/engine/test_kill_and_resume.py::test_the_engine_a_tick_spawns_after_a_kill_finishes_the_run

### Requirement: Two overlapping ticks: the second exits and no run starts twice
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Two overlapping ticks: the second exits and no run starts twice
- **CRITERION:** Two overlapping ticks: the second exits and no run starts twice. (test: factory/launcher/tests/test_tick_processes.py::test_a_tick_that_overlaps_a_running_tick_exits_at_once_and_the_run_starts_once, real processes: a first tick is held inside its spawn and holds the tick lock, the second returns `skipped_tick` and starts nothing; factory/launcher/tests/test_tick.py::test_two_ticks_in_a_row_do_not_start_a_run_twice)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_tick_processes.py::test_a_tick_that_overlaps_a_running_tick_exits_at_once_and_the_run_starts_once` passes
- **Test:** factory/launcher/tests/test_tick_processes.py::test_a_tick_that_overlaps_a_running_tick_exits_at_once_and_the_run_starts_once

### Requirement: Two repos on different kit versions on one dashboard (1a)
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Two repos on different kit versions on one dashboard (1a)
- **CRITERION:** Two repos on different kit versions on one dashboard (1a). (test: factory/launcher/tests/server/test_api_state.py::test_runs_from_two_repos_on_different_kits_show_on_one_page; two runs from two repos on kit `kit-v1` and `kit-v9` both appear in one state answer with their own repo key and kit hash)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/server/test_api_state.py::test_runs_from_two_repos_on_different_kits_show_on_one_page` passes
- **Test:** factory/launcher/tests/server/test_api_state.py::test_runs_from_two_repos_on_different_kits_show_on_one_page

### Requirement: A decision submitted on the dashboard page resumes the right run (1b, gates phase 1b, not 1a)
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A decision submitted on the dashboard page resumes the right run (1b, 
- **CRITERION:** A decision submitted on the dashboard page resumes the right run (1b, gates phase 1b, not 1a). (not ticked: phase 1b; in 1a the page shows the command only and answers go through `factory decide`, module 15 L100)
- **WHEN** the module is built
- **THEN** this criterion is met
- **Test:** none, because phase 1b; in 1a the page shows the command only and answers go through `factory decide`, module 15 L100

### Requirement: A live smoke test on Claude with `FACTORY_LIVE=1` (gates phase 1a): a seeded request passes every gate. (evide
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A live smoke test on Claude with `FACTORY_LIVE=1` (gates phase 1a): a 
- **CRITERION:** A live smoke test on Claude with `FACTORY_LIVE=1` (gates phase 1a): a seeded request passes every gate. (evidence, 2026-11-30: run `order-report-total-is-too-low-for-rows-o-9c2j3` on `plaktoz/test-adapters` (its branch `bugfix-seed` was merged into `main` as PR #73, merge commit `8a5a20f`, and then deleted), real Claude model, seeded `report_total` off-by-one; `type-resolved`, `repro-fails`, `make build`, `repro-now-passes`, `evidence-cites-code`, `scope-diff`, `helpers-ledger`, `no-blocking-findings`, `stage-report` and `test-report` all passed, and the run opened and merged PR #72, merge commit `7e197a3`, which is an ancestor of `main` through `8a5a20f` (checked 2026-11-30). The fix that made the `review` stage pass is factory PR #257, merge `00421ea`. Part A's adapter test ran on 2026-11-26.) The gates are those of the shipped `bug-fix` workflow, `factory/workflows/bug-fix.yaml`: the `type-resolved` check of `_triage.yaml`, then in `bug-fix.yaml` the commands `scripts/repro-fails.sh`, `make build` and `scripts/repro-now-passes.sh`, the checks `evidence-cites-code`, `scope-diff`, `helpers-ledger` and `no-blocking-findings`, and the schemas `stage-report` and `test-report`. (the adapter half: `factory/engine/tests/workers/test_live_smoke.py::test_one_real_attempt_parses_the_real_result`, 1 passed in 23.07 s on 2026-11-26 with `FACTORY_LIVE=1` through the gateway. The seeded run above is the bug-fix live run.)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_live_smoke.py::test_one_real_attempt_parses_the_real_result` passes
- **Test:** factory/engine/tests/workers/test_live_smoke.py::test_one_real_attempt_parses_the_real_result

### Requirement: Pilot (1a, gates phase 1a): a live run on one small `factory`-labelled chore issue that the owner writes and a
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Pilot (1a, gates phase 1a): a live run on one small `factory`-labelled
- **CRITERION:** Pilot (1a, gates phase 1a): a live run on one small `factory`-labelled chore issue that the owner writes and approves (owner decision 2026-11-24) in `plaktoz/test-adapters` ends with `scripts/check` exit 0 and waits at human merge review. In that run no model flag is sent, the attempt records the observed model, no `wip(...)` commit or task branch reaches the remote, and a worktree that is not clean is kept unless `cleanup_check` passes. (evidence, 2026-11-29, checked 2026-11-30: run `add-one-line-to-the-readme-saying-how-to-bs9as` on `plaktoz/test-adapters`, workflow `chore`, from issue #69 (labels `factory` and `chore`, written by `plaktoz`; request source `github`). The `rules`, `change` and `check` tasks passed their gates and `tasks/check/work/check.log` ends `== all checks passed`. `merge_evaluated` has `auto: false` (the chore workflow is not in `auto.workflows`, and CI was pending), the run opened PR #70, and the owner merged it by hand at 08:56:54Z; the run ended `done` and issue #69 `factory:done`. No model flag: every attempt's usage record has `model_requested: null`, and `claude.py` adds `--model` only when a model is set. Since issue #355 the engine sends the machine file's `harnesses.claude.model` or a stage routing model when one is set, so this clause holds on a machine that sets neither (test: factory/engine/tests/engine/test_harness_config.py::test_the_model_is_the_tasks_then_the_stage_routings_then_the_harness_default, the case with no model; test: factory/engine/tests/workers/test_claude_adapter.py::test_with_no_model_in_config_the_command_has_no_model_flag_and_models_come_from_modelusage). Observed model: the `change` attempt recorded `models: ["claude-advantage-assist"]`; the `rules` and `check` attempts are `command` harness and record `[]`. The wip commit `433badf` is on no remote ref, `origin/main` has no `wip(` commit, and the only remote branch of the run is its own, `add-one-line-to-the-readme-saying-how-to-bs9as`. The dirty-worktree clause was not shown live, because both task worktrees of this run were clean when read; it is covered by tests: factory/engine/tests/housekeeping/test_housekeeping.py::test_a_dirty_worktree_whose_check_fails_is_kept_and_reported, ::test_a_check_that_times_out_keeps_the_dirty_worktree and ::test_a_dirty_worktree_is_removed_when_the_check_exits_zero_in_it. The run's request ref reads `unknown/unknown#69`, which is a defect in how `factory sync` fills the ref and does not affect this box. The same checks on the `fix-the-typo-implmnted-in-the-readme-sta-or0lv` run (PR #71) pass too, but that run started from the command line, not an issue.)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_with_no_model_in_config_the_command_has_no_model_flag_and_models_come_from_modelusage` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_with_no_model_in_config_the_command_has_no_model_flag_and_models_come_from_modelusage

### Requirement: Stop an engine with SIGSTOP past the old 60-second limit while ticks run: no second engine starts. Kill it wit
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Stop an engine with SIGSTOP past the old 60-second limit while ticks r
- **CRITERION:** Stop an engine with SIGSTOP past the old 60-second limit while ticks run: no second engine starts. Kill it with SIGKILL: the next tick resumes it and any left-over worker is ended. (test: factory/launcher/tests/test_kill_then_tick.py::test_a_sigkilled_engine_is_resumed_by_the_tick_and_its_left_over_worker_is_ended; one test with real processes: an engine child runs `Engine.run` with a worker that leaves its own process group, SIGSTOP and two `tick` calls ten minutes on start nothing and the lock stays `live`, SIGKILL leaves the lock `stale`, the next `tick` returns `resumed` and its spawn starts a real engine child that finishes the fix (`interrupted` then `ok`), and the left-over group is gone; checked to fail with the group kill in `Engine._end_left_over_worker` removed. The SIGSTOP half alone: factory/launcher/tests/test_tick_processes.py::test_a_tick_starts_no_second_engine_for_a_stopped_engine_and_resumes_it_once_it_is_killed. The `tick` here is real, its `spawn` starts the engine child with fake workers, as `api.spawn_engine` would start the CLI with the Claude adapter)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_kill_then_tick.py::test_a_sigkilled_engine_is_resumed_by_the_tick_and_its_left_over_worker_is_ended` passes
- **Test:** factory/launcher/tests/test_kill_then_tick.py::test_a_sigkilled_engine_is_resumed_by_the_tick_and_its_left_over_worker_is_ended

### Requirement: Edit `factory/workflows/` in the main checkout while a run is active: the run keeps using its snapshot
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Edit `factory/workflows/` in the main checkout while a run is active: 
- **CRITERION:** Edit `factory/workflows/` in the main checkout while a run is active: the run keeps using its snapshot. (test: factory/engine/tests/engine/test_run_keeps_its_kit_snapshot.py::test_a_run_keeps_using_its_kit_snapshot_when_the_checkout_workflow_changes_mid_run; the `change` worker breaks the checkout's `chore.yaml` mid-run, and the run still reaches `awaiting_approval`; pointing the engine at the checkout instead fails it with a parse error)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_run_keeps_its_kit_snapshot.py::test_a_run_keeps_using_its_kit_snapshot_when_the_checkout_workflow_changes_mid_run` passes
- **Test:** factory/engine/tests/engine/test_run_keeps_its_kit_snapshot.py::test_a_run_keeps_using_its_kit_snapshot_when_the_checkout_workflow_changes_mid_run

### Requirement: Fail the GitHub stub for longer than one tick: the run is `retrying`, recovers when the stub does, and is bloc
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Fail the GitHub stub for longer than one tick: the run is `retrying`, 
- **CRITERION:** Fail the GitHub stub for longer than one tick: the run is `retrying`, recovers when the stub does, and is blocked only after `infra_wait_hours`. (test: factory/engine/tests/engine/test_github_outage.py::test_an_outage_puts_the_run_in_retrying_and_it_recovers_when_github_does; ::test_an_outage_blocks_the_run_only_after_infra_wait_hours; ::test_three_failed_tries_leave_the_run_waiting_and_the_next_pass_opens_the_pull_request_once; ::test_a_reviewer_request_that_fails_leaves_the_recorded_pull_request_alone_and_asks_on_the_next_pass; ::test_a_person_retries_a_run_blocked_by_an_outage_and_the_next_outage_starts_a_fresh_wait; ::test_a_wait_left_by_an_earlier_outage_does_not_block_a_later_one_at_once. The launcher table's `retrying` row starts an engine: factory/launcher/tests/test_tick.py. Suites read on the merged branch: engine 1283 passed, 2 skipped, 2 xfailed; launcher 218 passed)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_github_outage.py::test_an_outage_puts_the_run_in_retrying_and_it_recovers_when_github_does` passes
- **Test:** factory/engine/tests/engine/test_github_outage.py::test_an_outage_puts_the_run_in_retrying_and_it_recovers_when_github_does

## Design

# 20. Dependencies, interface check and implementation plan

Part of the [phase 1 design](../roadmap-phase-1/spec.md#shared-sections).

Modules are built in five waves (0 to 4) after the shared contracts are frozen, and every module in a wave can be built at the same time against fakes of its upstream modules. The interface check below found 17 gaps; all are fixed in the module contracts above.

*Diagram: Implementation waves, 0 to 4: which modules can be built together*

```mermaid
flowchart LR
  subgraph w0["Wave 0: freeze first"]
    a0["18 Contracts"]
    b0["18 Fakes"]
  end
  subgraph w1["Wave 1: foundations"]
    m3["3 Kit, config"]
    m6a["6A State store"]
    m7["7 Git, GitHub"]
    m10["10 Skills"]
    m14["14 Tokens"]
    m17a["17A Toolchains"]
  end
  subgraph w2["Wave 2: on wave 1"]
    m4["4 Intake"]
    m5["5 Workflows"]
    m8["8 Gates, rework"]
    m9["9 Workers"]
    m11["11 Human stops"]
    m12["12 Live view"]
    m17["17 Housekeeping"]
  end
  subgraph w3["Wave 3: integrators"]
    m13["13 Delivery"]
    m6b["6B Engine loop"]
    m15["15 Dashboard"]
  end
  subgraph w4["Wave 4: compose, test"]
    m16["16 Drivers"]
    e2e["E2E tests"]
  end
  w0 --> w1 --> w2 --> w3 --> w4
```

A module depends on earlier waves, or on a module in its own wave through that module's fake (14 on 6A, 10 on 17A). The dashboard (15) reaches 16 only by calling the launcher as a separate process, so it has no code dependency on it. The fakes from wave 0 let a team start before its upstream modules are finished. The table below gives every module's exact dependencies.

**Dependency map**

| Module | Depends on | Used by | Wave |
| --- | --- | --- | --- |
| 18 Shared contracts | — | all | 0 |
| 3 Kit and configuration | 18 | all | 1 |
| 6A State store | 3 | 4, 6B, 8, 11, 12, 13, 14, 15, 17 | 1 |
| 7 Git and GitHub | 3 | 4, 6B, 8 (scope check), 11, 13, 16, 17 | 1 |
| 10 Skills | 3, 17A | 4, 5, 6B, 9 | 1 |
| 14 Token tracking | 6A | 6B, 13, 15, 16 | 1 |
| 4 Intake and triage | 3, 6A, 7, 10 | 6B, 8 (check), 16 | 2 |
| 5 Workflows and plugins | 3, 8 (check names), 10, 17A | 6B, 16 | 2 |
| 8 Gates, errors, rework | 3, 18, 6A; checks by name from 4, 7, 9, 11, 17A | 6B | 2 |
| 9 Worker adapters | 3, 10 | 6B, 8 (check), 16 | 2 |
| 11 Human stops | 3, 6A, 7 | 6B, 8 (checks), 15, 16 | 2 |
| 12 Live view and steering | 6A | 6B, 15, 16 | 2 |
| 17 Housekeeping | 3, 6A, 7 | 6B, 16 | 2 |
| 13 Delivery | 3, 6A, 7, 14 | 6B, 16 | 3 |
| 6B Engine loop | 5, 6A, 7, 8, 9, 10, 11, 12, 13, 14, 17 | 16 | 3 |
| 15 Dashboard | 6A, 11, 12, 14; 16 for writes | — | 3 |
| 16 Drivers | all | — | 4, with the CLI skeleton started in wave 1 |
| 17A Language toolchains | 3 | 5, 6B, 8 (lint check), 10, 16 | 1 |

There are no import cycles:

- 5 uses only check names from 8. 8 imports check functions lazily by name.
- 11 returns outcomes instead of routing or starting engines.
- 15 calls the launcher as a separate process instead of importing it.

**Interface check: what each downstream module needs**

| # | Downstream needs | From | Finding | Fix in the contracts |
| --- | --- | --- | --- | --- |
| 1 | The request title to name the run before it exists | 4 → 6B | Gap: intake was a workflow stage that ran after the run was named | Normalization moved to pick-up; runs start at `_triage` |
| 2 | A workflow to run before triage has chosen one | 6B → 5 | Gap | `_triage.yaml` runs first with `workflow: null`; the chosen workflow is appended |
| 3 | Skill and check names to validate a workflow at load | 5 → 10, 8 | Gap: no lookup existed | `resolve_skill` (10) and `known_checks` (8, names only) |
| 4 | Skill shims in every worktree | 4, 6B → 10 | Gap: nobody generated them | `generate_shims` called by 6B when it creates the run worktree (after triage) and each task worktree |
| 5 | An engine started after a human answers | 11 → 6B | Gap: would create a cycle | 11 returns `Outcome`; `api.decide` calls `spawn_engine` (16) |
| 6 | Writes that respect each repo's kit version | 15 → 16 | Gap: the server imported the engine API | Server calls the launcher with `--json`; reads accept schema N and N-1 |
| 7 | Pull request state while no engine is alive | 16 → 13 | Gap | `tick` polls `watch_pr` (step 3) |
| 8 | An owner for each gate check | 8 → 4, 7, 9, 11 | Gap | Registry by name in 8; functions in the owning modules |
| 9 | Feedback, notes, progress and output schema in the prompt | 9 → 8, 12 | Gap: `TaskContext` lacked them | Fields added to `TaskContext` |
| 10 | Who writes usage records | 6B → 14 | Unclear | Adapters return tokens; 6B calls `start_attempt` and `finish_attempt` |
| 11 | Detecting stale runs from the scheduler | 16 → 6A | Gap | `lock_status` |
| 12 | Safe concurrent writes from the engine and the CLI | 16, 11 → 6A | Conflict with "only the engine writes state" | Lock holder writes `run.json`; any process appends events under a short lock; `abort` takes the lock briefly |
| 13 | Deny paths added by notes, in the scope check | 7 → 12 | Gap | Stored with the note, applied to task state by 6B, read by `check_scope_diff` |
| 14 | Data for conflict signals | 15, 6B → 7 | Gap | `conflict_signals`, written to `run.json` after each join |
| 15 | GitHub labels at `init` without making 3 depend on 7 | 3 → 7 | Layering problem | Moved to drivers: `init --github` composes 3 and 7 |
| 16 | Cleanup after join and merge | 6B → 17 | Gap | `cleanup_after_join`, `cleanup_after_merge` |
| 17 | A pull request reference on the run | 13, 17 → 6A | Gap | `Run.pr` added to the shared types |

**Re-check after moving run state to the factory home**

- **Removed:**
  - the registry and its functions (`registry_add`, `registry_remove`, `registry_list`)
  - the endpoints `POST` and `DELETE /api/register` and `POST /api/cleanup`
  - `factory dashboard --scan`
  - 4 and 16 no longer register runs
- **Added in 6A:** `factory_home`, `repo_key`, `find_run`, `list_runs`, `RunScanner`.
- **Added to the shared types:** `Run.repo_key`, `Run.repo_path`, and the `paths` block.
- **Added elsewhere:**
  - 7 writes `.factory-run.json` into each worktree it creates
  - 16 adds `factory where` and writes `tick.json`
- **Consumers checked:**
  - 4 needs `repo_key` and `init_run(home, ...)`
  - 15 needs `find_run`; it keeps its own run index instead of `RunScanner` (module 15, "How the dashboard finds runs")
  - 16 needs `list_runs`, `find_run` and `lock_status`
  - 17 needs `list_runs` and `paths`

  6A now provides all of these, and no new import cycle appears.
- **Breaks:**
  - A run can only continue while its repo exists, because its worktrees and branches belong to the repo; otherwise it is "repo missing".
  - Run ids must now be unique across the whole home.
  - Renaming a remote starts a new repo key unless `repo_key` is set in `factory.yaml`.

**Re-check after adding deterministic plugin tasks**

- 5 adds `RunSpec`, `os`, hooks and the plugin hash.
- 9 adds `CommandAdapter` and `plugin_runner`.
- 8 runs plugin checks in a separate process.
- 6B is unchanged, because every task still goes through `WorkerAdapter`.
- 6B gains one duty: running hooks after events, which it does through `CommandAdapter`.

No new dependency or import cycle appears.

**Re-check after adding toolchains, MCP servers and practice packs**

- **17A Language toolchains** is a new wave 1 module that depends only on 3. It is used by:
  - 5, for `tasks_from: languages`
  - 6B, for format after a worker stops and repo hooks at join
  - 8, for the `lint-clean` check
  - 10, which uses `detect` to choose practice packs
  - 16, for `lint` and `hooks`
- **9** gains `mcp` and `practices` in `TaskContext`, and renders MCP config per harness. It reads MCP settings from 3, and the servers allowed for each stage from the repo config.
- **10** gains `practice_packs`, which needs 17A's `detect`. Both are wave 1, so 10 codes against a fake `detect` until 17A lands.

No import cycle appears. The dependency table and the waves drawing include 17A.

Every other consumed interface matches its provider's contract. Open risks that are not interface gaps:

- Impeccable's command names must be confirmed before pinning (5).
- CLI flags can change between releases, so the adapters check `--help` (9).

**Re-check after the review decisions**

- **6A** takes the OS file lock (`acquire_lock` loses `stale_after_s`; heartbeats are display only), records `kit_hash` and `infra_wait` in `Run`, and `RunStatus` gains `retrying`.
- **7** gains `snapshot_kit`, task branches that start from their dependencies, and a join that applies each task's own change. It needs nothing new from 3.
- **4** calls `snapshot_kit` in `create_run`, and the worktree, branch and shims now wait for the end of triage.
- **11** keys decision files by stage and visit; `request`, `record`, `evaluate`, `reopen` and `render_page` gain `visit`.
- **8** classifies a non-zero `cmd` exit as a check failure, and `route` can return a wait.
- **9** gains the threat model and the isolation from your own setup, and `doctor` gains a probe worker.
- **10** has no upstream dependency in the built-in stage map.
- **15** requires a session token; the 1a dashboard is read-only.
- **16** starts a run's engine from its kit snapshot, and `tick` handles `retrying`.
- **17** deletes unused kit snapshots.

No new dependency and no import cycle appear. `snapshot_kit` sits in 7, which 4 already depends on, so 3 stays free of git.

**Implementation plan**

- **Phases.** Build each wave for phase 1a first, then add the phase 1b items from the Phase split table in [section 1](../roadmap-phase-1/spec.md#1-overview).
- **Wave 0.** Freeze [section 18](../shared-contracts/spec.md): shared types, JSON Schemas, error codes, exit codes, and the fakes `FakeWorkerAdapter`, `FakeTracker`, `FakePullRequests` and `FakeClock`.
- **Waves 1 to 3.** Each team builds one module to its contract and passes its own acceptance criteria against upstream fakes. A module is done when its criteria pass and its public functions match the contract signatures, which a contract test in `tests/contracts` checks.
- **Wave 4.** Drivers compose everything, then the integration tests below run.

The pilot starts in phase 1a with one chore or bug-fix issue and a human merge. Feature work follows in 1b. The pilot run is also one of the boxes that phase 1a needs before it is done (see the integration tests below).

**Integration tests** (owned by 16, run after wave 4)

**Phase 1a is done when every integration box tagged 1a, or tagged for no phase, is ticked, live runs included** (owner decision, 2026-11-26, `2026-11-26-phase-1a-done-needs-every-box`): the live smoke test and the pilot run on a real repo count, and so do the end-to-end tests that need no login. A box tagged 1b (research end to end, and a decision submitted on the dashboard page) does not gate 1a; it gates phase 1b. A box stays unticked until it has a test or a recorded run on its line (`criteria.py` checks this). Until every such box is ticked, phase 1a is not done, and nothing may call it done.

The boxes below cover a crash (the two kill-and-resume boxes), overlapping ticks and a GitHub outage. Failures they do not cover are defined in their modules: a sandbox that is unavailable fails closed (module 9, "Threat model and isolation", `failIfUnavailable`), and the error classes of worker, infrastructure, gate and human errors are in module 8. A usage record that cannot be written stops the attempt before the worker starts, or leaves it `started` for the next resume to close, with no count (module 14, "Failure behaviour").



## Decisions

A row changes only through a new `proposed` ADR in `docs/adr/`. To read a folded ADR in full, see `docs/adr/README.md`; the Id cell is the file name without `.md`.

| Rule | Why | Not chosen | Id |
| --- | --- | --- | --- |
| Build phase 1a, the walking skeleton, first. Phase 1b adds the rest. | The owner's reason is not recorded. | No other option is recorded. | `2026-11-14-phase-1a-walking-skeleton-first` (D10) |
| The pilot starts in phase 1a with one chore or bug-fix issue and a human merge. Feature work follows in 1b. | The riskiest assumptions are the repo constraints, and a chore tests them cheaply. | `after-1b`: wait for phase 1b and start with a feature task. | `2026-11-14-pilot-starts-in-phase-1a` (P3) |
| Phase 1a is done only when every integration box tagged 1a, or tagged for no phase, is ticked, live runs included: the live smoke test and the pilot count. A box tagged 1b gates phase 1b. Owner decision, 2026-11-26, chosen against the recommendation. | The owner wants 1a to mean the factory has run on a real repo, so a promise is not counted as done. The recommendation was to close 1a on the boxes a test can pass on this machine. | Only the boxes that run without the owner (1a would close before any real run). Call 1a done now (marks boxes moved that were never tested). | `2026-11-26-phase-1a-done-needs-every-box` (D1 every-box, decision page "Open items waiting on you") |
