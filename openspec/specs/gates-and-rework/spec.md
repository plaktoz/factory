---
module: 8
build_wave: "2"
---
# gates-and-rework Specification

## Purpose
The engine sorts every failure into one class, and each class has a fixed response. A failed gate routes the run back to an earlier stage with a feedback record. When retries or loops run out, the run is blocked and shown under Needs you.

## Requirements

### Requirement: Each failure type in the class table maps to exactly one handling type
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Each failure type in the class table maps to exactly one handling type
- **CRITERION:** Each failure type in the class table maps to exactly one handling type. (test: factory/engine/tests/engine/test_human_rework_and_reject.py::test_a_rework_answers_notes_reach_the_next_prompt_of_the_stage_it_goes_back_to, ::test_a_reject_answer_writes_no_feedback_record; factory/engine/tests/rework/test_rework.py::test_a_human_rework_writes_the_notes_as_a_feedback_record_in_each_target_task_folder, ::test_a_merge_conflict_follows_on_conflict_and_has_its_own_counter, ::test_the_error_kind_a_module_raises_is_what_classify_returns; factory/engine/tests/engine/test_verify_report.py::test_a_verify_stage_with_no_test_cases_blocks_the_run_and_names_the_missing_junit_files; factory/engine/tests/engine/test_max_interruptions.py; factory/engine/tests/engine/test_engine.py::test_kill_the_engine_mid_task_then_resume)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_human_rework_and_reject.py::test_a_rework_answers_notes_reach_the_next_prompt_of_the_stage_it_goes_back_to` passes
- **Test:** factory/engine/tests/engine/test_human_rework_and_reject.py::test_a_rework_answers_notes_reach_the_next_prompt_of_the_stage_it_goes_back_to

### Requirement: A `cmd` gate runs under `srt`; its exit code decides pass or fail, and a missing binary is a task error
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A `cmd` gate runs under `srt`; its exit code decides pass or fail, and
- **CRITERION:** A `cmd` gate runs under `srt`; its exit code decides pass or fail, and a missing binary is a task error. (test: factory/engine/tests/gates/test_gate_runner_real.py::test_a_cmd_gate_runs_a_real_command_through_command_adapter_when_no_runner_is_installed, ::test_a_real_command_that_exits_non_zero_fails_the_gate_and_returns_its_output, ::test_a_real_gate_command_that_is_not_installed_is_a_task_error_not_a_failed_gate, ::test_a_real_gate_command_cannot_read_the_factory_home; these install no stub, so the real `CommandAdapter` runs; they skip when `srt` or Node 22.12 is missing, and ran on this machine with both present. The stubbed exit-code and missing-binary cases are also in `factory/engine/tests/gates/test_gates.py::test_a_cmd_gate_passes_on_exit_0_and_fails_on_any_other_exit`, `::test_a_missing_gate_binary_is_a_task_error_not_a_failed_gate`)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/gates/test_gate_runner_real.py::test_a_cmd_gate_runs_a_real_command_through_command_adapter_when_no_runner_is_installed` passes
- **Test:** factory/engine/tests/gates/test_gate_runner_real.py::test_a_cmd_gate_runs_a_real_command_through_command_adapter_when_no_runner_is_installed

### Requirement: A verify stage whose tasks report 0 test cases blocks the run with a reason naming the missing JUnit files, an
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A verify stage whose tasks report 0 test cases blocks the run with a r
- **CRITERION:** A verify stage whose tasks report 0 test cases blocks the run with a reason naming the missing JUnit files, and opens no pull request. (test: factory/engine/tests/engine/test_verify_report.py::test_a_verify_stage_with_no_test_cases_blocks_the_run_and_names_the_missing_junit_files; decision T1, 2026-11-17)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_verify_report.py::test_a_verify_stage_with_no_test_cases_blocks_the_run_and_names_the_missing_junit_files` passes
- **Test:** factory/engine/tests/engine/test_verify_report.py::test_a_verify_stage_with_no_test_cases_blocks_the_run_and_names_the_missing_junit_files

### Requirement: `factory skip <run> --gate no-test-results` passes the T1 block, logs `gate_skipped` and stops auto-merge; on
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `factory skip <run> --gate no-test-results` passes the T1 block, logs 
- **CRITERION:** `factory skip <run> --gate no-test-results` passes the T1 block, logs `gate_skipped` and stops auto-merge; on any other block it is refused and the run stays blocked. (test: factory/engine/tests/engine/test_t1_skip.py::test_a_skip_passes_the_zero_test_block_for_a_repo_with_no_tests; ::test_the_t1_skip_is_refused_when_the_run_is_blocked_by_anything_else; ADR 2026-11-17-t1-skip-is-a-named-block-skip)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_t1_skip.py::test_a_skip_passes_the_zero_test_block_for_a_repo_with_no_tests` passes
- **Test:** factory/engine/tests/engine/test_t1_skip.py::test_a_skip_passes_the_zero_test_block_for_a_repo_with_no_tests

### Requirement: Gates stop at the first failure and return the output tail
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Gates stop at the first failure and return the output tail
- **CRITERION:** Gates stop at the first failure and return the output tail. (test: factory/engine/tests/gates/test_gates.py::test_gates_run_in_order_and_stop_at_the_first_failure; factory/engine/tests/gates/test_gates.py::test_a_failing_gate_returns_the_output_tail_of_the_last_200_lines)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/gates/test_gates.py::test_gates_run_in_order_and_stop_at_the_first_failure` passes
- **Test:** factory/engine/tests/gates/test_gates.py::test_gates_run_in_order_and_stop_at_the_first_failure

### Requirement: A feedback record holds the gate, exit code, failing test names and changed files, all taken from command outp
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A feedback record holds the gate, exit code, failing test names and ch
- **CRITERION:** A feedback record holds the gate, exit code, failing test names and changed files, all taken from command output. (test: factory/engine/tests/gates/test_gates.py::test_feedback_fields_come_from_the_command_output_and_git; factory/engine/tests/rework/test_rework.py::test_a_feedback_record_holds_gate_exit_code_failing_tests_and_changed_files)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/gates/test_gates.py::test_feedback_fields_come_from_the_command_output_and_git` passes
- **Test:** factory/engine/tests/gates/test_gates.py::test_feedback_fields_come_from_the_command_output_and_git


