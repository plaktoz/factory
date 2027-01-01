---
module: 16
build_wave: "4"
---
# drivers Specification

## Purpose
The CLI is the primary driver and the only path that changes state. The router skill is a chat front end that calls the CLI and never starts tasks.

## Requirements

### Requirement: Every command in the table above, except `factory plugins enable|disable`, exists, supports `--json` and uses
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Every command in the table above, except `factory plugins enable|disab
- **CRITERION:** Every command in the table above, except `factory plugins enable|disable`, exists, supports `--json` and uses the shared exit codes. (test: factory/engine/tests/drivers/test_command_table.py::test_every_row_answers_a_bad_flag_with_the_shared_shape_and_exit_2, ::test_every_engine_row_is_a_subcommand, and the per-row tests in that file (most rows have a success and an error case); retry, goto and skip are in factory/engine/tests/drivers/test_cli.py::test_retry_starts_an_engine_when_no_live_lock_holds_the_run, ::test_goto_starts_an_engine_when_no_live_lock_holds_the_run, ::test_skip_refuses_a_gate_not_marked_skippable_and_starts_nothing; factory/launcher/tests/test_command_table.py::test_every_machine_row_answers_a_bad_flag_with_the_shared_shape_and_exit_2, ::test_every_engine_row_is_handed_to_the_engine_with_its_json_flag_and_exit_code, and the per-row machine tests in that file; the three defects found are fixed in commit 67923dd)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/drivers/test_command_table.py::test_every_row_answers_a_bad_flag_with_the_shared_shape_and_exit_2` passes
- **Test:** factory/engine/tests/drivers/test_command_table.py::test_every_row_answers_a_bad_flag_with_the_shared_shape_and_exit_2

### Requirement: `factory plugins enable|disable <name>` exists, supports `--json` and uses the shared exit codes
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `factory plugins enable|disable <name>` exists, supports `--json` and 
- **CRITERION:** `factory plugins enable|disable <name>` exists, supports `--json` and uses the shared exit codes. (test: factory/engine/tests/drivers/test_plugins_cli.py::test_plugins_enable_prints_the_merged_stages_as_json, ::test_plugins_disable_is_ok_and_turns_the_plugin_off, ::test_plugins_enable_of_a_missing_plugin_exits_invalid_with_the_shared_shape, ::test_plugins_with_a_bad_flag_prints_the_shared_shape_and_exits_2. The engine parser only; the launcher still answers `kit.no_engine` when no engine folder exists, which its own tests cover)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/drivers/test_plugins_cli.py::test_plugins_enable_prints_the_merged_stages_as_json` passes
- **Test:** factory/engine/tests/drivers/test_plugins_cli.py::test_plugins_enable_prints_the_merged_stages_as_json

### Requirement: Two repos on different kit versions are driven by their own engine through one launcher
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Two repos on different kit versions are driven by their own engine thr
- **CRITERION:** Two repos on different kit versions are driven by their own engine through one launcher. (test: factory/launcher/tests/test_two_kit_dispatch.py::test_each_run_is_answered_by_its_own_repos_engine, ::test_a_run_keeps_its_engine_after_the_repo_moves_to_a_new_kit, ::test_tick_started_engine_runs_the_runs_own_snapshot_engine; decision 2026-11-20-which-engine-serves-each-repo, built as `docs/tasks.md` item 17)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_two_kit_dispatch.py::test_each_run_is_answered_by_its_own_repos_engine` passes
- **Test:** factory/launcher/tests/test_two_kit_dispatch.py::test_each_run_is_answered_by_its_own_repos_engine

### Requirement: `decide`, `retry`, `goto` and `skip` start an engine only when no live lock exists
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `decide`, `retry`, `goto` and `skip` start an engine only when no live
- **CRITERION:** `decide`, `retry`, `goto` and `skip` start an engine only when no live lock exists. (test: factory/engine/tests/drivers/test_cli.py::test_retry_refuses_a_run_a_live_engine_holds, ::test_goto_refuses_a_run_a_live_engine_holds, ::test_skip_refuses_a_run_a_live_engine_holds, ::test_decide_records_the_answer_but_starts_no_engine_while_a_live_engine_holds_the_run, ::test_spawn_engine_returns_none_while_a_live_lock_holds_the_run)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/drivers/test_cli.py::test_retry_refuses_a_run_a_live_engine_holds` passes
- **Test:** factory/engine/tests/drivers/test_cli.py::test_retry_refuses_a_run_a_live_engine_holds

### Requirement: Two ticks fired together: the second exits at once and no run starts twice
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Two ticks fired together: the second exits at once and no run starts t
- **CRITERION:** Two ticks fired together: the second exits at once and no run starts twice. (test: factory/launcher/tests/test_tick.py::test_a_tick_that_finds_another_tick_holding_the_lock_exits_at_once; factory/launcher/tests/test_tick.py::test_two_ticks_in_a_row_do_not_start_a_run_twice)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_tick.py::test_a_tick_that_finds_another_tick_holding_the_lock_exits_at_once` passes
- **Test:** factory/launcher/tests/test_tick.py::test_a_tick_that_finds_another_tick_holding_the_lock_exits_at_once

### Requirement: `tick` takes the `Config` from `load_config(None)`, with no repo part, and reads each repo's own settings thro
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `tick` takes the `Config` from `load_config(None)`, with no repo part,
- **CRITERION:** `tick` takes the `Config` from `load_config(None)`, with no repo part, and reads each repo's own settings through `load_config(repo)`; no `MachineConfig` type exists. (test: factory/launcher/tests/test_tick.py::test_a_tick_syncs_each_repo_with_its_own_settings)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_tick.py::test_a_tick_syncs_each_repo_with_its_own_settings` passes
- **Test:** factory/launcher/tests/test_tick.py::test_a_tick_syncs_each_repo_with_its_own_settings