### Requirement: A feedback write that repeats an earlier one adds nothing, and a different answer on the same route and loop is written
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A repeat is the same record in every field but its time; a different answer on the same loop is written
- **CRITERION:** A feedback record is a repeat of one already in the task's folder only when it equals it in every field but its time, so a retry after a partial write adds nothing, while two different answers on the same route and loop (a rework, then a question; a question, then a gate retry) are both written (tests: factory/engine/tests/rework/test_feedback_retry.py::test_a_rebuilt_human_answer_with_a_later_time_is_still_one_record, ::test_two_different_human_answers_at_the_same_route_and_loop_are_both_written, ::test_a_question_and_a_gate_retry_of_the_same_loop_are_both_written_to_the_architect, ::test_a_track_route_and_a_shared_route_at_the_same_loop_both_reach_the_track; #476 eighth to eleventh reviews).
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/rework/test_feedback_retry.py::test_a_rebuilt_human_answer_with_a_later_time_is_still_one_record` passes
- **Test:** factory/engine/tests/rework/test_feedback_retry.py::test_a_rebuilt_human_answer_with_a_later_time_is_still_one_record

### Requirement: `route` resets the target stage and every later stage, and leaves earlier stages done
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `route` resets the target stage and every later stage, and leaves earl
- **CRITERION:** `route` resets the target stage and every later stage, and leaves earlier stages done. (test: factory/engine/tests/rework/test_rework.py::test_route_resets_the_target_stage_and_every_later_stage_and_leaves_earlier_stages_done)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/rework/test_rework.py::test_route_resets_the_target_stage_and_every_later_stage_and_leaves_earlier_stages_done` passes
- **Test:** factory/engine/tests/rework/test_rework.py::test_route_resets_the_target_stage_and_every_later_stage_and_leaves_earlier_stages_done

### Requirement: Loop counters survive an engine restart
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Loop counters survive an engine restart
- **CRITERION:** Loop counters survive an engine restart. (test: factory/engine/tests/rework/test_rework.py::test_loop_counters_survive_an_engine_restart)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/rework/test_rework.py::test_loop_counters_survive_an_engine_restart` passes
- **Test:** factory/engine/tests/rework/test_rework.py::test_loop_counters_survive_an_engine_restart

### Requirement: A task whose artifact fails its stage's schema gate is retried as a new attempt with the gate's message as a f
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A task whose artifact fails its stage's schema gate is retried as a ne
- **CRITERION:** A task whose artifact fails its stage's schema gate is retried as a new attempt with the gate's message as a feedback record (`<from>-to-<same stage>`, loop = the failed attempt), and the bad artifact is removed so the next attempt cannot pass on it. When `retries` run out the run is blocked at that stage with the gate's message, and the gate runs once per attempt, never again on the same file. (test: factory/engine/tests/engine/test_schema_gate_retries_the_task.py::test_an_artifact_that_fails_its_schema_gets_a_new_attempt_with_the_gate_message_as_feedback, ::test_a_schema_gate_that_keeps_failing_blocks_the_run_when_retries_run_out, ::test_with_no_retries_one_bad_artifact_blocks_the_run_at_once)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_schema_gate_retries_the_task.py::test_an_artifact_that_fails_its_schema_gets_a_new_attempt_with_the_gate_message_as_feedback` passes
- **Test:** factory/engine/tests/engine/test_schema_gate_retries_the_task.py::test_an_artifact_that_fails_its_schema_gets_a_new_attempt_with_the_gate_message_as_feedback

### Requirement: A rate-limit error is retried by `with_backoff` and never counts against task retries
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A rate-limit error is retried by `with_backoff` and never counts again
- **CRITERION:** A rate-limit error is retried by `with_backoff` and never counts against task retries. (test: factory/engine/tests/rework/test_rework.py::test_a_rate_limit_is_retried_by_backoff_and_never_counts_against_task_retries)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/rework/test_rework.py::test_a_rate_limit_is_retried_by_backoff_and_never_counts_against_task_retries` passes
- **Test:** factory/engine/tests/rework/test_rework.py::test_a_rate_limit_is_retried_by_backoff_and_never_counts_against_task_retries

### Requirement: Three failed tries put the run in `retrying` with the operation and start time in `run.json`; the next tick tr
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Three failed tries put the run in `retrying` with the operation and st
- **CRITERION:** Three failed tries put the run in `retrying` with the operation and start time in `run.json`; the next tick tries again and clears the state on success; after `infra_wait_hours` the run is blocked with an attention item. (test: factory/engine/tests/rework/test_rework.py::test_three_failed_tries_put_the_run_in_retrying_with_the_operation_and_start_time; factory/engine/tests/rework/test_rework.py::test_the_next_tick_tries_again_and_clears_the_state_on_success; factory/engine/tests/rework/test_rework.py::test_after_infra_wait_hours_the_run_is_blocked_with_an_attention_item; the same states driven through the engine at delivery: factory/engine/tests/engine/test_github_outage.py, six tests)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/rework/test_rework.py::test_three_failed_tries_put_the_run_in_retrying_with_the_operation_and_start_time` passes
- **Test:** factory/engine/tests/rework/test_rework.py::test_three_failed_tries_put_the_run_in_retrying_with_the_operation_and_start_time

### Requirement: A feedback write that fails with an `OSError` waits as `retrying` with the operation named and no loop counted
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A feedback write that fails with an `OSError` waits as `retrying` with
- **CRITERION:** A feedback write that fails with an `OSError` waits as `retrying` with the operation named and no loop counted; the next pass writes one record in each task folder and reruns the stage; after `infra_wait_hours` the run is blocked; a schema failure still raises. (test: factory/engine/tests/engine/test_feedback_write_outage.py::test_a_feedback_write_that_fails_partway_waits_as_retrying_and_the_next_pass_routes_once; ::test_a_feedback_write_outage_blocks_the_run_only_after_infra_wait_hours_and_saves_no_route; ::test_a_schema_failure_in_the_feedback_record_still_raises_and_does_not_wait; ::test_a_human_rework_whose_feedback_write_fails_keeps_its_route_and_routes_on_the_next_pass; ::test_a_red_ci_feedback_write_that_fails_waits_and_the_next_pass_routes_once)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_feedback_write_outage.py::test_a_feedback_write_that_fails_partway_waits_as_retrying_and_the_next_pass_routes_once` passes
- **Test:** factory/engine/tests/engine/test_feedback_write_outage.py::test_a_feedback_write_that_fails_partway_waits_as_retrying_and_the_next_pass_routes_once

### Requirement: A gate, join, pre-push or red-CI rework whose feedback write failed is still routed when the next pass's check
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A gate, join, pre-push or red-CI rework whose feedback write failed is
- **CRITERION:** A gate, join, pre-push or red-CI rework whose feedback write failed is still routed when the next pass's check passes. The route is saved in `pending-route.json` (owner decision, 2026-11-25; section 18 unchanged), and the next pass applies it without running the check. (test: factory/engine/tests/engine/test_feedback_write_outage.py::test_a_gate_rework_whose_feedback_write_fails_is_still_routed_when_the_next_build_passes, ::test_a_red_ci_rework_whose_write_fails_is_still_routed_when_the_pull_request_reads_green, ::test_a_join_hook_that_fails_once_then_passes_is_still_routed_back_when_its_write_fails, ::test_a_pre_push_hook_that_fails_once_then_passes_is_still_routed_back_when_its_write_fails, ::test_a_saved_route_is_applied_once_however_many_passes_repeat_the_write, ::test_a_saved_route_is_not_applied_to_a_wait_on_another_operation; each fails on main or on the commit before its fix, checked by running it against that code)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_feedback_write_outage.py::test_a_gate_rework_whose_feedback_write_fails_is_still_routed_when_the_next_build_passes` passes
- **Test:** factory/engine/tests/engine/test_feedback_write_outage.py::test_a_gate_rework_whose_feedback_write_fails_is_still_routed_when_the_next_build_passes

### Requirement: `skip` passes only a gate marked `skippable: true`, requires a reason, logs `gate_skipped` and stops auto-merg
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `skip` passes only a gate marked `skippable: true`, requires a reason,
- **CRITERION:** `skip` passes only a gate marked `skippable: true`, requires a reason, logs `gate_skipped` and stops auto-merge; a gate not marked is refused and the run stays blocked. (test: factory/engine/tests/drivers/test_blocked_actions.py::test_skip_passes_a_skippable_gate_logs_the_reason_and_blocks_auto_merge; ::test_skip_refuses_a_gate_the_workflow_did_not_mark_skippable; ::test_skip_needs_a_reason; ::test_no_shipped_gate_is_skippable. Tested through `factory_engine.api`, not yet through the CLI, which module 16 has not built)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/drivers/test_blocked_actions.py::test_skip_passes_a_skippable_gate_logs_the_reason_and_blocks_auto_merge` passes
- **Test:** factory/engine/tests/drivers/test_blocked_actions.py::test_skip_passes_a_skippable_gate_logs_the_reason_and_blocks_auto_merge

### Requirement: `retry` queues the note on the blocked stage's tasks and returns the run to running without changing loop coun
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `retry` queues the note on the blocked stage's tasks and returns the r
- **CRITERION:** `retry` queues the note on the blocked stage's tasks and returns the run to running without changing loop counters; `goto` sends the run to an earlier stage and resets it; both refuse a run that is not blocked and a stage the workflow lacks. (test: factory/engine/tests/drivers/test_blocked_actions.py::test_retry_queues_the_note_and_moves_the_blocked_run_back_to_running; ::test_retry_refuses_a_run_that_is_not_blocked; ::test_goto_routes_a_blocked_run_to_an_earlier_stage_and_resets_it; ::test_goto_refuses_a_stage_the_workflow_does_not_have. Through `factory_engine.api` only)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/drivers/test_blocked_actions.py::test_retry_queues_the_note_and_moves_the_blocked_run_back_to_running` passes
- **Test:** factory/engine/tests/drivers/test_blocked_actions.py::test_retry_queues_the_note_and_moves_the_blocked_run_back_to_running

### Requirement: A repo hook failing on the join commit or push is classified as rework, with the hook output in the feedback r
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A repo hook failing on the join commit or push is classified as rework
- **CRITERION:** A repo hook failing on the join commit or push is classified as rework, with the hook output in the feedback record; a hook failing on a network or missing-tool error is classified as transient. (test: factory/engine/tests/engine/test_repo_hooks_route.py::test_a_failing_repo_hook_on_the_join_commit_routes_the_run_back_to_implement, ::test_a_join_hook_that_fails_on_a_missing_tool_waits_for_infrastructure_and_is_not_rework, ::test_a_failing_pre_push_hook_routes_the_run_back_to_rework_and_does_not_crash_the_tick, ::test_a_pre_push_hook_that_fails_on_a_missing_tool_waits_for_infrastructure_and_is_not_rework; factory/engine/tests/gitops/test_gitops.py::test_a_failing_repo_hook_on_the_join_commit_returns_the_hooks_output; factory/engine/tests/rework/test_rework.py::test_a_join_hook_failure_carries_its_output_into_the_feedback_record, ::test_a_join_hook_failing_on_a_network_or_missing_tool_error_is_transient_and_a_defect_is_rework)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_repo_hooks_route.py::test_a_failing_repo_hook_on_the_join_commit_routes_the_run_back_to_implement` passes
- **Test:** factory/engine/tests/engine/test_repo_hooks_route.py::test_a_failing_repo_hook_on_the_join_commit_routes_the_run_back_to_implement

### Requirement: A `cmd` task that exits non-zero on a stage with `on_fail` is a check failure routed through that edge
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A `cmd` task that exits non-zero is a check failure
- **CRITERION:** A `cmd` task that exits non-zero on a stage with `on_fail` is a check failure: it is not retried, and the run goes back through `on_fail` with `cmd_gate_result`'s feedback record, its failed tests read from the task's JUnit file. A missing binary, a timeout or a kill is a worker error as before, and a stage with no `on_fail` still blocks. (test: factory/engine/tests/engine/test_verify_routes_failed_tests.py::test_a_failed_test_in_verify_routes_back_through_on_fail_and_does_not_block)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_verify_routes_failed_tests.py::test_a_failed_test_in_verify_routes_back_through_on_fail_and_does_not_block` passes
- **Test:** factory/engine/tests/engine/test_verify_routes_failed_tests.py::test_a_failed_test_in_verify_routes_back_through_on_fail_and_does_not_block