### Requirement: `tick` starts an engine for a blocked run whose decision file is answered, applies it, and leaves a pending, a
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `tick` starts an engine for a blocked run whose decision file is answe
- **CRITERION:** `tick` starts an engine for a blocked run whose decision file is answered, applies it, and leaves a pending, absent, unreadable or already-acted-on file alone, sending a reminder only for a pending one. (test: factory/launcher/tests/test_tick.py::test_an_answered_blocked_run_with_a_free_lock_starts_an_engine, ::test_a_pending_blocked_run_gets_a_reminder_and_no_engine, ::test_a_blocked_run_with_no_decision_file_gets_no_engine, ::test_an_answered_blocked_run_with_a_live_lock_starts_no_second_engine, ::test_an_unreadable_blocked_file_is_reported_and_starts_nothing, ::test_an_answer_the_engine_already_applied_starts_no_engine_again, ::test_a_blocked_run_whose_packet_was_edited_after_the_answer_starts_no_engine; the engine's application of the answer is factory/engine/tests/engine/test_blocked_file_answer.py)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_tick.py::test_an_answered_blocked_run_with_a_free_lock_starts_an_engine` passes
- **Test:** factory/launcher/tests/test_tick.py::test_an_answered_blocked_run_with_a_free_lock_starts_an_engine

### Requirement: `tick` polls open pull requests, routes red CI back to fix, and finishes runs whose PR merged
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `tick` polls open pull requests, routes red CI back to fix, and finish
- **CRITERION:** `tick` polls open pull requests, routes red CI back to fix, and finishes runs whose PR merged. (test: factory/launcher/tests/test_tick.py::test_a_tick_starts_an_engine_for_a_run_whose_pull_request_merged_closed_or_went_red, ::test_a_tick_writes_no_run_state_when_it_reads_a_pull_request; factory/engine/tests/engine/test_merge_review.py::test_a_merged_pull_request_ends_the_run_done_and_removes_its_worktree, ::test_a_closed_pull_request_aborts_the_run, ::test_red_ci_sends_the_run_back_with_the_failing_output_as_feedback; run against FakePullRequests only, so `gh pr view` through a real GitHub is not exercised)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_tick.py::test_a_tick_starts_an_engine_for_a_run_whose_pull_request_merged_closed_or_went_red` passes
- **Test:** factory/launcher/tests/test_tick.py::test_a_tick_starts_an_engine_for_a_run_whose_pull_request_merged_closed_or_went_red

### Requirement: `schedule install` writes a working entry on Linux and macOS (launchd, cron or a systemd timer); `remove` dele
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `schedule install` writes a working entry on Linux and macOS (launchd,
- **CRITERION:** `schedule install` writes a working entry on Linux and macOS (launchd, cron or a systemd timer); `remove` deletes it. Windows is phase 2. (test: factory/launcher/tests/test_schedule.py::test_install_on_macos_writes_a_launchd_plist_with_the_interval; factory/launcher/tests/test_schedule.py::test_install_on_linux_writes_a_systemd_timer_and_its_service; factory/launcher/tests/test_schedule.py::test_remove_deletes_the_macos_entry_and_reports_it; factory/launcher/tests/test_schedule.py::test_remove_deletes_both_linux_units)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_schedule.py::test_install_on_macos_writes_a_launchd_plist_with_the_interval` passes
- **Test:** factory/launcher/tests/test_schedule.py::test_install_on_macos_writes_a_launchd_plist_with_the_interval

### Requirement: `schedule at` writes an OS entry that runs one command once at a local time, from the folder it was given, wit
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `schedule at` writes an OS entry that runs one command once at a local
- **CRITERION:** `schedule at` writes an OS entry that runs one command once at a local time, from the folder it was given, with its arguments intact; the entry removes itself after it runs; `remove --name` deletes one job and no other. A past or unparseable time is refused. (test: factory/launcher/tests/test_schedule.py::test_a_once_job_on_macos_fires_at_the_time_and_then_removes_itself; ::test_the_wrapper_runs_the_command_with_its_arguments_and_deletes_the_entry; ::test_the_wrapper_keeps_the_commands_exit_code; ::test_a_once_job_on_linux_writes_a_timer_for_that_date_and_its_service; ::test_remove_once_deletes_only_that_job; ::test_an_at_time_is_local_and_must_be_in_the_future; launchd fired a real job on 2026-11-22)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_schedule.py::test_a_once_job_on_macos_fires_at_the_time_and_then_removes_itself` passes
- **Test:** factory/launcher/tests/test_schedule.py::test_a_once_job_on_macos_fires_at_the_time_and_then_removes_itself

### Requirement: `init --github` composes `init_repo` (3) with `ensure_labels` (7)
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `init --github` composes `init_repo` (3) with `ensure_labels` (7)
- **CRITERION:** `init --github` composes `init_repo` (3) with `ensure_labels` (7). (test: factory/engine/tests/drivers/test_cli.py::test_init_github_creates_the_layout_and_the_factory_labels)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/drivers/test_cli.py::test_init_github_creates_the_layout_and_the_factory_labels` passes
- **Test:** factory/engine/tests/drivers/test_cli.py::test_init_github_creates_the_layout_and_the_factory_labels

### Requirement: After a successful `init --github`, the launcher adds the repo to `repos` in the machine config, once and with
The module SHALL meet the criterion named in the scenario below.

#### Scenario: After a successful `init --github`, the launcher adds the repo to `rep
- **CRITERION:** After a successful `init --github`, the launcher adds the repo to `repos` in the machine config, once and without touching the file's other keys or comments; `init` without `--github`, or a failed `init`, adds nothing; and `tick --all-repos` syncs a listed repo that has no run yet. A machine file that cannot be written is a warning, and `init` still exits 0. (test: factory/launcher/tests/test_registered_repos.py)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_registered_repos.py` passes
- **Test:** factory/launcher/tests/test_registered_repos.py

### Requirement: `factory dashboard --detach` leaves a server answering after the command returns, prints the address with the
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `factory dashboard --detach` leaves a server answering after the comma
- **CRITERION:** `factory dashboard --detach` leaves a server answering after the command returns, prints the address with the token, and exits 2 with the port's message when the port is taken. (test: factory/launcher/tests/test_dashboard_detach.py::test_detach_keeps_the_server_running_after_the_command_returns; factory/launcher/tests/test_machine_commands.py::test_dashboard_detach_json_reports_the_url_and_port_and_returns_at_once, PR #83, commit 4a1ab9e. The port-taken case was checked by hand, not by a test.)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_dashboard_detach.py::test_detach_keeps_the_server_running_after_the_command_returns` passes
- **Test:** factory/launcher/tests/test_dashboard_detach.py::test_detach_keeps_the_server_running_after_the_command_returns

### Requirement: A launcher run by a Python without PyYAML or jsonschema exits 2 with a one-line `config.invalid` error that na
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A launcher run by a Python without PyYAML or jsonschema exits 2 with a
- **CRITERION:** A launcher run by a Python without PyYAML or jsonschema exits 2 with a one-line `config.invalid` error that names the interpreter, the module and the install command, with no traceback, and prints the shared JSON shape under `--json`. (test: factory/launcher/tests/test_missing_deps.py::test_a_python_without_a_runtime_dependency_stops_with_a_named_error_and_no_traceback, ::test_with_json_the_named_error_is_the_shared_error_shape_on_stdout)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_missing_deps.py::test_a_python_without_a_runtime_dependency_stops_with_a_named_error_and_no_traceback` passes
- **Test:** factory/launcher/tests/test_missing_deps.py::test_a_python_without_a_runtime_dependency_stops_with_a_named_error_and_no_traceback

### Requirement: A job with `at` starts once after its slot and not again, and a missed slot runs once, not once for each missed day
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A job with `at` starts once after its slot and not again, and a missed slot runs
- **CRITERION:** A job with `at` starts once after its slot and not again; a machine asleep past the slot still runs it once when it is at most `late_minutes` late, a slot later than that is skipped and logged, and three missed days run once. (test: factory/launcher/tests/test_jobs.py::test_an_at_job_with_no_state_is_due_after_its_slot_and_not_after_it_ran; factory/launcher/tests/test_jobs.py::test_a_machine_asleep_until_19_00_runs_the_slot_and_at_20_00_it_is_missed; factory/launcher/tests/test_jobs.py::test_three_missed_days_run_once)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_jobs.py::test_an_at_job_with_no_state_is_due_after_its_slot_and_not_after_it_ran` passes
- **Test:** factory/launcher/tests/test_jobs.py::test_an_at_job_with_no_state_is_due_after_its_slot_and_not_after_it_ran

### Requirement: `days` limits an `at` job, `every` starts at once and then after its interval, and a disabled job never starts
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `days` limits an `at` job, `every` starts at once and then after its interval, a
- **CRITERION:** `days: [mon]` is not due on a Tuesday; an `every` job with no state is due at once and then only after its interval from `last_started`; a disabled job is never due. (test: factory/launcher/tests/test_jobs.py::test_a_monday_job_is_not_due_on_tuesday; factory/launcher/tests/test_jobs.py::test_an_every_job_is_due_at_once_then_only_after_the_interval; factory/launcher/tests/test_jobs.py::test_a_disabled_job_is_never_due)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_jobs.py::test_a_monday_job_is_not_due_on_tuesday` passes
- **Test:** factory/launcher/tests/test_jobs.py::test_a_monday_job_is_not_due_on_tuesday

### Requirement: Slots follow the wall clock across midnight and both daylight-saving changes, and each runs once
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Slots follow the wall clock across midnight and both daylight-saving changes, an
- **CRITERION:** A slot skipped by a spring-forward change runs at the first valid time and once; a slot a fall-back change repeats runs once; a tick every ten minutes across midnight and both changes runs each slot once. (test: factory/launcher/tests/test_jobs.py::test_a_slot_before_midnight_is_due_just_after_it; factory/launcher/tests/test_jobs.py::test_a_slot_skipped_by_spring_forward_is_due_at_the_first_valid_time_and_runs_once; factory/launcher/tests/test_jobs.py::test_a_slot_repeated_by_fall_back_runs_once; factory/launcher/tests/test_jobs.py::test_a_clock_ticking_every_ten_minutes_across_midnight_and_both_dst_days_runs_each_slot_once)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_jobs.py::test_a_slot_before_midnight_is_due_just_after_it` passes
- **Test:** factory/launcher/tests/test_jobs.py::test_a_slot_before_midnight_is_due_just_after_it

### Requirement: A job whose lock is held, or whose slot is no longer due, runs nothing, and a doubled wrapper runs the command once
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A job whose lock is held, or whose slot is no longer due, runs nothing, and a do
- **CRITERION:** A wrapper that finds the job's lock held, the job gone or disabled, or the slot no longer due exits at once; two wrappers for one slot run the command once; the state is written before the command runs. (test: factory/launcher/tests/test_jobrun.py::test_a_held_lock_runs_nothing; factory/launcher/tests/test_jobrun.py::test_a_job_that_is_gone_or_disabled_runs_nothing; factory/launcher/tests/test_jobrun.py::test_a_stale_slot_runs_nothing; factory/launcher/tests/test_jobrun.py::test_a_doubled_wrapper_for_the_same_slot_runs_the_command_once; factory/launcher/tests/test_jobrun.py::test_state_is_written_before_the_command_runs)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_jobrun.py::test_a_held_lock_runs_nothing` passes
- **Test:** factory/launcher/tests/test_jobrun.py::test_a_held_lock_runs_nothing

### Requirement: A job that outlives `timeout_minutes` has its whole process group killed and the timeout recorded
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A job that outlives `timeout_minutes` has its whole process group killed and the
- **CRITERION:** At `timeout_minutes` the process group gets SIGTERM, then SIGKILL after the grace period if it is still alive; the state records the reason `timeout`. (test: factory/launcher/tests/test_jobrun.py::test_a_timeout_kills_the_whole_process_group_and_records_it; factory/launcher/tests/test_jobrun.py::test_a_command_that_ignores_sigterm_is_killed_after_the_grace)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_jobrun.py::test_a_timeout_kills_the_whole_process_group_and_records_it` passes
- **Test:** factory/launcher/tests/test_jobrun.py::test_a_timeout_kills_the_whole_process_group_and_records_it

### Requirement: A slot that failed is not run again and is notified once; `notify` chooses when a message goes out
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A slot that failed is not run again and is notified once; `notify` chooses when 
- **CRITERION:** A failed slot is not started again in the same slot; `on_failure` notifies a failure only, `always` both, `never` neither; `notify_command` gets the message as its last argument and its own failure never fails the job. (test: factory/launcher/tests/test_jobrun.py::test_a_failed_slot_is_not_run_again_and_notifies_once; factory/launcher/tests/test_jobrun.py::test_notify_follows_the_policy; factory/launcher/tests/test_jobrun.py::test_notify_command_gets_the_message_as_its_last_argument_and_a_failure_is_swallowed)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_jobrun.py::test_a_failed_slot_is_not_run_again_and_notifies_once` passes
- **Test:** factory/launcher/tests/test_jobrun.py::test_a_failed_slot_is_not_run_again_and_notifies_once

### Requirement: A job runs in its `cwd` with its arguments unchanged and its `env_file` values in its environment, and the wrapper logs 
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A job runs in its `cwd` with its arguments unchanged and its `env_file` values i
- **CRITERION:** The command runs from `cwd` with each argument intact (a space, a quote and a `$`); `env_file` values reach the child and not the wrapper's log; `PATH` gains only the missing directories. (test: factory/launcher/tests/test_jobrun.py::test_a_due_job_runs_in_its_cwd_and_state_records_the_slot_and_exit; factory/launcher/tests/test_jobrun.py::test_arguments_arrive_unchanged; factory/launcher/tests/test_jobrun.py::test_env_file_values_reach_the_child_and_never_the_log; factory/launcher/tests/test_jobrun.py::test_path_gains_the_missing_directories_only)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_jobrun.py::test_a_due_job_runs_in_its_cwd_and_state_records_the_slot_and_exit` passes
- **Test:** factory/launcher/tests/test_jobrun.py::test_a_due_job_runs_in_its_cwd_and_state_records_the_slot_and_exit

### Requirement: A missing `cwd` and a command not on `PATH` are failed runs with a named reason and no traceback
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A missing `cwd` and a command not on `PATH` are failed runs with a named reason 
- **CRITERION:** A missing `cwd` records `no_cwd`; a command that cannot be found records `not_found`; neither raises. (test: factory/launcher/tests/test_jobrun.py::test_a_missing_cwd_is_a_failed_run_with_reason_no_cwd; factory/launcher/tests/test_jobrun.py::test_a_command_not_on_path_is_a_failed_run_with_reason_not_found)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_jobrun.py::test_a_missing_cwd_is_a_failed_run_with_reason_no_cwd` passes
- **Test:** factory/launcher/tests/test_jobrun.py::test_a_missing_cwd_is_a_failed_run_with_reason_no_cwd

### Requirement: An invalid `jobs.yaml` is refused whole with `config.invalid`: a duplicate id, a bad field, a bad `env_file` line, or YA
The module SHALL meet the criterion named in the scenario below.

#### Scenario: An invalid `jobs.yaml` is refused whole with `config.invalid`: a duplicate id, a
- **CRITERION:** Any problem refuses the whole file and names the job and, for an `env_file`, the line number and never the value; a `cwd` that does not exist is not a load error; a missing file is no jobs. (test: factory/launcher/tests/test_jobs.py::test_a_duplicate_id_refuses_the_whole_file_and_names_the_id; factory/launcher/tests/test_jobs.py::test_a_bad_field_refuses_the_whole_file; factory/launcher/tests/test_jobs.py::test_yaml_that_does_not_parse_is_config_invalid; factory/launcher/tests/test_jobs.py::test_an_env_file_line_without_equals_refuses_the_file_and_names_the_job_and_line_not_the_value; factory/launcher/tests/test_jobs.py::test_a_missing_env_file_refuses_the_file; factory/launcher/tests/test_jobs.py::test_the_cwd_is_not_checked_at_load; factory/launcher/tests/test_jobs.py::test_a_missing_jobs_file_is_no_jobs)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_jobs.py::test_a_duplicate_id_refuses_the_whole_file_and_names_the_id` passes
- **Test:** factory/launcher/tests/test_jobs.py::test_a_duplicate_id_refuses_the_whole_file_and_names_the_id

### Requirement: A tick starts each due job before it syncs, reports it in `jobs_started`, and an invalid file or a job that cannot start
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A tick starts each due job before it syncs, reports it in `jobs_started`, and an
- **CRITERION:** The jobs pass runs before `sync`; an invalid `jobs.yaml` starts no job and is reported in `errors` while the rest of the tick runs; a job that cannot be started is reported and the others still start; with no file the tick is unchanged. (test: factory/launcher/tests/test_tick.py::test_a_tick_starts_a_due_job_and_reports_it; factory/launcher/tests/test_tick.py::test_a_job_starts_before_a_repo_sync_runs; factory/launcher/tests/test_tick.py::test_an_invalid_jobs_file_starts_no_job_and_the_rest_of_the_tick_still_runs; factory/launcher/tests/test_tick.py::test_a_job_that_cannot_be_started_is_reported_and_the_others_still_start; factory/launcher/tests/test_tick.py::test_a_tick_with_no_jobs_file_starts_no_job)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_tick.py::test_a_tick_starts_a_due_job_and_reports_it` passes
- **Test:** factory/launcher/tests/test_tick.py::test_a_tick_starts_a_due_job_and_reports_it

### Requirement: The tick starts the job wrapper detached and the wrapper records the slot
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The tick starts the job wrapper detached and the wrapper records the slot
- **CRITERION:** `start` runs `python -m factory_launcher.jobrun <id> <slot>` in its own session; the wrapper writes the job's state file, which holds the slot, and a damaged state file counts as no state. (test: factory/launcher/tests/test_jobs.py::test_start_runs_the_wrapper_detached_and_the_wrapper_records_the_slot; factory/launcher/tests/test_jobs.py::test_state_round_trips_and_a_damaged_file_reads_as_none; factory/launcher/tests/test_jobs.py::test_write_state_refuses_a_state_that_fails_its_schema)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_jobs.py::test_start_runs_the_wrapper_detached_and_the_wrapper_records_the_slot` passes
- **Test:** factory/launcher/tests/test_jobs.py::test_start_runs_the_wrapper_detached_and_the_wrapper_records_the_slot

### Requirement: A command that outlives its killed wrapper keeps the job lock, and an `every` slot a run consumed is refused
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A command that outlives its killed wrapper keeps the job lock, and an `every` sl
- **CRITERION:** A wrapper killed while its command runs leaves the job lock held until the command exits; an `every` wrapper that wakes after another run consumed its slot does nothing; a launch failure of any kind is a recorded failure and notifies. (test: factory/launcher/tests/test_jobrun.py::test_a_command_that_outlives_its_killed_wrapper_keeps_the_job_lock; factory/launcher/tests/test_jobrun.py::test_an_every_wrapper_refuses_a_slot_a_run_already_consumed; factory/launcher/tests/test_jobrun.py::test_a_launch_failure_of_any_kind_is_a_recorded_failure_and_notifies)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_jobrun.py::test_a_command_that_outlives_its_killed_wrapper_keeps_the_job_lock` passes
- **Test:** factory/launcher/tests/test_jobrun.py::test_a_command_that_outlives_its_killed_wrapper_keeps_the_job_lock

### Requirement: Damaged job input and an unexpected jobs-pass error never stop the rest of the tick, and the Linux service does not kill a started job
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Damaged job input and an unexpected jobs-pass error never stop the rest of the t
- **CRITERION:** A state timestamp with no offset reads as no state; a `jobs.yaml` that is not UTF-8 is `config.invalid`; an unexpected error in the jobs pass is reported and the sync and run passes still run; the systemd service sets `KillMode=process`. (test: factory/launcher/tests/test_jobs.py::test_a_state_timestamp_with_no_offset_reads_as_no_state; factory/launcher/tests/test_jobs.py::test_a_jobs_file_that_is_not_utf8_is_config_invalid_not_a_crash; factory/launcher/tests/test_tick.py::test_an_unexpected_error_in_the_jobs_pass_does_not_stop_the_sync_and_run_passes; factory/launcher/tests/test_schedule.py::test_the_linux_tick_service_does_not_kill_a_job_the_tick_started)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/test_jobs.py::test_a_state_timestamp_with_no_offset_reads_as_no_state` passes
- **Test:** factory/launcher/tests/test_jobs.py::test_a_state_timestamp_with_no_offset_reads_as_no_state

## Design

# 16. Module: drivers

Part of the [phase 1 design](../roadmap-phase-1/spec.md#module-map). Build wave: 4. Contracts and acceptance criteria are in this file; shared types are in [section 18](../shared-contracts/spec.md). Terms such as run, stage, task, attempt and rework are defined in the [glossary](../roadmap-phase-1/spec.md#2-glossary).

The CLI is the primary driver and the only path that changes state. The router skill is a chat front end that calls the CLI and never starts tasks.

| Command | Does |
| --- | --- |
| `factory init` | Creates `.factory/` with its `.gitignore`, a starter `config/` and the shim excludes |
| `factory upgrade <version>` | Replaces `factory/`, regenerates shims, validates config |
| `factory doctor [--as-scheduler]` | Checks git, gh, harness binaries, variables and auth, and runs the worker sandbox canary ([module 9](../worker-adapters/spec.md)); optionally in a cron-like environment |
| `factory tick [--all-repos] [--env-file]` | One scheduled pass: sync, start and resume engines, reminders, housekeeping |
| `factory schedule install --every 10m` / `remove` | Adds or removes the OS scheduler entry for `tick` |
| `factory schedule at --at <local time> --name <job> -- <command>` / `remove --name <job>` | Writes or deletes an OS entry that runs one command once, from the current folder. Like `install`, it only writes the file and prints the `launchctl bootstrap` or `systemctl --user enable --now` line; the user loads it. Once loaded it outlives the session that asked for it. The time is local, with no year, and must be in the future. The command's output goes to `~/.factory/logs/once-<name>.log`; a command that fails still removes the entry, and the entry exits with its code. A second `at` with the same name overwrites the file. A machine that is off at the time is untested. |
| `factory add "title" [--type] [--body] [--files]` | Creates a run from CLI text or files |
| `factory sync` / `factory watch [--every 10m]` | Reads issues and the inbox once / runs `tick` in a foreground loop |
| `factory run [<run> \| --all] [--detach]` | Starts an engine on runs that can proceed |
| `factory resume <run>` | Continues a run whose engine has died (lock free). There is no `--force` option (decision `resume-has-no-force`) |
| `factory recover <run> [--rebuild]` | Closes open attempts; `--rebuild` writes `run.json` from the last `run_snapshot` in `events.jsonl` (decision E1, [module 6](../engine-core/spec.md)) |
| `factory status [<run>]` | Runs and stages in this repo; --here inside a worktree shows that run. Related: factory where, factory events |
| `factory inbox` | Attention items across all repos, with decision page paths |
| `factory open <run> [--stage <s>]` | Opens the decision page in the default browser |
| `factory decide <run> --packet <sha> D1=opt-a [--notes] [--question D1="..."]` | Answers a human stop; refused if the packet changed |
| `factory check <run>` / `factory reopen <run>` | Re-evaluates a decision file / unlocks an approved one |
| `factory note <run>/<task> "text" [--deny glob]` | Queues a note |
| `factory retry`, `goto`, `skip`, `abort <run>` | Blocked-run actions |
| `factory usage [<run>]` | Token totals per observed model |
| `factory gc [--apply]` | Shows, then applies, the housekeeping plan |
| `factory plugins enable\|disable <name>` | Manages plugins. Phase 1b: not built in phase 1a (see the criteria below) |
| `factory dashboard [--port 8765] [--detach] [--rotate-token]` | Starts the dashboard server. It reuses the token in `dashboard.json`; `--rotate-token` makes a new one and ends old links (module 15) |
| `factory dashboard status` | Reports whether the dashboard in `dashboard.json` is running (pid alive and port answering); otherwise exits 1 with `dashboard.not_running` and removes a stale file (module 15) |
| `factory dashboard install` / `remove` | macOS only: writes or deletes the LaunchAgent that keeps the server running, and loads it with `launchctl`. A failed `launchctl` load is `config.invalid`. Linux is not in scope in phase 1 (module 15; a real launchd restart is not run by the tests) |

Internal commands used by workflow stages: `factory intake normalize`, `factory triage`, `factory sink <kind>`, `factory change validate` and `factory change archive`. The last two are the feature workflow's `spec` and `archive` stages. Each reads the request's `change` from the request the engine copied into its task folder, checks that `openspec/changes/<id>/` is in the worktree, and runs the OpenSpec CLI there: `openspec validate <id> --strict` for `validate`, `openspec archive <id> --yes` for `archive`. Each fails with `change.not_named`, `change.no_openspec`, `change.missing` or `change.openspec_missing`, or with the CLI's own exit, and writes the CLI's output to `validate.log` or `archive.log`. `archive` runs in the run's branch, so the pull request carries the merged `openspec/specs/` and the moved change folder.

**Router skill** (`/factory` in Claude Code)

- It maps phrases such as "run bug-fix on issue 42" to CLI commands and reports status.
- For a human stop, it shows the decision in the picker format and answers through `factory decide`.
- It never writes state files or starts workers. If the chat ends, the run continues, because the engine and the state belong to the CLI.
- Every acceptance test runs through the CLI, so the router skill adds no extra execution path.

**Module contract: 16 Drivers**

- **Depends on:** every module. Drivers are the only place modules are composed: the repo engine's `api.py` and `cli.py`, the machine launcher, `tick`, `schedule` and the router skill.
- **Writes:** OS scheduler entries, `~/.factory/logs/`, `~/.factory/tick.json`, and (the job wrapper) `~/.factory/jobs/<id>.json`.
- **CLI it backs:** every command in the table above.

```python
# api.py (repo engine): one function per command, each composing modules
def add(repo, title, *, type=None, body=None, files=None) -> RunRef          # 4
def sync(repo) -> SyncReport                                                 # 4, 7
def run(repo, run_ids=None) -> EngineResult                                  # 6B with real adapters
def decide(repo, run_id, stage, *, packet_sha, choices=None, questions=None,
           notes="", by, channel) -> Outcome                                 # 11, then spawn_engine
def note(repo, run_id, task_id, text, *, deny=None) -> NoteRef               # 12
def retry(repo, run_id, *, stage=None, note=None) -> None                    # 8 counters, then spawn_engine
def goto(repo, run_id, stage) -> None; def skip(repo, run_id, gate, *, reason) -> None
def abort(repo, run_id, *, reason) -> None                                   # takes the lock briefly
def recover(repo, run_id, *, rebuild=False) -> None                          # 6A, 14
def usage(repo, run_id=None, since=None) -> UsageReport                      # 14
def gc(repo, *, apply=False) -> GcPlan                                       # 17
def doctor(repo, *, as_scheduler=False) -> list[CheckResult]                    # 3, then 9 srt, sandbox canary, Claude check, canary, isolation probe and personal instructions, then 10 lock and pack size, then 17A toolchains
def spawn_engine(repo, run_id) -> int | None
    """Start `factory run <run_id> --detach` unless a live lock exists; return pid."""
# launcher/cli.py (machine): the machine command dispatch
def _dispatch(argv: list[str], repo: Path, home: Path, *, run_id: str | None = None, installed: bool = False) -> int
    """Find the repo by cwd, --repo, or the run's repo path, and hand the command to its engine; the exit code passes through."""
# launcher/tick.py
def tick(cfg: Config, *, repos: list[Path], home: Path | None = None, spawn: Callable | None = None,
         now: datetime | None = None, prs_for: Callable[[Path], PullRequests] | None = None,
         tracker_for: Callable[[Path], object] | None = None) -> TickReport
    """cfg comes from load_config(None): the machine part only, with repo=None. For each repo in
    repos, tick calls load_config(repo) for the steps that read repo settings (sync, reminders, housekeeping).
    TickReport.reminded lists the runs it sent a reminder for."""
# launcher/schedule.py
def install(every: str, *, home: Path, target_dir: Path | None = None, system: str | None = None) -> Path
def install_once(name: str, at: datetime, command: list[str], *, home: Path, cwd: Path,
                 target_dir: Path | None = None, system: str | None = None) -> Path   # remove_once(name) -> bool
```

**Run commands in detail**

| Command | Parameters | Behavior | Exit codes |
| --- | --- | --- | --- |
| `factory run` | `[<run> ...] \| --all`, `--detach`, `--poll 5`, `--json` | Takes each run's lock and drives it until done, failed, aborted, blocked or waiting. `--detach` starts the engine in the background and returns its pid | 0, 1, 3, 4, 5 |
| `factory tick` | `--all-repos \| --repo <path>`, `--env-file <path>`, `--json` | The scheduled pass in [module 6](../engine-core/spec.md). Never runs a worker, and returns within seconds. `--all-repos` syncs every repo listed in `repos` in the machine config and every repo that has a run | 0, 1, 2 |
| `factory decide` | `<run> [--stage <s>] --packet <sha> D1=opt-a ... [--notes] [--question D1="..."] [--by] [--json]` | Records the answer, then starts an engine if none holds the lock. Answers are trailing `ID=option` tokens, in any position | 0, 2 (stale packet, bad choice, or a token that is not `ID=option`) |
| `factory add` | `"title" [--type] [--body file] [--files a.md b.md] [--repo]` | Creates the run and prints its id; starts an engine unless `--no-run` | 0, 2 |
| `factory sync` | `[--repo] [--json]` | Reads sources once and creates runs without starting engines | 0, 1 |

**Parser and entry points.** The CLI is parsed with `argparse` from the standard library, so it adds no dependency. `python -m factory_engine` is the repo engine's CLI and runs every command about a run. The `factory` console script, installed by `factory-launcher`, is the machine launcher: it handles the machine commands itself and hands every other command to the right engine.

The launcher finds the repo from the current folder, `--repo`, or, for a run id, the repo path recorded in its run.json. So `factory decide <run>` works from any folder.

**Which engine runs a command (phase 1a, owner decisions 2026-11-21).** A command about an existing run runs on the engine in that run's kit snapshot, `kits/<kit_hash>/factory/engine`, and a command that creates a run runs on the repo's committed `factory/engine`. If that folder is missing, the launcher starts nothing and fails with `kit.no_engine` (exit 2); the message names the run and says to add `--installed-engine` to the command, which runs that one command on the installed engine, for a run started before the engine was part of the kit. `abort` takes the same option, so a stuck run can be aborted. There is no automatic fall back to the installed engine.

The **router skill** maps chat phrases to these same commands and shows decision packets in the picker format. It never writes state.

- **Run and test:** `pytest factory/engine/tests/api factory/launcher/tests`, plus an end-to-end test that runs the shipped bug-fix workflow on a seeded repo, driven only through the CLI. Its `cmd` gates are stubbed through the gate runner (`gates.use_command_runner`) and its worker is scripted with `FakeWorkerAdapter`, with `FakePullRequests` for the pull request step. The run stops at the `propose` approval, is answered with `factory decide`, and finishes.
- **Decide answers:** `factory decide` takes each answer as a trailing `D1=opt-a` token, in any position among the options. argparse cannot take a variable positional list between options, so the CLI reads the leftover tokens itself with `parse_known_args`, and each one must match `ID=option`. Any other token is a usage error, exit 2.
- **Errors:** CLI misuse exits with code 2. Every command supports `--json` with the shared error shape. The router skill shows CLI messages as they are.
- **A Python that cannot import the engine's dependencies.** Importing `factory_launcher` first checks that the interpreter can import PyYAML and jsonschema (the engine's `dependencies` in `factory/engine/pyproject.toml`). If not, every launcher entry point stops with `config.invalid`, names the interpreter and the missing module, and gives the install command, exit 2, in the shared `--json` shape when `--json` is passed. The check runs before the engine is imported, so `doctor` cannot report it as a row: `doctor` itself needs the engine. The detached engine and dashboard run on `sys.executable`, the interpreter that already passed the check, so a spawn does not fail on this import.

**Scheduled jobs** (rows `2027-01-01-scheduled-jobs-in-the-launcher`, issue #530)

A machine file, `~/.factory/jobs.yaml` (schema `jobs.schema.json`), lists commands to run on a schedule. Each `factory tick` starts every job that is due, before it syncs any repo, so a slow sync cannot delay a job. A job is the operator's own command: the tick starts no worker and no run for it, and the command is not sandboxed. There is no CLI command for jobs; the tick is the only thing that starts one.

| Key | Meaning |
| --- | --- |
| `id` | `^[a-z0-9][a-z0-9-]*$`, at most 40 characters, unique. Names the lock, the log and the state file |
| `cwd` | The folder the command runs from; a leading `~` expands. A missing folder is a failed run (`no_cwd`), not a load error |
| `command` | An argv list, run with no shell |
| `when` | `{at: "HH:MM", days: [mon, ...]}` in local time (every day when `days` is absent), `{every: 6h}` (s, m or h), or `{cron: "30 7 * * 1-5"}`: five fields in local time, with no `@daily` and no seconds. When day-of-month and weekday are both set, either one matches (cron's rule). A cron expression that is not five valid fields, or never matches, refuses the file |
| `timeout_minutes` | 1 to 1440. The process group gets SIGTERM, then SIGKILL 30 seconds later |
| `late_minutes` | Default 720. A missed `at` slot still runs when it is at most this late; an older one is skipped and logged as `job_missed` in `tick.log` |
| `env_file` | `KEY=VALUE` lines (blank lines, `#` comments and an `export ` prefix allowed), parsed and never sourced. Its values join the job's environment. The wrapper and the tick log and notify no value; the command's own output goes to the job log as it is, so a command that prints its environment prints it there |
| `notify` | `on_failure` (default), `always` or `never`. The message goes to the top-level `notify_command` argv as its last argument; a failed notify is logged and never fails the job |
| `enabled` | Default true |

- **When a job is due.** For `cron`: the latest minute matching the expression at or before now, looking back at most 8 days, placed on the wall clock with the same rule as `at` (a skipped time moves forward, a repeated one is its first pass); the same `last_slot` and `late_minutes` checks apply. For `at`: the latest slot at or before now on an allowed day (looking back at most 8 days) that is not the recorded `last_slot`, and at most `late_minutes` old. A machine asleep for three days runs the job once. For `every`: it has never started, or `every` has passed since `last_started`; its wrapper keeps the slot the tick gave it and refuses it once a run has started at or after it. A slot that ran and failed is not run again; the next slot runs as usual. Slots are local wall-clock times: a slot that a spring-forward change skips runs at the first valid time after it, and a fall-back change does not run a slot twice.
- **Start.** The tick spawns `python -m factory_launcher.jobrun <id> <slot>` in a new session and does not wait, so a long job never holds the tick lock. `TickReport.jobs_started` lists the ids it spawned a wrapper for. A second tick that runs before the first wrapper has written its state spawns another wrapper for the same slot, and that one exits at once under the lock, so the list can name a job whose command ran once.
- **The wrapper.** It reads the file again, takes `~/.factory/jobs/<id>.lock` without blocking (a held lock exits at once), and checks that the same slot is still due. Only then does it write the state file, with the slot recorded before the command starts. So a second tick, a doubled spawn or a crash mid-run never runs one slot twice. It runs the command in its own process group with `cwd`, handing it the job's lock so a wrapper killed mid-run leaves the lock held until the command exits (so the next slot cannot overlap an orphan, though nothing then enforces the timeout), the environment above and `/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin` added to `PATH` when missing (a launchd `PATH` has none of them, #511), and appends its output to `~/.factory/logs/job-<id>.log`. Then it writes the result and notifies.
- **State.** One file for each job, `~/.factory/jobs/<id>.json` (schema `job-state.schema.json`): `last_slot`, `last_started`, `last_finished` (null while running or after a crash), `last_exit` and `reason` (`exit`, `timeout`, `no_cwd`, `not_found`, or null on success). Only that job's wrapper writes it, under the job's lock; the tick only reads it. A state file that fails its schema, or holds a timestamp with no offset, counts as no state.
- **Errors.** An invalid `jobs.yaml` (schema, duplicate id, bad `env_file` line) starts no job, is reported in `tick.json` `errors` as `config.invalid`, and the rest of the tick runs. A `jobs.yaml` that cannot be read or is not UTF-8 is the same error, and an unexpected error in the jobs pass is reported as `internal` and never stops the sync and run passes. A command that cannot be launched for any reason (not found, not executable, a script with no interpreter) is a failed run with reason `not_found`. On Linux the tick's systemd service sets `KillMode=process`, so the tick ending does not kill the jobs it started. With no `jobs.yaml`, the tick does what it did before.

Acceptance criteria:



## Decisions

A row changes only through a new `proposed` ADR in `docs/adr/`. To read a folded ADR in full, see `docs/adr/README.md`; the Id cell is the file name without `.md`.

| Rule | Why | Not chosen | Id |
| --- | --- | --- | --- |
| Parse the CLI with `argparse`. Two entry points: `python -m factory_engine` for the repo engine, and the `factory` console script from `factory-launcher` for the machine launcher. | `argparse` adds no dependency, and two entry points follow the split in section 18. | `click-or-typer` (a new dependency in every kit snapshot); `one-entry-point` (machine commands need no engine choice). | `2026-11-16-cli-parser-and-entry-points` (owner decision 2026-11-16) |
| `factory decide` takes its answers as trailing `ID=option` tokens, read with `parse_known_args`. Any other token is a usage error, exit 2. There is no `--choice` flag. | The spec, module 11 and the dashboard already use the positional form, and it parses on both supported Pythons. | `choice-flag-amend-spec` (edit the spec, module 11, the router skill and the dashboard); `both-forms` (two ways to do one thing). | `2026-11-17-decide-answers-are-positional-tokens` (M1) |
| A run uses the engine in its own kit snapshot, selected with `PYTHONPATH`. A missing engine fails with `kit.no_engine` unless `--installed-engine` is given. The engine copy leaves out its `tests/` folder. | A run keeps the engine it was created with, with no new dependency. The per-snapshot venv waits for phase 1b. | `per-snapshot-venv`; `launcher-installed-engine`; `fall-back-with-warning`; `engine-with-tests`. | `2026-11-20-which-engine-serves-each-repo` (owner decision 2026-11-21, D1) |
| The end-to-end CLI test runs the shipped `bug-fix` workflow on a seeded repo, driven only through the CLI, with its `cmd` gates stubbed through `gates.use_command_runner` and a scripted `FakeWorkerAdapter`. The run stops at `propose`, is answered with `factory decide`, and finishes. | The test runs a real shipped workflow, so it catches what a fixture would hide. | `keep-chore` (keep `chore` and change the spec line); `fixture-workflow` (a test-only workflow shaped like bug-fix). | 2026-11-17-cli-end-to-end-test-runs-bug-fix (chosen recommended option `bug-fix-stubbed-gates`) |
| A machine file, `~/.factory/jobs.yaml`, lists commands with a local time or an interval, and each `factory tick` starts every job that is due as a detached process in the job's own folder. The tick starts no worker and no run for a job, and the job's command is not sandboxed. Owner decision in chat, 2027-01-01 (scope). | One scheduled entry already exists (`tick`), so a jobs step reuses its lock, logs and install, and catch-up for a missed slot lives in one place. A worker cannot run the first job: its Bash has no network, it writes only in its worktree, and its prompt forbids a commit or a push. | A separate scheduler project (copies the tick lock, logs, notification and install). One plist for each job (no single file, no catch-up). A `prompt` workflow run by a worker (the sandbox blocks the first job). | `2027-01-01-scheduled-jobs-in-the-launcher` |
| A scheduled job may spend tokens every day (a `claude -p` command). Nothing limits it except its `timeout_minutes`, since budget caps are on hold. Owner decision in chat, 2027-01-01 (recurring spend). | The first job is a daily `claude -p` run, and vision section 6 says the factory is not a spend limiter yet. | A budget cap for each job (budget caps are on hold). | `2027-01-01-scheduled-jobs-in-the-launcher` |
| A job may write files, push a branch and open a pull request under the owner's name with no review, as the owner does by hand. The factory does not review, limit or roll back a job's command. Owner decision in chat, 2027-01-01 (unattended writes). | The job runs the owner's own command on the owner's own machine and account. | Run jobs only in a worker (the sandbox blocks the first job). | `2027-01-01-scheduled-jobs-in-the-launcher` |
| A job may name an `env_file` of `KEY=VALUE` lines. The tick parses it, never sources it, puts its values in the job's environment, and never logs a value or stores one in `jobs.yaml` or a state file. No secret goes in `jobs.yaml`. Owner decision, 2027-01-01, accepting the ADR (credentials). | None recorded: the ADR names the trigger (the tick reads `env_file` and puts its values in an unsandboxed command's environment) and keeps "no secret in `jobs.yaml`" as a rule every option must keep. | None recorded: the ADR lists no alternative for this trigger. | `2027-01-01-scheduled-jobs-in-the-launcher` |
| Two new data formats: `~/.factory/jobs.yaml` (schema `jobs.schema.json`) and one state file for each job, `~/.factory/jobs/<id>.json` (schema `job-state.schema.json`), written only by that job's wrapper under the job's lock. Owner decision, 2027-01-01, accepting the ADR (data formats). | None recorded: the ADR names the two files, their schemas and that only the job's wrapper writes its file. | None recorded: the ADR lists no alternative for this trigger. Its first draft named one shared `jobs-state.json`; the review fix moved it to one file for each job, as issue #530 specifies. | `2027-01-01-scheduled-jobs-in-the-launcher` |
| A job's `when` may be a cron expression, `{cron: "30 7 * * 1-5"}`, five fields in local time. The `croniter` library (`>=6.2,<8`) finds the latest match; the launcher refuses `@daily`, a sixth field and an expression that never matches. Owner decision in chat, 2027-01-01, accepting the ADR (dependency). | The owner asked for cron syntax. A maintained library is the smaller risk than a hand-written parser for the day-of-month and weekday rule, and it needs only one added dependency. | A hand-written 5-field parser (about 60 lines, no dependency); leaving `at` and `days` as the only form. | `2027-01-01-cron-when-and-env-from` |
| A machine's job environment comes from its `env_file` (`KEY=VALUE` lines, parsed, never sourced) or from a command the owner writes that sources the owner's shell (`zsh -c 'source ~/.config/env.sh && ...'`). The tick adds no new key for the second form. Owner decision in chat, 2027-01-01, choosing option 3 of the ADR. | `~/.config/env.sh` builds `ANTHROPIC_AUTH_TOKEN` through `useprofile` in shell code, so a parser that never sources cannot reproduce it. An explicit `source` in the owner's own command keeps one source of the secrets and makes profile switching work. | One shared `env_file` kept as a copy (goes stale on a key rotation); an `env_from` key that parses a file (cannot reach the profile's token); running a job through `zsh -lc` (the `.zshrc` runs unattended). | `2027-01-01-cron-when-and-env-from` |