### Requirement: On a `route: owning-tracks` edge a failed test reruns only the track that owns it, and a test no track owns blocks
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A failed test reruns only its owning track
- **CRITERION:** On a `route: owning-tracks` edge from a later stage, a failed test reruns only the track of the goto stage that owns it, by language and then by test file (G1); the other tracks keep their work, the loop is counted under `<stage>-><goto>:<track>` (G6), and only the owner gets the feedback record. A failed test neither step places blocks the run for the owner with its test file named, and counts no loop (G4). Several failed language tasks route together: every owning track reruns, and each gets one record of every failed test. A failed check does not stop the stage's pending tasks from starting, so every failure of the stage goes back in one loop. (test: factory/engine/tests/engine/test_verify_routes_failed_tests.py::test_on_an_owning_tracks_edge_a_failed_test_reruns_only_the_track_that_owns_its_file, ::test_two_failed_language_tasks_on_an_owning_tracks_edge_rerun_both_owning_tracks, ::test_by_language_a_failed_test_goes_to_the_one_track_that_changed_its_language, ::test_a_failed_test_whose_file_no_track_owns_blocks_for_the_owner_and_counts_no_loop, ::test_the_shipped_feature_verify_routes_a_failed_test_to_its_owning_track_only, ::test_at_concurrency_1_a_pending_verify_task_still_runs_after_the_first_fails_and_both_route_in_one_loop)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_verify_routes_failed_tests.py::test_on_an_owning_tracks_edge_a_failed_test_reruns_only_the_track_that_owns_its_file` passes
- **Test:** factory/engine/tests/engine/test_verify_routes_failed_tests.py::test_on_an_owning_tracks_edge_a_failed_test_reruns_only_the_track_that_owns_its_file

## Design

# 8. Module: gates, error handling and rework

Part of the [phase 1 design](../roadmap-phase-1/spec.md#module-map). Build wave: 2. Contracts and acceptance criteria are in this file; shared types are in [section 18](../shared-contracts/spec.md). Terms such as run, stage, task, attempt and rework are defined in the [glossary](../roadmap-phase-1/spec.md#2-glossary).

The engine sorts every failure into one class, and each class has a fixed response. A failed gate routes the run back to an earlier stage with a feedback record. When retries or loops run out, the run is blocked and shown under Needs you.

| Class | Examples | Engine response | Limit |
| --- | --- | --- | --- |
| Worker error | Crash, non-zero exit, timeout, no artifact, artifact fails its schema | Retry the same task from its last checkpoint as a new attempt | `retries` per task (default 2) |
| Infrastructure error | Git lock file, network, GitHub rate limit, disk full | Retry the operation with backoff (waits of 5 s and 30 s between three tries). The worker never sees it | 3 tries, then the run waits as `retrying` and each tick tries again until `infra_wait_hours` (default 6) pass, then blocked |
| Gate failure | Tests fail (a `cmd` task exits non-zero), scope violation, blocking review finding | Rework: route to `on_fail.goto` with a feedback record | `on_fail.max` loops per edge |
| Repo hook failure | A repo hook exits non-zero on the join commit, or stops the push (module 7) | Its output is read as the hook's: a network or missing-tool message (the transient patterns in `rework.py`) waits as `retrying`; any other output is rework, routed through the stage's `on_fail` with the output in the feedback record | As the gate row for rework; as the infrastructure row for transient |
| No test results | The verify stage's tasks report 0 test cases together: no JUnit file was written, or the files hold no test case | Blocked, with a reason naming the missing files, so no pull request opens. `factory skip <run> --gate no-test-results` passes it (a repo with no tests); a skip turns off auto-merge | None (owner decision T1; see Decisions) |
| Merge conflict at join | Two task branches change the same lines | Abort the merge, route to `on_conflict.goto` | `on_conflict.max` |
| Human rework | You answer rework at an approval | Route to `on_reject.goto` and write your notes into each task folder of that stage as a feedback record (`gate: "human"`, `exit_code: null`, empty lists, `notes`); logs `routed_back` | `on_reject` has no limit; the record shows the loop number. A stage with no `on_reject` blocks the run and writes nothing |
| Human reject | You answer reject | Run aborted | None |
| Engine crash | Process killed, machine asleep | On the next start, open attempts become interrupted and resume | Does not use retries; `max_interruptions` per task (a task key, an integer of 0 or more, default 3). A task fails when its `interrupted` attempts reach the value, so with the default the 3rd interruption fails it and two still resume. `0` fails it at the first crash |

**Rework, step by step** (verify fails in a bug-fix run)

1. Task `be-tests` (`make test-api`) exits non-zero. For a `cmd` task that is a check failure, so the stage's `on_fail` applies. The task is not retried. The engine logs `task_gate_failed` with the exit code (`engine.py` `_after_failed_attempt`), and the stage's routing builds the record with `cmd_gate_result` from that exit code, the task's `worker.log` and its JUnit file (`_failed_check`). A missing binary (`binary_missing`, or exit 127 with "command not found"), a timeout and a kill are not check failures: they are worker errors, retried up to `retries`. On a stage with no `on_fail` a failed `cmd` task blocks the run as before.
2. It writes a feedback record into the fix stage's task folders and logs `routed_back` with `verify->fix` loop 1 of 3.
3. Stages from fix onward reset to pending. Earlier stages stay done. The run branch keeps the commits of every stage that already passed, so fix continues from the current code rather than starting over. The one exception is the stage whose own gate failed: the engine resets the run branch to the commit before that stage's join, so a failed stage leaves no commits behind. This reset is built in module 6B and tested there (`test_a_failed_gate_resets_the_run_branch_to_its_pre_join_commit`). "Before that stage's join" is the parent of the join's first commit, so a stage that an engine crash cut short and a resumed engine joins again is undone whole (#431, `test_a_gate_that_fails_after_a_crash_resets_the_run_branch_to_before_the_join`). Here verify's join added only tests, so fix's commits stay and verify's join is undone. If fix's own gate had failed, fix's join would be undone and fix would start again from the code before it.
4. The fix worker's prompt includes the feedback record. It fixes the failing test, then verify runs again.
5. Verify fails again, and each failure routes back as loop 2, then loop 3 of 3. If verify fails a fourth time, the loop maximum is exceeded. The run becomes blocked, raises an attention item and notifies you.

```json
{
  "schema_version": 1,
  "from_stage": "verify", "to_stage": "fix", "loop": 1, "max": 3,
  "gate": "cmd: [make, test-api]", "exit_code": 1,
  "failed_tests": ["test_refresh_token_expired"],
  "output_tail": "last 200 lines of the gate output",
  "changed_files": ["services/api/auth.py"],
  "at": "2026-11-14T10:20:00+08:00"
}
```

Every field is extracted by code: the gate's exit code and output, JUnit XML for test names, `git diff --name-only` for changed files.

**`every-claim-has-source`** (built, #474, owner decision D2 2026-12-23). It reads every `report.md` of the run's task folders. A claim is a paragraph, a list item or a table body row, outside the Sources list (a heading whose words are exactly `Sources` or `References`), outside a section on what is unknown (a heading with the word `unknown` or `unknowns`), and outside a code fence. The heading is matched on its words, not as a substring, so a title or a section such as `## Resource costs` is checked. A report with no claim to check fails (`report.md: has no claim to check`). Each claim must cite a source: a number `[n]` that the Sources list defines as `[n] <address>`, or an address written out (a URL, or any address some gather note holds). Every address a claim cites must be the `address` of a source in a valid `source-notes` artifact of a task that wrote no `report.md` and is not the gate's own task, so the writer and the critic cannot vouch for their own citations. The gate fails with code `gate.sources`, and its output names each line: `report.md:<line>: cites no source: <claim>`, `cites [n], which the Sources list does not define`, or `cites <address>, which no gather task's source-notes holds`. A run with no `report.md` fails with `gate.no_artifact`. A failure is a rework (it goes along the stage's `on_fail`). Tests: `factory/engine/tests/gates/test_gates.py::test_a_heading_that_only_contains_a_skipped_word_is_still_checked`, `::test_a_heading_that_names_what_is_unknown_is_left_unchecked_in_the_singular_or_plural`, `::test_a_report_with_no_claim_fails`, `::test_a_short_gathered_word_in_a_claim_is_not_a_citation`, `::test_a_source_the_report_writer_recorded_itself_does_not_count`, `::test_the_source_check_passes_a_report_whose_every_claim_cites_a_gathered_source`, `::test_the_source_check_fails_an_uncited_claim_and_names_its_line`, `::test_the_source_check_fails_a_cited_address_that_no_source_notes_holds_and_names_it`, `::test_the_source_check_fails_a_number_the_sources_list_does_not_define`. A gathered address written out in a claim (not as a link) counts only when it is a path or a file name, with a `/` or a `.`, and only as a whole token, so a note of `docs` does not vouch for a claim that says "docs".

**Findings (built, E17, gap G5).** When the `no-blocking-findings` gate fails, the record also holds an optional `findings` list, one item per blocking finding with `file`, `line`, `rule`, `severity` and `message`. The gate puts the same list in its result's `details`, and `feedback_doc` copies it. The field is optional, so a record written before it still validates and `schema_version` stays 1. Other gates do not write `findings`: `lint-clean` keeps its findings in `output_tail` only, because its findings have no severity and may have no line. The worker's prompt lists each finding under its record as `Findings to fix:`, one line per finding (test: `factory/engine/tests/workers/test_prompt_and_ledger.py::test_the_prompt_shows_each_finding_of_a_feedback_record`; `factory/engine/tests/gates/test_gates.py::test_no_blocking_findings_puts_each_blocking_finding_in_details_with_its_message`; `factory/engine/tests/rework/test_rework.py::test_a_feedback_record_copies_the_gate_findings_and_validates`, `::test_lint_findings_stay_out_of_the_findings_list_so_a_lint_record_still_validates`; `factory/engine/tests/shared/test_schemas.py::test_a_feedback_record_with_findings_is_valid_and_one_without_still_is`). The router that reads the list (E14) is not built.

A human rework writes the same record. The fields a gate does not have hold the values the schema allows for none, and the operator's answer is in `notes`, an optional field that only a human rework sets. Empty notes still write the record, with `notes` as an empty string, so the worker sees that a person sent the stage back. A `reject` writes no record. Example of a human rework:

```json
{
  "schema_version": 1,
  "from_stage": "propose", "to_stage": "root-cause", "loop": 1, "max": 1,
  "gate": "human", "exit_code": null,
  "failed_tests": [], "output_tail": "", "changed_files": [],
  "at": "2026-11-24T10:20:00+08:00",
  "notes": "Keep the old token format; only the expiry check is wrong."
}
```

**When a run is blocked**, its decision file offers these options (a real block writes that file at the stage and visit its `run_blocked` event names, except a triage block with no workflow to retry; `factory/engine/tests/engine/test_blocked_run_writes_a_decision_file.py`), also available as commands:

- `factory retry <run> [--stage <s>] [--note "..."]` runs the stage again once more, with your note queued on each task of the stage. A failed task starts again with a fresh state. Loop counters do not change, and `run_retried` is logged.
- `factory goto <run> <stage>` routes the run to the blocked stage or any earlier one. That stage and every later stage start again. It takes no loop count, because a person chose the route, and `run_routed` is logged.
- `factory skip <run> --gate <id> --reason "..."` passes a gate marked `skippable: true` on the blocked stage. `<id>` is the gate's name as its results carry it (`cmd: [make, lint]`, `schema: stage-report` or the check name). A reason is required. It logs `gate_skipped` with the reason, marks the stage `skipped`, and the run can no longer be auto-merged. A gate not marked `skippable` is refused. One exception: `--gate no-test-results` passes the T1 block (no test results), which is not a gate in the workflow. It is accepted only when the run is blocked by T1 (`run_blocked` with code `gate.no_test_results`), and refused on any other block (ADR `2026-11-17-t1-skip-is-a-named-block-skip`).
- All three refuse a run that is not `blocked`.
- `factory abort <run>` stops the run, and housekeeping cleans it up.

**On the dashboard**

- The run row turns amber while reworking and red when blocked or failed.
- The stage strip draws the loop back, such as `verify → fix 1/3`.
- The run detail shows a failure panel with the gate, exit code, failing tests, output tail and a link to the feedback record.
- Blocked runs count toward Needs you.

**Module contract: 8 Gates, error handling and rework**

- **Depends on:**
  - 3: `validate`
  - 18: `Stage`, `GateSpec`, `OnFail` (in `types.py`)
  - 6A: `task_dir`, `append_event`
  - check providers resolved by name: 4 (`type-resolved`), 7 (`scope-diff`), 9 (`helpers-ledger`), 11 (`decision-approved`, `packet-hash-matches`)
- **Writes:** feedback records in `tasks/<task>/feedback/`; events `gate_passed`, `gate_failed`, `routed_back`, `run_blocked`.
- **CLI it backs:** none directly; used by 6B.

```python
# gates.py
def run_gates(gates: list[GateSpec], ctx: GateContext) -> list[GateResult]   # in order, stop at first failure
def known_checks() -> set[str]                                               # names only, no imports
def parse_junit(paths: list[Path]) -> TestReport
# checks.py: name -> "module:function", imported lazily when a gate runs
CHECKS = {"scope-diff": "gitops:check_scope_diff", "helpers-ledger": "prompt:check_helpers_ledger",
          "type-resolved": "triage:check_type_resolved", "decision-approved": "decisions:check_approved",
          "packet-hash-matches": "decisions:check_packet_hash", "no-blocking-findings": "gates:check_findings",
          "evidence-cites-code": "gates:check_evidence", "every-claim-has-source": "gates:check_sources",
          "lint-clean": "toolchains:check_lint_clean", "build-matches-stack": "decisions:check_build_stack"}
# rework.py
def classify(failure: FactoryError | AttemptResult | GateResult | JoinResult) -> ErrorKind
def with_backoff(fn: Callable[[], T], *, delays: tuple[int, ...] = (5, 30), clock: Clock) -> T
def build_feedback(run_dir: Path, *, from_stage: str, to_stage: str, result: GateResult | JoinResult,
                   loop: int, max_loops: int, task_ids: list[str]) -> Path
def build_human_feedback(run_dir: Path, *, from_stage: str, to_stage: str, notes: str, loop: int, max_loops: int,
                         task_ids: list[str]) -> Path   # a human rework: gate "human", the notes in `notes`
def route(run: Run, wf: Workflow, stage: Stage, failure: ErrorKind | Outcome, *, track: str | None = None) -> Routing
    """retry task | goto stage (with stages to reset) | wait (retrying) | blocked | aborted. On a `route: owning-tracks`
    edge, `track` counts the loop under `<stage>-><goto>:<track>` (G6); without it the key is the edge."""
```

`TestReport` is `total` (the number of test cases the JUnit files hold, so 0 means no results) and `failed` (the names of the failing tests, empty when none). `Routing` is `action` (`retry_task`, `goto`, `wait`, `blocked` or `aborted`), `goto`, `reset` (the stages sent back to pending, in workflow order), `loop`, `max` (0 when the edge has no limit), `reason`, `code` (the error code of a block the engine raised itself, or none) and `key` (the `run.loops` key an edge route counts on, or none). A saved route (`pending-route.json`) holds these fields for a `goto`.

Plugins can add checks by placing a function in their `gates/` folder; the name is registered as plugin:\<name>/\<check> when the plugin is enabled, and the function runs in a separate Python process that gets the GateContext as JSON and returns a GateResult.

- **Run and test:** `pytest factory/engine/tests/gates factory/engine/tests/rework` with recorded gate outputs.
- **Errors:** a routing loop is bounded by persisted counters; at the maximum the run is blocked. A feedback write that fails with an `OSError` part-way (a disk error after the first task folder, for example) is an infrastructure error, as the table's "disk full" row says: the write is tried three times with the backoff, then the run waits as `retrying` with the operation named (`feedback write`, or `feedback write (red CI)` for a red-CI rework) and no routing is applied, so no loop count moves. Before the first record is written (#514), the route is saved to `pending-route.json` in the run folder (the from-stage, `goto`, `reset`, the loop key, `loop`, `max`, the reason, the code, the task folders and the feedback record), written atomically under the run lock. The next pass that repeats the wait writes the saved record, applies the saved route as `_apply` does, deletes the file, and does not run the check again, so the loop count moves once. Only a wait on a feedback write applies a saved route; a pass that finds a retrying run waiting on anything else (delivery, reviewers) deletes the file, so a route left by a crash is never applied to another operation. `_write_records` skips each task folder that already holds a record equal to it in every field but its time, so a retry of the same write adds nothing; a different record on the same route and loop is written beside it (see the scenario above, eighth and ninth reviews). Accepted (decision `crash-gap-accepts-a-duplicate-feedback-record`): a crash between the feedback record and the saved reset (#548) lets the next start run the check again, so it can write a second record for the same loop, and the worker prompt shows both. Nothing counts the records, so the loop count and the route are unaffected. After `infra_wait_hours` the run is blocked and the file is removed, so a person's `factory retry` runs the check again and works the route out from what it finds. `Engine._route_back` covers the five rework call sites (gate, join conflict, human rework, pre-push hook, red CI). A human rework saves no file, because its answer is in the decision file. A schema failure is not an `OSError` and still raises; a malformed `pending-route.json` raises `config.invalid` and is left in place. A save that itself fails with an `OSError` is tried three times with the backoff, then the run waits as `retrying` before any record is written, so the next pass works the route out again and writes its record for the first time (#514). Built for delivery (module 13): the call that reads who opens the pull request, the sink call and the reviewer request each go through `with_backoff`; three failed tries leave the run `retrying`, and each later engine pass repeats the call. The pull request is recorded in `run.json` before its reviewers are asked, so a failed request never opens a second pull request. A person's `retry` of a blocked run clears the old wait, and a wait left by an earlier outage is cleared when a pass gets through. A tracker call in a comment sink goes through the same `with_backoff`, but has no test of its own.
- **Decisions taken while building (wave 2).** The backoff has three tries and two waits, 5 s and 30 s, so the default is `(5, 30)`. A third wait of 2 min is not used. A `cmd` task's non-zero exit is a gate failure, so 6B passes its result to `cmd_gate_result`; `classify` alone reads a bare non-zero exit as a worker error. Until 2026-12-20 no 6B path did this: a failed verify test was a worker error, and with the 0 retries a language test task gets the run blocked as `verify needs a person` (issue #396). `_after_failed_attempt` now tells the check failure apart and `_after_tasks` routes it (test: `test_a_failed_test_in_verify_routes_back_through_on_fail_and_does_not_block`). A test task whose `out` is a `.junit.xml` file and that exits non-zero without writing it is not a check failure: no test ran (pytest missing, a collection crash, an srt denial), so the run blocks for a person as before and counts no loop (test: `test_a_test_task_that_exits_non_zero_with_no_junit_file_blocks_for_a_person`). The engine deletes a `cmd` task's old `out` file before each attempt, so a JUnit file from an earlier loop does not stand for this one (test: `test_a_missing_junit_file_in_the_next_loop_is_not_hidden_by_the_last_loops_file`). `max` is the number of loops an edge allows: `max: 3` routes the first three failures and blocks the fourth. The shipped `bug-fix.yaml` and the module 5 `bug-fix` example use 3 on `verify->fix`, the value the walkthrough uses (owner decision, wave 3). The other shipped edges keep their values: `fix->root-cause` 2, `fix` conflict 1, `review->fix` 1, and `chore` 2 on both edges. A gate command that is missing is `gate.command_missing`, kind `human`, as module 9 gives a missing binary. A repo hook's missing tool is transient, unlike a gate's: the tool belongs to the repo's own environment and is often installed on the next try, so the engine waits for it instead of asking a person (item 50 brief, 2026-11-25; not an owner decision, and not in a `Decisions` row). The engine tells the two apart only by the message text, as `rework.py` `_HOOK_TRANSIENT` lists.

**A silent `cmd` task is reported, not killed.** Not built yet. The planned rule: the engine notes when a running `cmd` task's `worker.log` last grew. After `stall_minutes` with no growth (a task field, default 10, `0` turns the check off), it logs one `task_silent` event and shows it on the task card. It does not kill the task or change its state. Claude tasks are left out. The fields and event are not in the schemas or the event list yet.

**Gate commands run sandboxed.** A `cmd` gate such as `[make, build]` runs through `CommandAdapter`, so it runs under `srt` with the worker's read and write rules ([module 9](../worker-adapters/spec.md)). A gate that needs a domain or a cache folder gets them the way a task does. The exit code is the one the command returned: 0 passes, any other value is a gate failure, and a missing binary or a sandbox that cannot start is a task error, not a gate failure.

Acceptance criteria:


The router's owner rule is built (`rework.py` `owning_tracks_for` and `route_owning_tracks`, E14, first step). A track owns the files its scope matches, with the same glob matcher as the scope check, so routing and the scope check cannot disagree. A file two tracks own goes to the first in the order the tracks are listed (G7). A file no track owns has no owner and is returned as blocked, for the run to block on (G4). `route_owning_tracks` groups a failure's files by owning track, so each track gets only its own. A failed gate or a failed `cmd` task on an edge with `route: owning-tracks` calls it through `engine.py` `_owners`, against the tracks of the stage the edge goes back to (its frozen list), and `_reset_owners` resets only the routed tracks (E15) (test: `test_owning_route.py::test_a_failed_gate_on_an_owning_tracks_edge_routes_to_the_owner_and_counts_its_loop`, `factory/engine/tests/engine/test_verify_routes_failed_tests.py::test_on_an_owning_tracks_edge_a_failed_test_reruns_only_the_track_that_owns_its_file`). A file no track owns blocks the run for the owner (G4; test: `test_no_owner_blocks.py::test_a_file_no_track_owns_blocks_the_run_and_names_the_file`). The rule's third sentence, a gate that runs the base branch's copy of the check script and its test config, is not built: no gate reads a base-branch copy. It is not needed yet, because E5 protects the same files another way: `policy.checks` denies them to every track, so a track that edits one fails the scope-diff gate and the gate never reads a track's copy (process spec, `2026-12-03-where-a-repo-lists-its-check-script`; test: `test_e5_checks.py::test_an_edit_to_a_listed_check_fails_the_scope_diff_gate_and_an_ordinary_edit_passes`).

The rerun set is built (`rework.py` `tracks_to_rerun`, E14, step 3). A routed track reruns with every track that needs it, through the chain of `needs`, because each starts from its dependency's branch; the set comes back in the plan's listed order, so the join and the reruns follow the plan. **Owner routing of a failed test (G1, issue #396, decision `g1-wired`).** On an edge with `route: owning-tracks` from a later stage, a failed test goes to the track of the goto stage that owns it, in two steps (`engine.py` `_test_owners`). First by language: a failed test of a language task (`test-python`) belongs to the one track whose own change touched that language, when only one did. A track's own change is read from its join commits on the run branch (`gitops.join_commits`, the join subject the git-and-github contract names), because its branch is deleted once the stage has joined (test: `test_by_language_a_failed_test_goes_to_the_one_track_that_changed_its_language`). Otherwise by test file: the language profile's `test_file` rule (`toolchains.test_file_for`) turns the JUnit `classname` into a test file, inside the profile's `root`, and the track whose scope holds it owns the test (`rework.owning_tracks_for_tests`; test: `test_on_an_owning_tracks_edge_a_failed_test_reruns_only_the_track_that_owns_its_file`). A failed test neither step places has no owner: the run blocks for the owner with its test file named and no loop counted (G4 row 6; test: `test_a_failed_test_whose_file_no_track_owns_blocks_for_the_owner_and_counts_no_loop`). The classnames are read in memory from the JUnit files, so the `test-report` schema is unchanged. The other tracks keep their work: their join had passed and their branches are gone, so each is recorded as done with no branch, and the rejoin applies only the reruns. The stages after the goto stage start again in full. The run's new stage is written only after the reset, so an engine that dies inside it, between two kept tracks' writes or before the branches go, leaves the run at the failed stage, and the next pass routes the failure again from the start (issue #414; test: `test_a_crash_inside_the_owner_reset_converges_on_the_next_run`). When several `cmd` tasks of a stage fail (`test-python` and `test-typescript`), `_route_gate_failure` routes them as one rework: each task's failure is placed on its own, the owners are the union and anything one leaves unowned blocks the run (G4), and every routed task gets one record that lists every failed test, with each task's output tail under its id (test: `test_two_failed_language_tasks_on_an_owning_tracks_edge_rerun_both_owning_tracks`; on a plain edge, `test_two_failed_language_tasks_on_a_plain_edge_give_every_task_one_record_of_every_failed_test`). A failed check does not stop the stage from starting its pending tasks, as a task that failed for good does (`engine.py` `_execute_tasks`, issue #413): a language task still waiting for a slot runs, so its failure goes back in the same loop and not one loop later. A stage with no `on_fail` logs no check failure, so it starts nothing new after a failure, as before (test: `test_at_concurrency_1_a_pending_verify_task_still_runs_after_the_first_fails_and_both_route_in_one_loop`). An edge with no `route` sends a failed test to every task of the stage it goes back to (test: `test_owning_route.py::test_a_failed_test_in_verify_reruns_every_track_of_the_stage_it_goes_back_to`). A failed per-task gate of the stage the edge goes back to is owned by the task it gated (`_owners`, E14). `test_owning_route.py` proves it on a real failed scope-diff gate, and disabling the owner routing fails it. The dependents are found by `tracks_to_rerun` (issue #353; before, only the owner was reset and a dependent kept work built on the owner's old branch): `test_a_track_that_needs_the_routed_owner_reruns_with_it_from_the_owners_new_branch` shows the dependent rerun on the owner's new branch, `test_a_chain_of_needs_reruns_every_track_after_the_owner_in_the_plans_order` a chain of three, and `test_a_track_with_no_needs_on_the_owner_keeps_its_work` the E15 case (`test_owning_dependents.py`). A failed stage-level gate of a later stage that is not a test failure is routed by the files it names (a review finding's file); one that names no file or test has no owner and blocks the run for the owner.


## Decisions

A row changes only through a new `proposed` ADR in `docs/adr/`. To read a folded ADR in full, see `docs/adr/README.md`; the Id cell is the file name without `.md`.

| Rule | Why | Not chosen | Id |
| --- | --- | --- | --- |
| A `cmd` task that exits non-zero is a check failure. The engine checks the binary first. Plugin scripts keep exit codes 0, 1 and 2. | `make`, `npm` and `pytest` all exit non-zero when a check fails, so this matches them and is simple to explain. The engine checks that the binary exists and starts first, so a non-zero exit means the check failed. | Each task declares its own fail and error codes (every workflow line gets longer, and it is easy to get wrong). Decide from the JUnit result (it does not cover lint or build commands). | 2026-11-14-cmd-task-non-zero-exit-is-a-check-failure (D2) |
| A verify stage whose tasks report 0 test cases together blocks the run (code `gate.no_test_results`) before a pull request opens. The block names the missing result files. | The factory must never open a pull request that says the tests passed when no test ran. | `pass-and-warn` (open the pull request with a warning line); `pass-silently` ("no tests ran" looks like "all passed"). | 2026-11-17-no-test-results-stops-the-run (T1) |
| `factory skip <run> --gate no-test-results` passes the T1 block, and only it. The blocked card shows this command, not `factory retry`. The engine accepts the name only when the latest `run_blocked` event has code `gate.no_test_results`. It turns off auto-merge. | The T1 block is raised by the engine in the verify join, so it is not a gate in the workflow. No workflow edit is needed and no shipped gate becomes skippable. | `skippable-test-report` (a skippable flag also lets a person skip real test failures); `has-test-results-check` (a new gate, which needs a workflow edit). | 2026-11-17-t1-skip-is-a-named-block-skip (T1) |
| The engine logs one `task_silent` event for a running `cmd` task whose `worker.log` has not grown for `stall_minutes` (default 10, 0 is off). It does not kill the task or change its state. Claude tasks are left out. Not built yet. | A task quiet on purpose, such as a compile that prints only at the end, would be killed and retried for nothing. Claude tasks need `stream-json` first. | `kill-on-silence` (end the attempt as `timeout`); `print-progress-in-commands` (cannot cover a repo's own commands). | 2026-11-18-a-silent-cmd-task-is-reported-not-killed (owner decision 2026-11-18) |
| A human's `rework` answer writes its notes as a feedback record (`gate: "human"`, `exit_code: null`, empty lists, the new optional `notes` field) into each task folder of the `on_reject.goto` stage, and logs `routed_back`, so the stage's next prompt shows them. A `reject` writes nothing. Rework with empty notes still writes the record, with `notes` empty. | The notes are the content of a human rework. Without them the stage runs again on the same input, so the loop cannot end for a reason the person cares about. The feedback path is the one channel a worker already reads for rework, so this is the smallest change that makes the rework row true. | Queue the notes as a note on each task (`notes.queue_note`): a task reset deletes `task.json`, the note API is built for a running task, and it loses the stage and loop context. Leave the row as it was and say the notes are not passed: a rework with no notes gives the worker nothing new. | 2026-11-22-human-rework-notes-reach-the-stage (owner answer, 2026-11-24, option 1) |
| After three tries the run is `retrying`. Each tick retries for `infra_wait_hours` (6) before the run is blocked. | Retries of 5 s, 30 s and 2 min block a run in a 3-minute outage, so one outage would block every active run and need a human for each. Waiting uses the existing tick, so no new loop is needed, and outages heal without human noise. | Keep the three tries and then block (many runs blocked by one outage). | 2026-11-14-outages-retry-then-block (D13) |
| A problem goes back only to the track that owns it (the router, `route: owning-tracks` on a failure edge). A problem in a spec file, or in a file no track's scope covers, blocks the run for the owner. A gate runs the base branch's copy of the check script and its test config. **Router built (G1, G4, G6, issue #396); the base-branch copy of the check script is not built.** | A rework then reruns only the tracks that own the problem, so each worker sees only its own. A track cannot edit a file outside its scope, so a wrong route cannot land a bad edit in another track's files. The base-branch copy keeps the builder from editing the check that judges it (vision P1). | Send every problem to every track, which is today's behavior and reruns tracks that passed. Send an unowned file to every track, which loops each to its limit because `scope-diff` stops all of them from editing it. | 2026-12-03-feature-workflow-on-openspec |
