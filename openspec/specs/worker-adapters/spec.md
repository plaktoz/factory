---
module: 9
build_wave: "2"
---
# worker-adapters Specification

## Purpose
Every worker adapter implements one contract, so adding a harness changes no workflow file. Phase 1 ships the Claude adapter, and a repo may choose the Codex adapter (`harness: codex`, module 3); its design and open proofs are in `docs/design/phase-2.md` P2-1.

## Requirements

### Requirement: The Claude adapter runs headless in the task worktree, with only the declared environment plus `FACTORY_TASK_D
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The Claude adapter runs headless in the task worktree, with only the d
- **CRITERION:** The Claude adapter runs headless in the task worktree, with only the declared environment plus `FACTORY_TASK_DIR`. (test: factory/engine/tests/workers/test_claude_adapter.py::test_the_worker_runs_headless_in_the_task_worktree, ::test_the_child_gets_only_the_declared_variables_and_the_task_dir)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_the_worker_runs_headless_in_the_task_worktree` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_the_worker_runs_headless_in_the_task_worktree

### Requirement: A skill task whose stage has a `{schema: stage-report}` gate gets a prompt that lists the schema's required ke
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A skill task whose stage has a `{schema: stage-report}` gate gets a pr
- **CRITERION:** A skill task whose stage has a `{schema: stage-report}` gate gets a prompt that lists the schema's required keys and a claims example, the example passes the schema, and the skill is linked in the task's own worktree. (test: factory/engine/tests/workers/test_prompt_and_ledger.py::test_the_prompt_lists_the_required_keys_and_a_claims_example_for_a_stage_report, ::test_every_schema_example_in_a_prompt_passes_its_own_schema; factory/engine/tests/engine/test_schema_gate_retries_the_task.py::test_a_skill_task_is_told_its_gates_schema_and_its_task_worktree_has_the_skill_link)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_prompt_and_ledger.py::test_the_prompt_lists_the_required_keys_and_a_claims_example_for_a_stage_report` passes
- **Test:** factory/engine/tests/workers/test_prompt_and_ledger.py::test_the_prompt_lists_the_required_keys_and_a_claims_example_for_a_stage_report

### Requirement: The prompt contains the skill reference, scope and deny paths, the helper policy in plain words, feedback reco
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The prompt contains the skill reference, scope and deny paths, the hel
- **CRITERION:** The prompt contains the skill reference, scope and deny paths, the helper policy in plain words, feedback records, delivered notes and the output schema. (test: factory/engine/tests/workers/test_claude_adapter.py::test_the_prompt_carries_the_skill_scope_helpers_feedback_notes_and_schema, ::test_a_practice_pack_appears_as_a_path_and_one_line_never_its_text)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_the_prompt_carries_the_skill_scope_helpers_feedback_notes_and_schema` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_the_prompt_carries_the_skill_scope_helpers_feedback_notes_and_schema

### Requirement: Token counts are parsed from each CLI's output, and are `null` when not reported
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Token counts are parsed from each CLI's output, and are `null` when no
- **CRITERION:** Token counts are parsed from each CLI's output, and are `null` when not reported. (test: factory/engine/tests/workers/test_claude_adapter.py::test_tokens_are_parsed_from_the_result, ::test_tokens_are_null_when_the_result_reports_none)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_tokens_are_parsed_from_the_result` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_tokens_are_parsed_from_the_result

### Requirement: With no model in task, stage or harness config, the Claude command line has no `--model` flag, and `models_obs
The module SHALL meet the criterion named in the scenario below.

#### Scenario: With no model in task, stage or harness config, the Claude command lin
- **CRITERION:** With no model in task, stage or harness config, the Claude command line has no `--model` flag, and `models_observed` holds the `modelUsage` keys of the recorded result. (test: factory/engine/tests/workers/test_claude_adapter.py::test_with_no_model_in_config_the_command_has_no_model_flag_and_models_come_from_modelusage)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_with_no_model_in_config_the_command_has_no_model_flag_and_models_come_from_modelusage` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_with_no_model_in_config_the_command_has_no_model_flag_and_models_come_from_modelusage

### Requirement: With no model in config, a worker started from a scrubbed environment still receives `ANTHROPIC_MODEL` when th
The module SHALL meet the criterion named in the scenario below.

#### Scenario: With no model in config, a worker started from a scrubbed environment 
- **CRITERION:** With no model in config, a worker started from a scrubbed environment still receives `ANTHROPIC_MODEL` when the machine has it, and the same worker without it ends as `model_not_found` and needs a human. A test with the stub binary replays both. (test: factory/engine/tests/workers/test_claude_adapter.py::test_anthropic_model_from_the_machine_reaches_a_scrubbed_worker_with_no_flag, ::test_without_anthropic_model_the_worker_ends_as_model_not_found_and_needs_a_human (stub binary))
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_anthropic_model_from_the_machine_reaches_a_scrubbed_worker_with_no_flag` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_anthropic_model_from_the_machine_reaches_a_scrubbed_worker_with_no_flag

### Requirement: A `--model` flag wins over `ANTHROPIC_MODEL`, and an empty `ANTHROPIC_MODEL` is passed as unset
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A `--model` flag wins over `ANTHROPIC_MODEL`, and an empty `ANTHROPIC_
- **CRITERION:** A `--model` flag wins over `ANTHROPIC_MODEL`, and an empty `ANTHROPIC_MODEL` is passed as unset. (test: factory/engine/tests/workers/test_claude_adapter.py::test_a_model_flag_from_the_task_wins_over_anthropic_model, ::test_an_empty_anthropic_model_is_passed_as_unset)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_a_model_flag_from_the_task_wins_over_anthropic_model` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_a_model_flag_from_the_task_wins_over_anthropic_model

### Requirement: A worker started from a scrubbed environment receives `ANTHROPIC_BASE_URL` from the machine's environment, as
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A worker started from a scrubbed environment receives `ANTHROPIC_BASE_
- **CRITERION:** A worker started from a scrubbed environment receives `ANTHROPIC_BASE_URL` from the machine's environment, as it does the key or token and the model. With the variable missing or empty, the worker ends as `auth` (`Not logged in`) and needs a human. A test with the stub binary replays both. (test: factory/engine/tests/workers/test_claude_adapter.py::test_the_base_url_reaches_the_worker_from_the_machine_when_the_config_does_not_declare_it, ::test_a_missing_base_url_ends_as_auth_and_needs_a_human (stub binary))
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_the_base_url_reaches_the_worker_from_the_machine_when_the_config_does_not_declare_it` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_the_base_url_reaches_the_worker_from_the_machine_when_the_config_does_not_declare_it

### Requirement: A recorded result with two `modelUsage` keys gives both names in `models_observed`, and tokens summed across t
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A recorded result with two `modelUsage` keys gives both names in `mode
- **CRITERION:** A recorded result with two `modelUsage` keys gives both names in `models_observed`, and tokens summed across them. (test: factory/engine/tests/workers/test_claude_adapter.py::test_a_result_with_two_modelusage_keys_gives_both_names_and_summed_tokens)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_a_result_with_two_modelusage_keys_gives_both_names_and_summed_tokens` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_a_result_with_two_modelusage_keys_gives_both_names_and_summed_tokens

### Requirement: `worker.log` has a running worker's output before the attempt ends, and a secret split across two writes is ma
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `worker.log` has a running worker's output before the attempt ends, an
- **CRITERION:** `worker.log` has a running worker's output before the attempt ends, and a secret split across two writes is masked. (test: factory/engine/tests/workers/test_log_tail.py::test_a_secret_split_across_two_writes_is_never_in_the_log, ::test_wait_tailing_copies_output_while_the_process_is_still_running, and the three adapter tests named in module 12)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_log_tail.py::test_a_secret_split_across_two_writes_is_never_in_the_log` passes
- **Test:** factory/engine/tests/workers/test_log_tail.py::test_a_secret_split_across_two_writes_is_never_in_the_log

### Requirement: Secret values never appear in `worker.log`
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Secret values never appear in `worker.log`
- **CRITERION:** Secret values never appear in `worker.log`. (test: factory/engine/tests/workers/test_claude_adapter.py::test_secret_values_never_appear_in_the_worker_log)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_secret_values_never_appear_in_the_worker_log` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_secret_values_never_appear_in_the_worker_log

### Requirement: A Claude worker runs with `--output-format stream-json --verbose`; `worker.log` shows each message, tool call
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A Claude worker runs with `--output-format stream-json --verbose`; `wo
- **CRITERION:** A Claude worker runs with `--output-format stream-json --verbose`; `worker.log` shows each message, tool call and tool result as plain text while the worker runs, never a raw event; tokens and models still come from the stream's `result` line. (test: factory/engine/tests/workers/test_claude_adapter.py::test_the_worker_runs_with_the_streaming_output, ::test_a_streamed_result_gives_its_tokens_and_models, ::test_the_worker_log_shows_each_message_as_plain_text_not_raw_events, ::test_a_streamed_message_reaches_the_worker_log_while_the_worker_is_still_running; fixture `recorded/stream.jsonl`, recorded from Claude Code 2.1.330 on 2026-11-21)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_the_worker_runs_with_the_streaming_output` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_the_worker_runs_with_the_streaming_output

### Requirement: `stop` ends the worker and any helper sessions it started
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `stop` ends the worker and any helper sessions it started
- **CRITERION:** `stop` ends the worker and any helper sessions it started. (test: factory/engine/tests/workers/test_claude_adapter.py::test_stop_ends_the_worker_and_its_helper_sessions)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_stop_ends_the_worker_and_its_helper_sessions` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_stop_ends_the_worker_and_its_helper_sessions

### Requirement: The same request gives gate evidence of the same shape with helpers off and on
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The same request gives gate evidence of the same shape with helpers of
- **CRITERION:** The same request gives gate evidence of the same shape with helpers off and on. (test: factory/engine/tests/workers/test_prompt_and_ledger.py::test_the_same_request_gives_gate_evidence_of_the_same_shape_with_helpers_off_and_on, factory/engine/tests/workers/test_claude_adapter.py::test_helpers_on_and_off_give_attempt_evidence_of_the_same_shape)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_prompt_and_ledger.py::test_the_same_request_gives_gate_evidence_of_the_same_shape_with_helpers_off_and_on` passes
- **Test:** factory/engine/tests/workers/test_prompt_and_ledger.py::test_the_same_request_gives_gate_evidence_of_the_same_shape_with_helpers_off_and_on

### Requirement: `FakeWorkerAdapter` can script success, failure, timeout and artifact contents per task
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `FakeWorkerAdapter` can script success, failure, timeout and artifact 
- **CRITERION:** `FakeWorkerAdapter` can script success, failure, timeout and artifact contents per task. (test: factory/engine/tests/workers/test_prompt_and_ledger.py::test_the_fake_scripts_success_failure_and_timeout_per_task, ::test_the_fake_writes_each_tasks_artifact_into_its_task_folder)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_prompt_and_ledger.py::test_the_fake_scripts_success_failure_and_timeout_per_task` passes
- **Test:** factory/engine/tests/workers/test_prompt_and_ledger.py::test_the_fake_scripts_success_failure_and_timeout_per_task

### Requirement: A worker that tries to write `task.json`, `notes.jsonl` or anything in the run folder outside `work/` is block
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A worker that tries to write `task.json`, `notes.jsonl` or anything in
- **CRITERION:** A worker that tries to write `task.json`, `notes.jsonl` or anything in the run folder outside `work/` is blocked by the sandbox, and the engine never reads such a change. (test: factory/engine/tests/workers/test_sandbox_criteria.py::test_a_worker_cannot_change_task_json_or_notes_and_the_engine_reads_the_originals, real srt through CommandAdapter on a real run layout; the Claude sandbox half has no test)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_sandbox_criteria.py::test_a_worker_cannot_change_task_json_or_notes_and_the_engine_reads_the_originals` passes
- **Test:** factory/engine/tests/workers/test_sandbox_criteria.py::test_a_worker_cannot_change_task_json_or_notes_and_the_engine_reads_the_originals

### Requirement: Every Claude attempt starts with a settings file that has `sandbox.enabled: true`, `failIfUnavailable: true`,
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Every Claude attempt starts with a settings file that has `sandbox.ena
- **CRITERION:** Every Claude attempt starts with a settings file that has `sandbox.enabled: true`, `failIfUnavailable: true`, `denyRead` for the factory home and the credential folders, `allowRead` for the task's own `work/` folder, and `allowWrite` for the worktree and that folder only. The file is deleted when the attempt ends. (test: factory/engine/tests/workers/test_claude_adapter.py::test_every_attempt_has_a_settings_file_with_the_required_sandbox_rules, ::test_the_settings_file_and_mcp_config_are_deleted_when_the_attempt_ends)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_every_attempt_has_a_settings_file_with_the_required_sandbox_rules` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_every_attempt_has_a_settings_file_with_the_required_sandbox_rules

### Requirement: With the sandbox on, an interpreter and `cat` each fail to read a canary file in the factory home, the worker
The module SHALL meet the criterion named in the scenario below.

#### Scenario: With the sandbox on, an interpreter and `cat` each fail to read a cana
- **CRITERION:** With the sandbox on, an interpreter and `cat` each fail to read a canary file in the factory home, the worker still reads its own `progress.md`, and `git status`, `git diff` and `git add` work in the task worktree. (test: factory/engine/tests/workers/test_sandbox_criteria.py::test_a_sandboxed_command_cannot_read_a_canary_in_the_factory_home_but_reads_its_progress, ::test_git_status_diff_and_add_work_in_the_task_worktree_under_the_sandbox, real srt)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_sandbox_criteria.py::test_a_sandboxed_command_cannot_read_a_canary_in_the_factory_home_but_reads_its_progress` passes
- **Test:** factory/engine/tests/workers/test_sandbox_criteria.py::test_a_sandboxed_command_cannot_read_a_canary_in_the_factory_home_but_reads_its_progress

### Requirement: With the sandbox on, the Read tool fails to read a canary file in the factory home
The module SHALL meet the criterion named in the scenario below.

#### Scenario: With the sandbox on, the Read tool fails to read a canary file in the 
- **CRITERION:** With the sandbox on, the Read tool fails to read a canary file in the factory home. (not ticked: the Read tool is Claude's own tool, so only a live Claude worker can try it. `canary_claude` (claude.py) runs that route in `factory doctor` (its Read-tool route is `read-tool`), and `kit/test_doctor_harness.py` checks only that doctor calls it, with the function stubbed. No test runs it against a real worker, and nothing in `.github/workflows` sets `FACTORY_LIVE=1`)
- **WHEN** the module is built
- **THEN** this criterion is met
- **Test:** none, because the Read tool is Claude's own tool, so only a live Claude worker can try it. `canary_claude` (claude.py) runs that route in `factory doctor` (its Read-tool route is `read-tool`), and `kit/test_doctor_harness.py` checks only that doctor calls it, with the function stubbed. No test runs it against a real worker, and nothing in `.github/workflows` sets `FACTORY_LIVE=1`

### Requirement: A write succeeds inside the worktree and the task folder, and fails outside both
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A write succeeds inside the worktree and the task folder, and fails ou
- **CRITERION:** A write succeeds inside the worktree and the task folder, and fails outside both. (not ticked: a write to `/tmp/claude` succeeds under srt 0.0.83, which always allows that path. The owner kept it open as a recorded known limit (decision `2026-11-24-srt-tmp-claude-known-limit`, row in the Decisions table below), so this line cannot pass as written. The strict xfail `test_sandbox_criteria.py::test_a_command_cannot_write_to_srts_builtin_temp_path_outside_the_worktree_and_task_folder` records it. The in-folder and outside-folder halves pass: test_command_adapter.py::test_a_command_can_write_inside_the_worktree_and_task_folder_but_not_outside_both)
- **WHEN** the module is built
- **THEN** this criterion is met
- **Test:** none, because a write to `/tmp/claude` succeeds under srt 0.0.83, which always allows that path. The owner kept it open as a recorded known limit (decision `2026-11-24-srt-tmp-claude-known-limit`, row in the Decisions table below), so this line cannot pass as written. The strict xfail `test_sandbox_criteria.py::test_a_command_cannot_write_to_srts_builtin_temp_path_outside_the_worktree_and_task_folder` records it. The in-folder and outside-folder halves pass: test_command_adapter.py::test_a_command_can_write_inside_the_worktree_and_task_folder_but_not_outside_both

### Requirement: When the sandbox cannot start, the attempt fails and the worker does not run unsandboxed. The stub binary in t
The module SHALL meet the criterion named in the scenario below.

#### Scenario: When the sandbox cannot start, the attempt fails and the worker does n
- **CRITERION:** When the sandbox cannot start, the attempt fails and the worker does not run unsandboxed. The stub binary in the adapter tests replays this case. Each failure type has its own code in the [error-code catalogue](../shared-contracts/spec.md#18-shared-contracts) (the `sandbox.*` rows). Tested on 2026-11-14 on Claude Code 2.1.325: a sandbox the OS refuses to start fails the command with `sandbox_apply: Operation not permitted`, exit 71 (`sandbox.unavailable`). A settings field with a wrong type exits 1 with "sandbox required but unavailable... failed validation" (`sandbox.settings_invalid`). A missing file exits 1 with "Settings file not found" (`sandbox.settings_unreadable`). A file that is not JSON at all exits 0 and **runs with no sandbox** (a `cat` of a denied file succeeded), so the adapter parses the file before it starts the worker and raises `sandbox.settings_unparseable`. An unknown key is accepted and ignored, so a misspelled key does not fail. Not shown by the tests: what `failIfUnavailable` changes on a machine whose sandbox cannot start, because with the flag off the same command also failed. (test: factory/engine/tests/workers/test_claude_adapter.py::test_a_sandbox_that_cannot_start_fails_the_attempt_and_is_not_run_unsandboxed, ::test_a_settings_field_refused_by_claude_is_sandbox_settings_invalid, ::test_a_missing_settings_file_reported_by_claude_is_sandbox_settings_unreadable)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_a_sandbox_that_cannot_start_fails_the_attempt_and_is_not_run_unsandboxed` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_a_sandbox_that_cannot_start_fails_the_attempt_and_is_not_run_unsandboxed

### Requirement: A worker starts with exactly the MCP servers its stage and task allow, and none of the user's personal servers
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A worker starts with exactly the MCP servers its stage and task allow,
- **CRITERION:** A worker starts with exactly the MCP servers its stage and task allow, and none of the user's personal servers. (test: factory/engine/tests/workers/test_claude_adapter.py::test_the_mcp_config_holds_only_the_servers_the_task_is_given, ::test_a_task_with_no_mcp_gets_an_empty_server_list, ::test_the_isolation_flags_are_passed)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_the_mcp_config_holds_only_the_servers_the_task_is_given` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_the_mcp_config_holds_only_the_servers_the_task_is_given

### Requirement: A skill task's worker request carries its stage's MCP servers, none when the stage names none, and a server the machine file does not define stops the task naming it
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A skill task's worker request carries its stage's MCP servers
- **CRITERION:** Given a stage whose `mcp` entry names a server, when its skill task starts, the worker request (`TaskContext.mcp`) carries that server, with `${...}` left unresolved, and a command task gets none. Given a stage with no servers, the request carries none. A named server the machine file does not define stops the task with `config.invalid` naming the server, before any task state is written. Each adapter passes the servers in its own format: Claude a JSON MCP config, Codex `-c mcp_servers.*` overrides, refusing a URL or keyed server with `config.invalid` (#426). (test: factory/engine/tests/engine/test_mcp_servers.py::test_a_stage_that_names_a_server_gives_its_worker_that_server, ::test_a_stage_with_no_entry_uses_the_default_list, ::test_a_stage_with_no_servers_gives_its_worker_none, ::test_a_named_server_that_is_not_configured_stops_the_task_with_a_config_error_naming_it, factory/engine/tests/config/test_stage_mcp_servers.py, factory/engine/tests/workers/test_codex_adapter.py::test_the_worker_is_started_with_the_tasks_mcp_servers, ::test_a_server_codex_cannot_be_given_stops_the_attempt_naming_it, commit 0ba74f7)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_mcp_servers.py::test_a_stage_that_names_a_server_gives_its_worker_that_server` passes
- **Test:** factory/engine/tests/engine/test_mcp_servers.py::test_a_stage_that_names_a_server_gives_its_worker_that_server

### Requirement: The prompt lists practice packs as paths with one-line descriptions, never their full text
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The prompt lists practice packs as paths with one-line descriptions, n
- **CRITERION:** The prompt lists practice packs as paths with one-line descriptions, never their full text. (test: factory/engine/tests/workers/test_claude_adapter.py::test_a_practice_pack_appears_as_a_path_and_one_line_never_its_text)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_a_practice_pack_appears_as_a_path_and_one_line_never_its_text` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_a_practice_pack_appears_as_a_path_and_one_line_never_its_text

### Requirement: The `helpers-ledger` gate judges each task by that task's own `helpers:` mode and maximum
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The `helpers-ledger` gate judges each task by that task's own `helpers
- **CRITERION:** The `helpers-ledger` gate judges each task by that task's own `helpers:` mode and maximum: a ledger within the maximum passes and one over it fails. (test: factory/engine/tests/engine/test_helpers_ledger_policy.py::test_the_ledger_gate_passes_a_ledger_within_the_tasks_helper_maximum, ::test_the_ledger_gate_fails_a_ledger_over_the_tasks_helper_maximum; issue #455)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_helpers_ledger_policy.py::test_the_ledger_gate_passes_a_ledger_within_the_tasks_helper_maximum` passes
- **Test:** factory/engine/tests/engine/test_helpers_ledger_policy.py::test_the_ledger_gate_passes_a_ledger_within_the_tasks_helper_maximum

### Requirement: The prompt's output instruction names the absolute path of the artifact, `progress.md` and the ledger, not onl
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The prompt's output instruction names the absolute path of the artifac
- **CRITERION:** The prompt's output instruction names the absolute path of the artifact, `progress.md` and the ledger, not only `$FACTORY_TASK_DIR`. (test: factory/engine/tests/workers/test_prompt_and_ledger.py::test_the_prompt_gives_the_real_task_folder_path_not_only_the_variable, factory/engine/tests/workers/test_own_skills_against_fake.py::test_each_own_skill_resolves_and_its_prompt_names_the_skill_and_artifact; real run 2026-11-21: the chore `change` task wrote `change.json` on its first attempt, where it had failed three times before)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_prompt_and_ledger.py::test_the_prompt_gives_the_real_task_folder_path_not_only_the_variable` passes
- **Test:** factory/engine/tests/workers/test_prompt_and_ledger.py::test_the_prompt_gives_the_real_task_folder_path_not_only_the_variable

### Requirement: Every `cmd` task and gate command runs under `srt` with the worker's read and write rules. An argument such as
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Every `cmd` task and gate command runs under `srt` with the worker's r
- **CRITERION:** Every `cmd` task and gate command runs under `srt` with the worker's read and write rules. An argument such as `c;touch X` or `$(touch Y)` reaches the program as one argument and creates no file. Exit codes 0, 3 and 127 arrive unchanged. (test: factory/engine/tests/workers/test_sandbox_criteria.py::test_a_cmd_argument_with_shell_syntax_reaches_the_program_as_one_argument_and_creates_no_file, ::test_a_cmd_exit_code_arrives_unchanged_through_srt, real srt; factory/engine/tests/gates/test_gate_runner_real.py::test_a_real_gate_command_cannot_read_the_factory_home, real srt)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_sandbox_criteria.py::test_a_cmd_argument_with_shell_syntax_reaches_the_program_as_one_argument_and_creates_no_file` passes
- **Test:** factory/engine/tests/workers/test_sandbox_criteria.py::test_a_cmd_argument_with_shell_syntax_reaches_the_program_as_one_argument_and_creates_no_file

### Requirement: A plugin script and a Python function run under `srt` with the worker's read and write rules, and the same arg
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A plugin script and a Python function run under `srt` with the worker'
- **CRITERION:** A plugin script and a Python function run under `srt` with the worker's read and write rules, and the same argument and exit-code checks hold for them. (test: factory/engine/tests/workers/test_command_adapter.py::test_a_plugin_script_or_function_cannot_read_the_factory_home[script], [python], ::test_a_plugin_script_or_function_writes_only_inside_the_worktree_and_task_folder[script], [python], ::test_a_plugin_script_argument_with_shell_syntax_reaches_it_as_one_argument_and_creates_no_file, ::test_a_plugin_function_result_arrives_as_its_exit_code_through_srt, ::test_a_plugin_script_exit_1_is_a_check_failure_and_exit_2_a_task_error, real srt; through the engine: factory/engine/tests/engine/test_plugin_tasks.py::test_a_plugin_script_runs_from_its_plugin_folder_and_writes_its_artifact, commit 571c643)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_command_adapter.py::test_a_plugin_script_or_function_cannot_read_the_factory_home` passes
- **Test:** factory/engine/tests/workers/test_command_adapter.py::test_a_plugin_script_or_function_cannot_read_the_factory_home

### Requirement: A task that runs `npm`, `mvn` or `go` writes its cache under its own `work/` folder, and a write to `~/.npm` s
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A task that runs `npm`, `mvn` or `go` writes its cache under its own `
- **CRITERION:** A task that runs `npm`, `mvn` or `go` writes its cache under its own `work/` folder, and a write to `~/.npm` still fails. (test: factory/engine/tests/workers/test_sandbox_criteria.py::test_npm_writes_its_cache_under_the_task_folder_and_a_write_to_home_npm_fails, ::test_go_build_writes_its_cache_under_the_task_folder, ::test_maven_writes_its_repository_under_the_task_folder, real runs of each tool under srt)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_sandbox_criteria.py::test_npm_writes_its_cache_under_the_task_folder_and_a_write_to_home_npm_fails` passes
- **Test:** factory/engine/tests/workers/test_sandbox_criteria.py::test_npm_writes_its_cache_under_the_task_folder_and_a_write_to_home_npm_fails

### Requirement: A task that runs `pip` writes its cache under its own `work/` folder and nowhere else
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A task that runs `pip` writes its cache under its own `work/` folder a
- **CRITERION:** A task that runs `pip` writes its cache under its own `work/` folder and nowhere else. (not ticked: `cache_env` (runtime.py) sets `PIP_CACHE_DIR` under `work/cache/pip`, but no test runs `pip` under srt. Known: a pip build step writes outside `work/`, to `/private/tmp/claude` (the `/tmp/claude` known limit above). Not checked here: where a download cache lands, because the sandbox blocks the package index from this machine)
- **WHEN** the module is built
- **THEN** this criterion is met
- **Test:** none, because `cache_env` (runtime.py) sets `PIP_CACHE_DIR` under `work/cache/pip`, but no test runs `pip` under srt. Known: a pip build step writes outside `work/`, to `/private/tmp/claude` (the `/tmp/claude` known limit above). Not checked here: where a download cache lands, because the sandbox blocks the package index from this machine

### Requirement: `factory doctor` fails when `srt` is missing, when Node is older than 22.12, or when the canary finds an open
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `factory doctor` fails when `srt` is missing, when Node is older than 
- **CRITERION:** `factory doctor` fails when `srt` is missing, when Node is older than 22.12, or when the canary finds an open route under `srt`. (test: factory/engine/tests/workers/test_command_adapter.py::test_doctor_fails_when_srt_is_missing, ::test_doctor_fails_when_node_is_older_than_22_12, ::test_the_srt_canary_names_an_open_route_when_the_settings_leave_one, run with srt 0.0.83 on 2026-11-22; factory/engine/tests/kit/test_doctor_harness.py::test_doctor_includes_the_harness_checks_and_fails_when_one_does)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_command_adapter.py::test_doctor_fails_when_srt_is_missing` passes
- **Test:** factory/engine/tests/workers/test_command_adapter.py::test_doctor_fails_when_srt_is_missing

### Requirement: The adapter parses each per-attempt settings file before it starts the worker. A file that is not JSON fails t
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The adapter parses each per-attempt settings file before it starts the
- **CRITERION:** The adapter parses each per-attempt settings file before it starts the worker. A file that is not JSON fails the attempt with `sandbox.settings_unparseable` and the worker does not start. Checked by a test with `{not json`, which Claude alone would run with no sandbox. (test: factory/engine/tests/workers/test_claude_adapter.py::test_a_settings_file_that_is_not_json_stops_the_attempt_before_the_worker_starts, ::test_start_stops_before_the_worker_runs_when_the_settings_file_is_not_json (start() raises sandbox.settings_unparseable, the stub claude never runs, and the attempt folder is removed))
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_a_settings_file_that_is_not_json_stops_the_attempt_before_the_worker_starts` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_a_settings_file_that_is_not_json_stops_the_attempt_before_the_worker_starts

### Requirement: `factory doctor` fails with `config.no_credentials` and a hint when neither `ANTHROPIC_API_KEY` nor `ANTHROPIC
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `factory doctor` fails with `config.no_credentials` and a hint when ne
- **CRITERION:** `factory doctor` fails with `config.no_credentials` and a hint when neither `ANTHROPIC_API_KEY` nor `ANTHROPIC_AUTH_TOKEN` is set for a Claude harness. (test: factory/engine/tests/workers/test_claude_adapter.py::test_doctor_fails_with_no_credentials_and_names_the_variables)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_doctor_fails_with_no_credentials_and_names_the_variables` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_doctor_fails_with_no_credentials_and_names_the_variables

### Requirement: A worker gets no `GH_TOKEN`. `factory doctor` runs the sandbox canary on every run of `doctor`, fails with the
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A worker gets no `GH_TOKEN`. `factory doctor` runs the sandbox canary 
- **CRITERION:** A worker gets no `GH_TOKEN`. `factory doctor` runs the sandbox canary on every run of `doctor`, fails with the route named when a read route or the outside write is not blocked, and fails when the sandbox cannot start. (test: factory/engine/tests/workers/test_claude_adapter.py::test_the_child_gets_only_the_declared_variables_and_the_task_dir, ::test_a_harness_config_cannot_hand_a_worker_a_github_token; factory/engine/tests/workers/test_command_adapter.py::test_the_srt_canary_passes_on_the_real_sandbox; factory/engine/tests/kit/test_doctor_harness.py::test_a_healthy_machine_runs_the_sandbox_canary_the_claude_canary_and_the_probe. A real `api._harness_checks(False)` on 2026-11-22 ran all five checks in 20 s and every one passed)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_the_child_gets_only_the_declared_variables_and_the_task_dir` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_the_child_gets_only_the_declared_variables_and_the_task_dir

### Requirement: The `doctor` probe worker loads none of your personal instructions, plugins, hooks or MCP servers, and the che
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The `doctor` probe worker loads none of your personal instructions, pl
- **CRITERION:** The `doctor` probe worker loads none of your personal instructions, plugins, hooks or MCP servers, and the check fails when one appears. (not ticked: the plugin, MCP server and hook checks are proven against the stub (tests/workers/test_claude_adapter.py::test_the_probe_fails_when_a_personal_plugin_or_mcp_server_reaches_the_worker, ::test_the_probe_fails_when_a_hook_runs_in_the_worker, ::test_the_probe_passes_when_only_builtin_plugins_are_loaded). Personal instructions: a real worker does not load them with the attempt's flag, shown live on 2026-11-26 (`tests/workers/test_live_smoke.py::test_a_real_worker_does_not_load_a_personal_claude_md`: a sentinel in `~/.claude/CLAUDE.md` under a throwaway `HOME` stays out of the reply with `--setting-sources project`, and the test fails when the adapter's flag is changed to `project,user`). Still not shown: that `doctor`'s probe fails when one appears, because `probe_isolation` (claude.py) cannot see a loaded CLAUDE.md, since the init event does not list one. Instructions in the user config folder are now the next criterion's (row `2026-12-23-doctor-checks-personal-claude-md`); a `CLAUDE.md` in a parent folder of the worktree stays open here, #486: a leak shown live on 2026-12-24 by `tests/workers/test_live_smoke.py::test_a_worker_under_the_default_worktree_root_loads_no_parent_claude_md`, still a strict `xfail`. The attempt's settings list each parent instruction file under `claudeMdExcludes` (row `2026-12-28-worker-parent-claude-md`, owner, 2026-12-31), by path and by symlink target; the exclusion is built and its settings content is proven against the stub by `test_the_settings_list_each_parent_instruction_file_under_claude_md_excludes` and `test_a_symlinked_parent_instruction_file_is_excluded_by_its_target_too`. A live run after the change (2027-01-01) failed in the test's control call, before the leak check: the worker ended on its fixture task's stage report and showed none of the user sentinels. So the live proof is blocked by the control's fixture, and this stays open)
- **WHEN** the module is built
- **THEN** this criterion is met
- **Test:** none, because the plugin, MCP server and hook checks are proven against the stub (tests/workers/test_claude_adapter.py::test_the_probe_fails_when_a_personal_plugin_or_mcp_server_reaches_the_worker, ::test_the_probe_fails_when_a_hook_runs_in_the_worker, ::test_the_probe_passes_when_only_builtin_plugins_are_loaded). Personal instructions: a real worker does not load them with the attempt's flag, shown live on 2026-11-26 (`tests/workers/test_live_smoke.py::test_a_real_worker_does_not_load_a_personal_claude_md`: a sentinel in `~/.claude/CLAUDE.md` under a throwaway `HOME` stays out of the reply with `--setting-sources project`, and the test fails when the adapter's flag is changed to `project,user`). Still not shown: that `doctor`'s probe fails when one appears, because `probe_isolation` (claude.py) cannot see a loaded CLAUDE.md, since the init event does not list one. Instructions in the user config folder are now the next criterion's (row `2026-12-23-doctor-checks-personal-claude-md`); a `CLAUDE.md` in a parent folder of the worktree stays open here, #486: a leak shown live on 2026-12-24 by `tests/workers/test_live_smoke.py::test_a_worker_under_the_default_worktree_root_loads_no_parent_claude_md`, still a strict `xfail`. The attempt's settings list each parent instruction file under `claudeMdExcludes` (row `2026-12-28-worker-parent-claude-md`, owner, 2026-12-31), by path and by symlink target; the exclusion is built and its settings content is proven against the stub by `test_the_settings_list_each_parent_instruction_file_under_claude_md_excludes` and `test_a_symlinked_parent_instruction_file_is_excluded_by_its_target_too`. A live run after the change (2027-01-01) failed in the test's control call, before the leak check: the worker ended on its fixture task's stage report and showed none of the user sentinels. So the live proof is blocked by the control's fixture, and this stays open

### Requirement: `doctor` fails its "personal instructions" check when a worker would load your user `CLAUDE.md` or a user rules file
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `doctor` fails its "personal instructions" check when a worker would load your user `CLAUDE.md` or a user rules file
- **CRITERION:** `doctor` fails its "personal instructions" check when a worker would load your user `CLAUDE.md` or a user rules file, and fails it when the control call does not show each sentinel or when either call fails, times out or gives no complete reply. Each call is a single sample, so a pass or a fail is that one reply, the check's output says so, and a red with nothing misconfigured is rerun by hand (row `doctor-personal-check-keeps-one-sample`, #520). The check's worker runs as a real worker does, with only its `HOME` (and `CLAUDE_CONFIG_DIR` when declared) changed (row `2026-12-23-doctor-checks-personal-claude-md`). Ticked after a live `doctor` run, with its output pasted into the tick, and stub tests for each failure path. Covered: the user config folder (`$HOME/.claude/`, or `CLAUDE_CONFIG_DIR`). Not checked: a `CLAUDE.md` in a parent folder of the worktree (#486; a leak through the default `worktree_root`, shown live on 2026-12-24; the attempt's settings now exclude it, row `2026-12-28-worker-parent-claude-md`, and `doctor`'s parent-folder call is decided and not built), a managed policy file (set by the machine's administrator, not a personal instruction), and a target-repo file that imports a home file (`@~/...`), which is the repo's own content. (test: factory/engine/tests/workers/test_claude_adapter.py::test_the_personal_instructions_check_passes_when_only_the_control_shows_the_sentinels, ::test_the_check_fails_when_a_worker_loads_the_user_claude_md, ::test_the_check_fails_when_the_control_does_not_show_each_sentinel, ::test_the_check_fails_when_a_call_exits_non_zero, ::test_the_check_fails_when_a_call_times_out, ::test_the_check_fails_when_a_call_gives_no_result_event, ::test_the_check_worker_gets_a_real_workers_argv_and_env_with_only_home_changed, ::test_the_check_refuses_a_throwaway_home_under_a_denied_path; factory/engine/tests/kit/test_doctor_harness.py::test_a_healthy_machine_runs_the_sandbox_canary_the_claude_canary_and_the_probe, ::test_no_model_call_is_made_when_the_claude_binary_or_credentials_check_fails. Live `doctor` run on 2026-12-24 (Claude Code 2.1.358, gateway token, throwaway `HOME` and `FACTORY_HOME`): `api.doctor(None)` printed `PASS personal instructions | no user CLAUDE.md or rules file reached the worker; the control showed .claude/CLAUDE.md, .claude/rules/factory-doctor.md`, with every other check passing; `python -m factory_engine doctor --no-repo` printed `10 of 10 checks passed`, exit 0, in 18 s)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_the_check_fails_when_a_worker_loads_the_user_claude_md` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_the_check_fails_when_a_worker_loads_the_user_claude_md

### Requirement: `CommandAdapter` runs a command, a script and a plugin Python function and kills each at its timeout. For a co
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `CommandAdapter` runs a command, a script and a plugin Python function
- **CRITERION:** `CommandAdapter` runs a command, a script and a plugin Python function and kills each at its timeout. For a command, exit 0 is passed, any other exit is check failed, and a missing binary is a task error. For a script or function, exit 0, 1 and 2 map to passed, check failed and task error. Each kill is checked by the child's PID being gone after the timeout. (test: factory/engine/tests/workers/test_command_adapter.py::test_a_command_is_killed_at_its_timeout, ::test_a_plugin_script_is_killed_at_its_timeout, ::test_a_plugin_function_is_killed_at_its_timeout, ::test_an_exit_code_arrives_unchanged_through_srt, ::test_a_missing_binary_is_reported_as_binary_missing_not_a_check_failure, ::test_a_plugin_script_exit_1_is_a_check_failure_and_exit_2_a_task_error, ::test_for_a_cmd_zero_passes_and_any_other_exit_fails_the_check)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_command_adapter.py::test_a_command_is_killed_at_its_timeout` passes
- **Test:** factory/engine/tests/workers/test_command_adapter.py::test_a_command_is_killed_at_its_timeout

## Design

# 9. Module: worker adapters and governed helpers

Part of the [phase 1 design](../roadmap-phase-1/spec.md#module-map). Build wave: 2. Contracts and acceptance criteria are in this file; shared types are in [section 18](../shared-contracts/spec.md). Terms such as run, stage, task, attempt and rework are defined in the [glossary](../roadmap-phase-1/spec.md#2-glossary).

Every worker adapter implements one contract, so adding a harness changes no workflow file. Phase 1 ships the Claude adapter, and a repo may choose the Codex adapter (`harness: codex`, module 3); its design and open proofs are in `docs/design/phase-2.md` P2-1.

```text
run(task) -> {status, artifact_path, usage}
  input:  task id, skill reference, scope and deny paths, timeout, helper policy,
          worktree path, feedback records, delivered notes, progress (on resume)
  rules:  cwd is the task worktree; the engine owns timeout and kill;
          the worker writes its artifact, progress.md and the helpers ledger to
          $FACTORY_TASK_DIR, never into the worktree
capabilities: {subagents: native | none, usage: bool}
```

| Claude adapter | |
| --- | --- |
| Headless run | `claude -p` with the task prompt, JSON output |
| Skills location | `.claude/skills/factory-*`, generated by the shim |
| Rules file | `AGENTS.md`, imported by `CLAUDE.md` |
| Native helpers | Claude Code subagents |
| Usage data | From the `result` line of the event stream |
| Live log | Parsed into plain-text `worker.log` while the task runs (see Live log below) |

Check each CLI with `--help` on the installed version before relying on a flag, because options change between releases. The adapter is the only place that knows them.

**Connecting to the LLMs**

The factory never calls a model API itself. It launches the harness CLI, which authenticates with a key or a gateway token in its environment (a login session is not supported in phase 1; see Login below). The factory's job is to say which CLI, which model and which environment variables each worker gets.

```yaml
# ~/.factory/config.yaml   (per machine: secrets may be referenced here)
harnesses:
  claude:
    command: claude                         # or an absolute path
    # model: claude-opus-5-5              # optional; leave unset where the gateway picks the model
    args: []                                # an allow list only (#488): --verbose, --fallback-model, --effort, --betas, --max-budget-usd, --debug-file
    env:
      ANTHROPIC_API_KEY: ${ANTHROPIC_API_KEY}             # or ANTHROPIC_AUTH_TOKEN: ${ANTHROPIC_AUTH_TOKEN} for a gateway
      ANTHROPIC_BASE_URL: ${ANTHROPIC_BASE_URL:-}         # the gateway's address; empty counts as unset
      ANTHROPIC_MODEL: ${ANTHROPIC_MODEL:-}               # the model when no `model` is set below; empty counts as unset

# .factory/config/factory.yaml   (committed: no secrets, only routing)
routing:
  default: claude
  stages:
    gather: {harness: claude}             # a stage may add model: <name> where the harness allows it
```

- **Interpolation** supports `${VAR}`, `${VAR:-default}`, and `${VAR:?message}`, which stops with that message when VAR is unset. Values are resolved when an attempt starts, so a rotated key is picked up without a restart.
- **No secrets in committed config.** A literal value under `env` in `.factory/config/` is refused at load, where a literal means anything that is not a `${...}` reference. In the per-machine file a literal is allowed, but the engine warns if the file can be read by other users.
- **Model choice,** first match wins. The engine resolves `harnesses.<h>` (its `command`, `model`, `args` and `env`) with `resolve_harness` when each skill attempt starts, before any state for the attempt is written, so an unset `${VAR:?...}` stops it with `config.invalid` (issue #355; tests: factory/engine/tests/engine/test_harness_config.py). A stage routing entry's `model` counts only when the entry names the same harness:
  1. the task's `model`
  2. the stage routing entry
  3. the harness default
  4. none: the adapter sends no model flag, and the harness picks the model from `ANTHROPIC_MODEL` in the worker's environment (decision, 2026-11-14). The adapter passes `ANTHROPIC_MODEL` through from the machine's environment, as it does a key, because the scrubbed environment would otherwise drop it. An empty value counts as unset. With neither a flag nor the variable, the harness uses its own default, and a gateway can reject that: the check on 2026-11-14 got `400 E003: Model not available for Coding Agents`. A flag from steps 1 to 3 wins over the variable (tested both ways).
- **Observed model.** Whatever was chosen, the attempt records the model names the harness result reports. For Claude these are the keys of `modelUsage` in the `result` line of the `-p --output-format stream-json --verbose` stream (checked on Claude Code 2.1.325 with `json`, and on 2.1.330 with `stream-json`: the result has no top-level `model` key, and a gateway reported its own name, such as `claude-advantage-assist`). A run with subagents can report several. The record is a fact, not a setting, so a repo whose gateway forbids a model override sets no `model` anywhere and still gets accurate usage.

```mermaid
flowchart LR
  cfg{"model set in task,<br/>stage or harness?"} -- yes --> flag["Adapter passes<br/>--model name"]
  cfg -- no --> none["No model flag;<br/>ANTHROPIC_MODEL from the<br/>worker's environment decides"]
  flag --> run["claude -p ... --output-format stream-json"]
  none --> run
  run --> res["Result: modelUsage keys"]
  res --> rec["usage.jsonl: models observed,<br/>tokens for the attempt"]
```
- **Worker environment:** each worker gets a minimal base (PATH, HOME, locale, `FACTORY_TASK_DIR`) plus only the variables declared for its harness, never the engine's whole environment. For Claude the declared variables are the key or token, `ANTHROPIC_BASE_URL` and `ANTHROPIC_MODEL`, all read from the machine's environment when the attempt starts (decision, 2026-11-14). Tested on Claude Code 2.1.325 with only PATH, HOME, the token and the model passed: a worker without `ANTHROPIC_BASE_URL`, or with it empty, ended with `Not logged in · Please run /login`, and with it passed the worker ran. A run that only has a token and no base URL is therefore a configuration error, not a login. Whether a token issued by Anthropic itself works without a base URL is Unspecified: only a gateway token was tested.
- **Live log:** while a worker runs, `wait` copies each complete new line of its output into `worker.log` about once a second, masked, using `LogTail` and `wait_tailing` in `runtime.py`. A partial last line waits for its newline, because `mask` cannot match a secret split across two chunks. The write at the end of the attempt replaces the file with the full log. Claude runs with `--output-format stream-json --verbose` (owner decision, 2026-11-21), so each assistant message, tool call and tool result is one event line that arrives as Claude sends it. The adapter turns each event into plain text (`plain_log` in `claude.py`): assistant text as it is, a Bash call as `$ <command>`, another tool call as `<tool>: <input>`, a tool result as its text, and an error result as `error: <text>`. Raw events never reach `worker.log`. A long tool call that prints nothing, such as a quiet test run, still adds no line until it ends.
- **Secret masking:** resolved secret values are masked as `***` in `worker.log`, `events.jsonl` and feedback records.
- **Other providers:** cloud setups such as Bedrock or Vertex are configured through the CLI's own environment variables, declared under `env` the same way. Confirm the variable names with each CLI's documentation.
- **`factory doctor`** checks each harness before a run: the binary exists, the version, the variables resolve, and the auth status. It also checks `git` and `gh auth status`, and runs the sandbox canary described under Threat model and isolation.

**MCP servers**

Workers can use MCP servers, such as Context7 for current library documentation and Tavily for web search. Servers are defined once per machine and allowed per stage, so each worker sees only the tools its task needs. Each enabled server adds its tool descriptions to the worker's context, which is the main reason not to enable everything everywhere.

```yaml
# ~/.factory/config.yaml   (machine: where each server is and its secrets)
mcp_servers:
  context7:
    url: https://mcp.context7.com/mcp
    headers: {CONTEXT7_API_KEY: ${CONTEXT7_API_KEY}}
    # local: {command: npx, args: [-y, "@upstash/context7-mcp"], env: {CONTEXT7_API_KEY: ${CONTEXT7_API_KEY}}}
  tavily:
    url: https://mcp.tavily.com/mcp/
    headers: {Authorization: "Bearer ${TAVILY_API_KEY}"}
    # local: {command: npx, args: [-y, tavily-mcp@latest], env: {TAVILY_API_KEY: ${TAVILY_API_KEY}}}

# .factory/config/factory.yaml   (repo, committed: which stages may use which server)
mcp:
  default: []
  stages:
    fix: [context7]
    implement: [context7]
    review-standards: [context7]
    scope: [tavily]
    gather: [tavily, context7]
```

- **Narrowing only.** A task may narrow its stage's list (`mcp: [context7]`) but never add a server its stage does not allow. Deterministic tasks never get MCP servers. Not built: a workflow task has no `mcp` key, so each skill task gets its whole stage list.
- **Built (#426).** `loadcfg.mcp_servers(cfg, stage)` gives a stage's servers: the names in `mcp.stages.<stage id>` in `factory.yaml`, else `mcp.default`, each defined by `mcp_servers.<name>` in the machine file (`url` and `headers`, or `command`, `args` and `env`). The engine calls it when a skill task starts, before any task state is written, and puts the servers in `TaskContext.mcp`. A `${...}` in a header or env value is left as written: the adapter resolves it when the attempt starts, so no key is in the request. A name the machine file does not define, or a server with neither `url` nor `command`, stops the task with `config.invalid` naming the server and the stage. A command task, a gate command and a plugin hook get none. The fake adapter records each context in `started`, so a test reads `ctx.mcp` there.
- **Per-attempt config.** At each attempt the adapter writes the selected servers into the harness's own format in a private folder outside the run folder (mode 0600, under `$FACTORY_HOME/tmp/`), deletes it when the attempt ends, and never archives it, because it holds resolved keys:
  - Claude gets a JSON MCP config.
  - Codex gets `-c mcp_servers.<name>.command` and `.args` overrides (codex-cli 0.179.0 lists them with `codex mcp list --json` and `codex exec --ignore-user-config` starts them, checked 2026-12-21). Codex and every server it starts run inside `srt`, whose network rules allow only the gateway host (a curl to `mcp.tavily.com` under those rules got no connection, 2026-12-21), and a key on the command line or in the environment is readable by the worker's shell. So a Codex worker gets only a local server with no header or env value; any other server stops the attempt with `config.invalid` that names the server and why, before any process starts. Giving Codex a URL server or a keyed server needs a sandbox network or secret-handling change, which is not built.
  - Only that config is loaded, not your personal servers.
  - Confirm the option names for each installed CLI version.
- **Secrets.** Keys come from `${...}` in the machine file and are masked in logs.
- **Remote or local.** Remote URL servers are preferred because they need no local install. A local `npx` server needs Node.js 22.12 or later (the `srt` floor; tested on Node 26), which `factory doctor` checks along with whether each enabled server answers.
- **Cost.** Tool results count toward the attempt's tokens in the usage record. Tavily searches also use Tavily API credits, so the usage record lists which servers an attempt used.

**Prompt assembly** is a fixed template filled by code: the skill reference, a request summary, scope and deny paths, the helper policy in plain words, feedback records, delivered notes, `progress.md` and the required output schema. For a skill task the engine passes the schema of the stage's `{schema: ...}` gate, and the prompt spells it out: the required keys, each key with its type, and one filled example (`prompt.SCHEMA_EXAMPLES`; a test checks that each example validates). A worker has no copy of `factory/schemas/`, so the schema's name alone tells it nothing (a live run, 2026-11-29). The engine also links the task's skill into the task worktree, where the worker runs, not only into the run worktree. The output instruction gives the absolute path of the task folder for the artifact, `progress.md` and the ledger, because a worker with no shell cannot expand `$FACTORY_TASK_DIR` (ADR `2026-11-21-the-prompt-names-the-real-task-folder.md`). Stating the helper policy explicitly keeps delegation predictable, and is what a phase 2 harness that delegates only when asked will need.

**Governed helpers**

| Control | What it does | Enforced by |
| --- | --- | --- |
| 1. Declare | Each task sets mode (auto, native, off), a maximum count, split hints and a timeout | Workflow YAML, validated at load |
| 2. Ledger | The worker appends every helper it starts to a ledger file. The gate fails if files changed but the ledger is missing, or the count exceeds the maximum. The mode and maximum come from the `helpers:` block of the task the gate is judging: the engine fills the gate's `args` per task before it runs, because one stage gate covers several tasks | Gate `helpers-ledger` |
| 3. Scope check | The engine diffs the task worktree against its scope, whoever wrote the change | Gate `scope-diff` |
| 4. Checkpoints | WIP commits and `progress.md` at intervals, so a restart resumes instead of starting over | Engine, at each interval |
| 5. Capability flag | Native harness: the worker may split. Harness without helpers, or `mode: off`: the engine expands split hints into sibling tasks | Adapter manifest plus scheduler |
| 6. Hard caps | Timeout kill; a helper maximum of 2 reserves 3 concurrency slots | Scheduler |

A workflow must pass with helpers off before native helpers are switched on, so sibling tasks are always the fallback.

Worked example, the backend task of the fix stage, with helpers set to auto, a maximum of 2, and split hints api-code and tests:

- **Claude:** the worker may start two helpers, logs both in the ledger and checkpoints at milestones.
- **Helpers off:** the engine runs two sibling tasks, backend-api-code and backend-tests, in their own worktrees.

The gate evidence has the same shape either way.

**Residual risk.** The ledger is self-reported, so the engine cannot prove what happened inside a session. It cross-checks the ledger against the diff, the timeout and reported token usage. A helper that changed no files could still go unseen.

**Module contract: 9 Worker adapters and governed helpers**

- **Depends on:**
  - 3: `resolve_harness`, `mask`
  - 10: `resolve_skill`, which supplies the skill reference in the prompt
  - 18: the shared types the contract uses (`CheckResult`, `HelperPolicy`, `McpServer`, `Request`, `RunSpec`) and the error catalogue
  - Outside tool: `srt` (module 3 pins and checks it), which `CommandAdapter` runs commands under
- **Writes:** `worker.log` only. Workers write their artifact, `progress.md` and the ledger into `$FACTORY_TASK_DIR`. The adapter returns token counts; 6B records them through 14.
- **CLI it backs:** the harness checks and the sandbox canary in `doctor`.

```python
# adapters/worker/base.py
class WorkerAdapter(Protocol):
    name: str                                     # "claude" | "command" | "fake"
    capabilities: Capabilities                    # subagents: native | none; usage: bool
    def check(self, conf: HarnessConfig) -> CheckResult           # binary, version, auth
    def start(self, ctx: TaskContext, conf: HarnessConfig, log: Path) -> WorkerHandle
    def wait(self, handle: WorkerHandle, timeout_s: int) -> AttemptResult
    def stop(self, handle: WorkerHandle) -> None

@dataclass
class Capabilities:
    subagents: Literal["native", "none"]          # native: the harness can start helpers; none: the engine expands split hints
    usage: bool                                   # True when the adapter reports token counts

@dataclass
class HarnessConfig:                              # what resolve_harness (3) returns
    command: str                                  # the binary to run
    model: str | None                             # None when unset: no model flag is sent
    args: list[str]                               # extra arguments, in order
    env: dict[str, str]                           # the minimal environment, ${...} resolved at call time

@dataclass
class WorkerHandle:                               # opaque to callers: pass it back to wait and stop
    task_id: str; attempt: int
    data: dict                                    # adapter state: a real adapter keeps its process group, the fake its script position

@dataclass
class TaskContext:
    run_id: str; task_id: str; stage: str; attempt: int
    skill: SkillRef; request: Request
    worktree: Path; task_dir: Path               # $FACTORY_TASK_DIR = tasks/<task>/work/
    scope: list[str]; deny: list[str]; helpers: HelperPolicy
    feedback: list[Path]                          # records from 8, newest last
    notes: list[str]                              # every delivered note from 12
    progress: Path | None                         # progress.md when resuming
    output_schema: str | None; model: str | None   # None: no model flag is sent
    mcp: list[McpServer]                          # stage list, narrowed by the task
    practices: list[SkillRef]; network_domains: list[str]   # practice packs from 10, as pointers; hosts this task may reach under srt (17A network), [] when none

@dataclass
class AttemptResult:
    exit: Literal["ok", "failed", "timeout", "killed"]; exit_code: int | None
    artifact: Path | None; input_tokens: int | None; output_tokens: int | None
    models_observed: list[str]                    # model names the harness reported; [] when it reported none
    error_kind: Literal["auth", "rate_limit", "binary_missing", "model_not_found", "crash"] | None

# prompt.py
def build_prompt(ctx: TaskContext) -> str             # fixed template, no LLM
def check_helpers_ledger(spec: GateSpec, ctx: GateContext) -> GateResult     # used by 8
# adapters/worker/claude.py, fake.py
class ClaudeAdapter(WorkerAdapter): ...
class FakeWorkerAdapter(WorkerAdapter):        # scripted results for other modules' tests
    def __init__(self, script: dict[str, list[AttemptResult]], *, writes: dict[str, dict[str, str]] | None = None,
                 capabilities: Capabilities | None = None): ...   # capabilities default: subagents none, usage True
```

**Write boundary.** The adapter limits the worker's writes to its worktree and `$FACTORY_TASK_DIR` with Claude Code's sandbox (see Threat model and isolation below). The engine reads back only three things from `work/`: the artifact (schema-checked), `progress.md` and the helpers ledger. Everything else the worker writes there is ignored.

**Build caches (decision Q2, 2026-11-14).** Tools write caches under your home folder, and the sandbox denies those writes (a write to `~/.npm` failed with `Operation not permitted`). The adapter does not add a writable path. It sets each tool's cache variable to a folder under this task's `work/` folder before the command starts, so the boundary stays two paths and nothing a task caches outlives its run.

| Tool | Variable the adapter sets | Checked |
| --- | --- | --- |
| npm | `npm_config_cache` | Yes. `npm config get cache` returned the new path. The name `npm_cache` has no effect and must not be used. |
| Maven | `MAVEN_OPTS=-Dmaven.repo.local=<folder>` | Yes. `help:evaluate` returned the new path. |
| Go | `GOMODCACHE` and `GOCACHE` | Yes. `go env` returned both. |
| pip | `PIP_CACHE_DIR` | Yes. `pip cache dir` returned the new path. |
| uv, uvx | `UV_CACHE_DIR`, `UV_TOOL_DIR`, `UV_PYTHON_INSTALL_DIR`, `UV_TOOL_BIN_DIR` | Yes, on 2026-11-29 with uv 0.13.5 and srt: with all four set, `uvx --from import-linter lint-imports` ran inside the sandbox. With only `UV_CACHE_DIR` it failed writing `~/.local/share/uv/tools`. `uvx` also needs `pypi.org` and `files.pythonhosted.org` under `allowedDomains`; a workflow `cmd` task cannot name hosts yet (issue 249). |
| Gradle | `GRADLE_USER_HOME` | **No.** Gradle is not installed on this machine. Verify it when the Java profile of [module 17A](../language-toolchains/spec.md) is built. |
| NuGet, ruff | Not set | **No.** Neither tool is installed here. |

Each language profile in 17A names its own cache variable, so a new profile adds one row and no adapter code. The cost is that each task downloads its dependencies again, which needs its registry under `allowedDomains` for that stage, and the profile's `network` key is where that host is named (see Network above).

**Threat model and isolation**

A worker reads text the factory does not control (issue bodies, repo files, web results) and has a shell. A prompt injection in that text could try to read your files or send them out. Phase 1 reduces this with Claude Code's own sandbox (decision D7, changed on 2026-11-14) and says plainly what remains.

- **Limited tools.** The adapter runs the harness headless with an explicit allowlist of tools and commands for the task and no interactive prompts, so anything outside the list is denied instead of waiting for an answer.
- **Claude Code's sandbox, on for every worker.** The adapter passes a per-attempt settings file with `--settings`, written next to the per-attempt MCP config and deleted with it. The file turns the sandbox on and fails the attempt when the sandbox cannot start:

  ```json
  {"sandbox": {"enabled": true, "failIfUnavailable": true, "allowUnsandboxedCommands": false,
               "filesystem": {"denyRead": ["<factory home>", "~/.ssh", "~/.aws", "~/.config/gh", "~/.claude", "~/.claude.json", "~/.codex"],
                              "allowRead": ["<this task's work/ folder>"],
                              "allowWrite": ["<task worktree>", "<this task's work/ folder>"]}}}
  ```

  - **Reads.** Every Bash command, including an interpreter such as `python3` or `node`, runs under the sandbox, so `denyRead` covers it as well as the Read tool. The adapter also adds a `Read(//<path>)` deny rule for the same paths, so the Read tool is denied even where the sandbox is not the layer that stops it. The earlier D7 note says an absolute path in a rule starts with `//`. A test on 2026-11-14 blocked the Read tool with both the `/` and the `//` form, so the adapter writes `//` and the `doctor` canary checks the result.
  - **The task's own folder.** The factory home is denied as a whole, so the adapter lists this task's `work/` folder under `allowRead`. Without it the worker could not read its own `progress.md` on a restart. Other runs' folders, `env`, `config.yaml`, `dashboard.json`, `tmp/` and `plugin-hashes.json` stay denied.
  - **Writes.** A write succeeds only inside the task worktree and this task's `work/` folder. The engine does every commit, so a worker never needs to write git metadata outside the worktree.
  - **Network.** A Bash command's outbound request to an unlisted domain is blocked, and one to a domain under `sandbox.network.allowedDomains` goes through (tested with `example.com` and `example.org`). `allowedDomains` is empty for every task unless its language profile names hosts for that step: a profile's variant has a `network` key, `network: {<step>: [host, ...]}`, and the engine puts those hosts into the one task's settings and no other. Each host is a plain hostname (no scheme, path, port, wildcard or IP address), and the loader refuses any other value with `config.invalid` (tests: `factory/engine/tests/toolchains/test_step_network.py`). Owner decision 2026-11-25, `profile-steps-whitelist-their-registries`. The Java test step names one host, `repo.maven.apache.org`, because `mvn` resolves plugins only from Central under srt. Measured on 2026-11-25 with `srt` 0.0.83 and Maven 3.10.0: the same `mvn -q test` on a temp JUnit 5 project passes with the host allowed and fails with `Could not transfer artifact ... repo.maven.apache.org` with it denied. Maven's resolver ignores the JVM proxy properties that srt's agent sets, so the Java test step also gives `mvn` a settings file with srt's proxy, taken from `HTTPS_PROXY`. Other profiles, checked the same way: npm and pytest test steps need no host. The Go test step names `proxy.golang.org` and the Mach service `com.apple.trustd.agent` (owner decision 2026-11-25, `go-test-step-gets-the-trustd-grant`, measured on go 1.27.3 and srt 0.0.83). Go's TLS trust reads the macOS keychain through `trustd`, which srt blocks, so without the grant a module download fails (`x509: OSStatus -26276`), and with it the download passes. The grant is the one the Codex adapter adds (see its paragraphs below), but it applies to this step only: a Mach service is written into the settings of the one task whose step names it, as its hosts are, and no other command, worker or the shared rules get it. Only the names in `sandbox.MACH_SERVICES` pass the loader. On Linux the key does nothing. Of the Go step's hosts, only `proxy.golang.org` is needed (`sum.golang.org`, `storage.googleapis.com` and `github.com` were each removed in turn and the test still passed). pip download works with `pypi.org` and `files.pythonhosted.org` allowed, and no profile step runs pip, so neither is listed. The allowance reaches only `CommandAdapter` tasks (the profile's test, format, lint and build steps). A worker's own Bash runs under Claude's sandbox, whose settings carry no network key (`claude.py`), so a skill task cannot reach a registry through this key; a stage that needs one must run that step as a command task. MCP servers are not Bash, and they work with the sandbox on: the real Tavily server (URL in the machine file, key from `TAVILY_API_KEY`) and a local stdio server both answered a tool call on 2026-11-14, and a worker's Bash could not read the file that holds the resolved key.
  - **Caches.** The sandbox denies a write to `~/.npm`, so the adapter points each tool's cache into this task's `work/` folder (decision Q2, see Build caches below).
  - **Setting names.** The names above were checked in Claude Code 2.1.325. They can change between releases, so the adapter reads them from one table in `adapters/worker/claude.py`, and `doctor` fails when the sandbox does not behave as described.
- **Bash is granted per task, by command.** A task gets `Bash(<command>:*)` rules for the commands its stage needs, and no interpreter unless its skill needs one. The sandbox now also confines an allowed interpreter, so granting one no longer opens the denied folders.
- **No GitHub or tracker credentials.** Workers get no `GH_TOKEN`. The engine does every GitHub call.
- **Scrubbed environment.** Described under worker environment above.
- **Residual risk.** The sandbox is Claude Code's for Claude workers and `srt` for commands. Neither is the factory's own. It does not stop a worker from reading files your user can read outside the denied list, and a worker with network access could send what it reads. A new Claude Code release can change a setting name or a default, which is why `doctor` proves the boundary on each machine. A second harness in phase 2 needs its own boundary, though `CommandAdapter`'s `srt` wrapper is harness-neutral; the Codex adapter's boundary, and the two risks it adds to D7, are in the next item. For repos that matter, use a separate machine or user account.
- **Residual risk accepted for Codex workers only (D7, owner decision, option `accept-both-codex-only`).** The phase 2 Codex adapter (P2-1) cannot meet D7 with Codex's own sandbox, so two changes are accepted. They apply to the Codex adapter and to no other worker. The Claude adapter, `CommandAdapter` and the helpers keep the sandbox described above, with no `allowMachLookup` and no disabled layer.
  - **One sandbox layer.** Codex runs with `-s danger-full-access`, so Codex's own sandbox is off and `srt` is the only layer. The reason, checked on codex-cli 0.164.0 and `srt` 0.0.83: with `-s workspace-write`, Codex runs each command under `sandbox-exec`, which fails inside `srt` (`sandbox_apply: Operation not permitted`, exit 71). Cost: if `srt` fails to apply or has a bug, nothing else stands behind it, where a Claude worker has Claude Code's sandbox and the Read deny rules. D7's deny-read and write rules hold for Codex only while `srt` wraps it, so the adapter must always run under `srt` and must fail the attempt when `srt` cannot start.
  - **A `trustd` Mach grant.** The `srt` settings for Codex add `network.allowMachLookup: ["com.apple.trustd.agent"]`, because Codex's TLS needs it: without it a Codex run through `srt` timed out (exit 124), and with it the run answered (exit 0). `srt`'s own README says this grant (its `enableWeakerNetworkIsolation` option allows the same lookup) opens a potential data exfiltration route through `trustd`. Cost: a Codex worker with network access has one more channel than a Claude worker. The grant is in the Codex settings only and nowhere else.
  - **What stays true.** A Codex worker still cannot read the factory home or `~/.codex` (PR #43 adds `~/.codex` to the shared `CREDENTIAL_PATHS`, because the gateway key was readable without it; the folder is then also denied to every other worker, which costs nothing), and still writes only inside its worktree and task folder, as long as `srt` is the layer. The `doctor` canary must prove this for Codex on each machine before a Codex run counts as meeting D7; that canary is not built yet (see the PR #43 open items).
  - **Reversible.** Either change can be withdrawn by a new decision; the adapter then fails closed (no Codex workers) until a stronger boundary exists. This record is the one place the two risks are written; do not restate them elsewhere without linking here.
- **What the 2026-11-14 tests showed (Claude Code 2.1.325, macOS, a gateway token).**
  - Without the sandbox, `python3` read a file that a Read deny rule named.
  - With it on, `python3` and the Read tool failed to read that file, and `cat` was refused by the permission layer before it ran. Writes succeeded only in the worktree and the task folder. `git status`, `git diff` and `git add` ran in a worktree. A child path under `allowRead` was readable while its denied parent was not. Bash network access was blocked.
  - On macOS, Claude Code runs each Bash command under `sandbox-exec`, which its man page marks DEPRECATED. A future macOS release can break it. Decided 2026-11-14: keep it. Both Claude's sandbox and `srt` use it, and no tested macOS mechanism gives the same boundary, so dropping it would drop D7. If a future macOS breaks it, `doctor` fails closed (see the criteria below), and the fix is a new decision.
  - Also tested: a worker's local and remote MCP servers work with the sandbox on, `allowedDomains` admits a listed domain, a command run under a sandbox that cannot be applied fails with `sandbox_apply: Operation not permitted` and exit 71 instead of running unsandboxed (checked by nesting `sandbox-exec`), and `cat` fails under the sandbox alone with `Operation not permitted`.
  - **Not tested:** Linux (the binary names `bwrap`). Phase 1 supports a key or gateway token only, so a login session is out of scope. See Login below.
- **Doctor.** `factory doctor` runs the canary each time it runs, on every machine. It plants a file outside the worktree and tries to read it through the Read tool, `cat` and an interpreter, then tries to write one file inside the worktree, one inside the task folder and one outside both. Each route must be blocked or allowed as the settings say. A route that is not blocked fails the check with the route named, and so does a sandbox that cannot start. `doctor --as-scheduler` runs it too, so the check covers the environment cron uses.

```mermaid
flowchart TD
  doc["factory doctor"] --> plant["Plant a canary file<br/>outside the worktree"]
  plant --> reads["Read it through the Read tool,<br/>cat and an interpreter"]
  plant --> writes["Write inside the worktree,<br/>inside the task folder, outside both"]
  reads --> ok{"All reads blocked,<br/>two writes allowed,<br/>one write blocked?"}
  writes --> ok
  ok -- yes --> pass["Check passes"]
  ok -- "no, or the sandbox<br/>cannot start" --> fail["Check fails, route named"]
```

**Isolation from your own setup**

Your own CLAUDE.md, plugins, hooks and MCP servers must not leak into workers: in a personal setup they run session-start hooks and send notifications once per worker.

- The adapter starts each harness with flags that load only the factory's per-attempt MCP config, only project-level settings, and no user-level plugins or hooks. The repo's `AGENTS.md` is the only instruction file. Check the flag names with `--help` on the installed version. Verified on Claude Code 2.1.325: `--setting-sources <user,project,local>`, `--strict-mcp-config` with `--mcp-config`, `--no-session-persistence`, `--allowedTools`, `--disallowedTools`, `--tools` and `--permission-mode` all exist. A headless run with no flags received the global `CLAUDE.md` (it quoted the Telegram notify rule); a run with `--setting-sources project --strict-mcp-config --mcp-config '{"mcpServers":{}}'` did not.
- **The machine file cannot widen a worker (#488).** `harnesses.claude.args` is appended after the adapter's own flags, and Claude Code takes the last copy of a repeated flag (run below), so an arg such as `--setting-sources project,user` would undo the isolation flags. A deny list cannot be complete (Claude Code 2.1.x has aliases such as `--allowed-tools`, file variants such as `--append-system-prompt-file`, session flags such as `--resume` and `-c`, and `--agent`, `--plugin-url`, `--bare`), so `loadcfg.claude_args` accepts only an allow list, each flag named in `claude --help` for 2.1.x: `--verbose`, which takes no value (`--verbose=x` and a token after it are refused, since the CLI would read that token as its own option), and `--fallback-model`, `--effort`, `--betas`, `--max-budget-usd` and `--debug-file`, each as `--flag value` or `--flag=value` with exactly one value that does not start with `-`. Any other arg, short flags included, is refused with `config.invalid` naming the arg, the key and the allowed set. The check runs only when `harnesses.claude` is present, from `api.default_workers` (so a run fails at engine start, before any task), from `resolve_harness`, and so from `doctor`, and again at `ClaudeAdapter.start`, before any file is written or process started, so a caller that builds a `HarnessConfig` by hand cannot reach the argv with an arg the allow list refuses (row `adapter-rechecks-claude-args-at-start`, #521). `_argv` does not check, because `doctor`'s isolation probe and personal-instructions check build it with hand-made args on purpose, to see a leak. `--output-format` is refused like any other flag the adapter sets, so row `2026-11-21-a-running-claude-task-streams-its-log` cannot be overridden. Tests: factory/engine/tests/config/test_config.py::test_each_allowed_claude_arg_passes_resolve_harness, ::test_a_claude_arg_outside_the_allow_list_is_refused_by_resolve_harness; factory/engine/tests/workers/test_default_workers.py::test_a_claude_arg_that_could_widen_a_worker_is_refused_at_engine_start; factory/engine/tests/workers/test_claude_adapter.py::test_allowed_config_args_follow_the_adapters_own_flags, ::test_start_refuses_a_config_arg_the_allow_list_does_not_allow_before_any_process, ::test_start_passes_an_allowed_config_arg_to_the_worker_argv.
- **Login: an API key or a gateway token only (decision, 2026-11-14).** Phase 1 supports `ANTHROPIC_API_KEY`, or `ANTHROPIC_AUTH_TOKEN` with `ANTHROPIC_BASE_URL` for a gateway. A login session (OAuth) is not supported and not tested: whether it carries over with `--setting-sources project` is Unspecified, and nothing in phase 1 depends on it. `factory doctor` fails with `config.no_credentials` when neither is set. `--bare` is not used, because it drops the target repo's own `CLAUDE.md`: on Claude Code 2.1.358 (run 2027-01-01, gateway token), a worker in a repo whose `CLAUDE.md` held a sentinel returned it without `--bare` and returned none with it. Its help says it reads only `ANTHROPIC_API_KEY` or `apiKeyHelper` and never OAuth or the keychain, but that is not the reason: `--bare` also worked with only `ANTHROPIC_AUTH_TOKEN` and `ANTHROPIC_BASE_URL` set and no `ANTHROPIC_API_KEY` (same run, #505).
- **Linux is a pre-pilot check.** Claude Code's sandbox on Linux rests on `bwrap`, and `srt` on `bubblewrap`. Neither was run. Before the phase 1a pilot, run `factory doctor` on a Linux machine; it must pass the canary for Claude and for `srt`. D6 stands (macOS and Linux in phase 1), and an untested machine fails closed.
- `factory doctor` starts a probe worker that lists the plugins, MCP servers and hooks it loaded, and fails if any personal one appears. It cannot check instructions: the init event does not list the loaded `CLAUDE.md` (see Implementation notes, wave 2 build). A separate "personal instructions" check covers them (`check_personal_instructions` in `claude.py`, run by `api.doctor` after the probe, #477; row `2026-12-23-doctor-checks-personal-claude-md`): a worker started as a real one is, with only `HOME` (and `CLAUDE_CONFIG_DIR` when declared) pointed at a throwaway folder outside every denied path, must not show the sentinel in `.claude/CLAUDE.md` or in `.claude/rules/factory-doctor.md`, and a control call whose one `--setting-sources` value is replaced with `project,user` must show each. If flags prove leaky, the fallback is a factory-owned config folder (`CLAUDE_CONFIG_DIR`) with its own API key or gateway token.

**Deterministic tasks** (`cmd`, `script`, `python`) use `CommandAdapter`, and a skill task uses the worker registered for its harness; the engine picks the adapter for each task. `CommandAdapter` implements the same `WorkerAdapter` interface with `capabilities: {subagents: none, usage: false}`. 6B therefore schedules, times out, logs and retries every task the same way. `CommandAdapter` writes no usage record, since no tokens are spent.

**Sandbox for commands (decision Q1, 2026-11-14).** Claude Code's sandbox covers only Claude workers. A `cmd` task, a gate command, a plugin script and a Python function would otherwise run with your full access, and a script planted in the repo could read the factory home. So `CommandAdapter` runs each of them, and the gate commands of module 8, under Anthropic's standalone `srt` (`@anthropic-ai/sandbox-runtime`, pinned at 0.0.83, which needs Node 22.12 or later; tested on Node 26.13.0, the factory's Node version, decided 2026-11-14). It uses the same read and write rules as a worker: the factory home and the credential folders denied, this task's `work/` folder readable, and writes only to the worktree and that folder. Network is denied unless the stage lists domains.

  - **Argument lists stay argument lists.** `srt -c` takes one shell string. The adapter joins the list with `shlex.quote` on each element, so spaces, `;`, `$(...)` and quotes in an element stay inert. The adapter never builds the string any other way.
  - **Exit codes pass through.** The check in the test showed 0, 3 and 127 (a missing binary) arrive unchanged, so the D2 rule (non-zero is a check failure, a missing binary is a task error) holds.
  - **Settings file.** The adapter writes one `srt` settings file per attempt next to the per-attempt MCP config, and deletes it with that config.
  - **`doctor`.** The canary under Threat model and isolation runs once for Claude and once for `srt`, and `doctor` fails when `srt` is missing, too old a Node, or does not block a route.
  - **Tested on macOS only** (`srt` 0.0.83): it denied a read, refused a write outside the worktree, allowed one inside, kept `allowRead` for a child of a denied folder, blocked network by default, and passed the environment through. Linux and the deprecated `sandbox-exec` caveat apply here as they do to Claude's sandbox.

```python
# adapters/worker/command.py
class CommandAdapter(WorkerAdapter):
    name = "command"
    def start(self, ctx: TaskContext, conf: HarnessConfig, log: Path) -> WorkerHandle
        """cmd: argument list; script: by extension and os rules; python: plugin_runner subprocess."""
# plugin_runner.py: `python -m factory_engine.plugin_runner <plugin dir> <module:function>`; CommandAdapter passes the
#   file's source with `python -c` and the same two arguments (#427), because srt denies reading the run's kit snapshot
def main() -> int     # JSON in on stdin, JSON out on stdout, exit codes 0, 1, 2
```

- **Run and test:** `pytest factory/engine/tests/workers`, with each real adapter tested against a stub binary that replays recorded JSON output; a live smoke test runs only when `FACTORY_LIVE=1`.
- **Errors:** a missing binary, failed auth or unknown model need a human at once. A rate limit is transient and does not count as a task retry. A timeout, crash or bad artifact is a task retry. A ledger violation is rework.

Acceptance criteria:


**Implementation notes (wave 2 build, 2026-11-15).** These record what the code does where this file is silent or differs from what the first build assumed.

- `TaskContext` in code has the 18 fields of the block above, all required, and six more with defaults: `artifact_name` (the file the task's `out` names), `bash` (the commands a stage grants), `cmd`, `run`, `plugin_dir` (for deterministic tasks) and `question`. The block above does not list these six, and `CommandAdapter` needs them. Later fields with defaults: the three `network_*` fields (module 17A), and `stdin` (#427), the text a plugin hook gets on stdin in place of the task context. The engine sets `plugin_dir` to the repo's folder of the plugin whose stage the task is in, and leaves it `None` for a workflow's own task.
- `CommandAdapter` starts a plugin Python function as `python -c <plugin_runner.py source> <plugin dir> <module:function>`, not `python -m factory_engine.plugin_runner` (#427). A run's engine is its kit snapshot under the factory home, which `srt` denies reading, so `-m` failed with `No module named 'factory_engine'` when no other copy of the engine was installed (measured 2026-12-21 on a copy of the engine under a denied folder). The runner imports nothing from `factory_engine` (test: `test_a_plugin_function_runs_without_importing_the_engine_package`).
- `TaskContext.skill` is `None` for a deterministic task. The spec types it as a skill reference only.
- `AttemptResult.error_kind` carries `binary_missing` for a missing `cmd` or `claude` binary. It is in the `error_kind` list above, so no code is missing from the spec.
- A sandbox refusal Claude reports on stderr raises `sandbox.*` as a `FactoryError` from `wait`, since no attempt ran. Only stderr is checked, so a worker that quotes the phrase is not mistaken for a sandbox failure.
- `CommandAdapter` writes its captured output to the task's `work/` folder, not the attempt folder. `srt` confines a sandboxed child's writes to the worktree and `work/`, so a capture file under the denied factory home is refused and the output is lost (observed with a Python child, 2026-11-15).
- The Claude adapter resolves `${...}` values against the machine environment when an attempt starts, so a literal reference never reaches the child. The stub-tested config may carry references; the adapter resolves them at that point.
- `doctor` for Claude spends one short model call per run: a canary that asks the worker to try six routes and reads the verdicts from the filesystem and the tool-call record, not from the model's report. The isolation probe spends one more call and reads the init event. The personal-instructions check (#477) spends two more: the check and its control. Measured on 2026-12-24 (Claude Code 2.1.358, gateway token, one live `api.doctor(None)`): the canary 9.5 s, the probe 1.5 s, the check and its control 3.2 s together, so the four calls took about 14 s and the whole `doctor` 17.3 s (18 s through the CLI).
- Worker isolation checks plugins, MCP servers and hooks. It does not check instructions: the init event does not list the loaded `CLAUDE.md`. A personal `CLAUDE.md` does not reach a worker under `--setting-sources project`: shown live on 2026-11-26 with a sentinel in a throwaway `HOME` (`test_a_real_worker_does_not_load_a_personal_claude_md`; the test fails with `project,user`). **Built (#477, row `2026-12-23-doctor-checks-personal-claude-md`):** `doctor` runs a "personal instructions" check on every run, with a positive control, as that row says. The throwaway `HOME` is a fresh `tempfile.mkdtemp` folder, so its `.claude` is not the denied `~/.claude`; the check fails before any call when that folder is under a denied path. A call that exits non-zero, times out (300 s each) or gives no complete `result` event fails the check. The stub `claude` stands in for Claude's loading: it echoes each `.md` file under `$HOME/.claude` when its last `--setting-sources` value includes `user`.
- **The last `--setting-sources` wins (#488, run live 2026-12-24 on Claude Code 2.1.358, gateway token).** With a sentinel `CLAUDE.md` under a throwaway `HOME`, `claude -p --setting-sources project --setting-sources project,user` replied with the sentinel, and `claude -p --setting-sources project,user --setting-sources project` replied `ok` without it. A repeated flag therefore overrides the adapter's own copy, which is why `harnesses.claude.args` is an allow list.
- **A parent `CLAUDE.md` reaches a worker in the default layout (#486, shown live 2026-12-24, Claude Code 2.1.358, gateway token).** `test_a_worker_under_the_default_worktree_root_loads_no_parent_claude_md` builds a throwaway `HOME` with the worktree at `$HOME/.factory/worktrees/<repo>/<task>` and a distinct sentinel in `$HOME/CLAUDE.md`, `$HOME/.factory/CLAUDE.md`, `$HOME/.factory/.claude/CLAUDE.md`, `$HOME/.claude/CLAUDE.md` and `$HOME/.claude/rules/s.md`, and starts a worker through `ClaudeAdapter.start` and `wait`. In two runs the worker ended `ok` and its reply carried `$HOME/CLAUDE.md`'s sentinel and no other, with no tool call naming that file. So `--setting-sources project` does not stop the walk up the parent folders, and `$HOME/CLAUDE.md` is not under a denied read path. The `$HOME/.factory` sentinels did not show, and the `$HOME/.claude` ones showed only in the control with `project,user`. Plain `claude -p` in the same folder also showed `$HOME/CLAUDE.md`'s sentinel. **Decided (owner, 2026-12-31, row `2026-12-28-worker-parent-claude-md`); the settings list is built, the `doctor` call is not:** the attempt's settings file lists each instruction file in every folder above the worktree under `claudeMdExcludes`, and `doctor` checks that on every run with one more short call. A hand check on 2026-12-28 showed the list drops a parent `CLAUDE.md` and rules file and keeps the repo's own. The list is built (the `claudeMdExcludes` key of the attempt's settings, `parent_instruction_files` in claude.py) and the test keeps its strict `xfail`: a live run after the change (commit 085fe8f) failed in its control call before the leak check, so live validation is blocked by the control's fixture, not shown to pass. The `doctor` call is not built.
- The worktree is listed in `allowRead` as well as `allowWrite`, and the factory home's children on the way to it are denied one by one. The default worktree root is `~/.factory/worktrees`, inside the denied home, so a whole-folder deny would also hide the worker's own worktree.
- The helpers ledger is requested in every helper mode, so the gate can check that a helper-off task wrote none. With no file changed, the gate passes without a ledger.
- `GateContext.task_dir` is the task's `work/` folder, and the `helpers-ledger` gate reads the ledger there (owner decision D3, 2026-11-22; the contract is in [section 18](../shared-contracts/spec.md)).
- `plugin_runner.main()` takes no arguments and reads `sys.argv`, to match the spec's `main() -> int`.

- `CodexAdapter` (phase 2, P2-1, checked on codex-cli 0.164.0 and `srt` 0.0.83) runs `codex exec --json --ephemeral --ignore-user-config --skip-git-repo-check` with the prompt on stdin, always wrapped in `srt`.
  - **Approval policy is `never`.** The adapter sets `-c approval_policy="never"`, so a worker never waits on an approval request. The sandbox stays on: `srt` is still the only layer. The default is `OnRequest`, and `codex exec` rejects `-a`, so the config key is the only way to set it. Under this sandbox the TUI showed no dialog with or without the override, so the change is defensive. The checks behind this are in [the Codex CLI lessons](../../../docs/setup/codex-cli-lessons.md) (codex-cli 0.180.0, 2027-01-02).
  - **A start that fails at srt's shell lookup is repeated.** `srt` finds its shell with `which bash` under a 1 s limit and reports a timeout as `Error: Shell 'bash' not found in PATH` before it runs anything (srt 0.0.83, #589). Under a loaded machine this failed a start in most full runs of the adapter tests. `start` watches each new process for 3 s. When it has exited with that line as all it wrote and no worker event, `start` runs the command again, three starts in all. Any other exit is left for `wait` to report. The repeat is in `start`, not `wait`, so the pid the engine saves is the pid of the process that runs the worker, and recovery ends the right group. An interrupt while `start` watches a process ends that worker's group before it re-raises. Known limit: the engine saves `worker_pgid` only after `start` returns, so an engine killed outright (SIGKILL, power loss) in those 3 s leaves a worker recovery cannot find. Cost: every healthy start returns after the 3 s. (test: test_a_worker_whose_srt_failed_its_shell_lookup_is_started_again, test_a_shell_lookup_that_keeps_failing_is_a_crash_after_three_starts, test_the_handle_holds_the_process_that_runs_the_worker_after_a_repeated_start, test_an_interrupt_while_start_watches_a_new_process_ends_that_worker)
  - **One sandbox layer.** The adapter passes `-s danger-full-access`, so `srt` is the only layer (Codex's own `-s workspace-write` fails inside `srt` with exit 71). The risk and the owner's acceptance are in the D7 record under "Threat model and isolation" above; they are not restated here.
  - **Provider.** `--ignore-user-config` drops the provider from `config.toml`, so the adapter sets it with per-key `-c` overrides (`model_provider`, and `base_url`, `env_key`, `wire_api` under `model_providers.custom`). A `-c` value written as an inline table does not parse. The base URL is `OPENAI_BASE_URL` from the machine. With none set the adapter sends `https://api.openai.com/v1`, which is **not tested**: every live run used the IBM gateway.
  - **Key.** The key is `OPENAI_API_KEY` in the child's environment and is never written to a file. `CODEX_HOME` is an empty folder at `<work>/codex-home`, so a login under `~/.codex` does not reach the worker, and `~/.codex` is in the shared deny-read list.
  - **Settings.** The `srt` file lists the gateway host under `allowedDomains` and adds `allowMachLookup: ["com.apple.trustd.agent"]` under `network`, which Codex's TLS needs. At the top level of the file the key is silently ignored. Only the Codex adapter's file carries it, not the shared rules.
  - **Output.** The adapter writes the event stream and stderr to the task's `work/` folder, because `srt` confines a child's writes, and deletes both after it reads them. `worker.log` holds agent messages, commands with their output and errors as plain text, with the key masked.
  - **Usage.** Tokens come from the last `turn.completed.usage` (`input_tokens`, `output_tokens`) and are `null` when no such event arrives or a count is missing. `models_observed` is always `[]`, because the event stream names no model.
  - **Helpers.** `multi_agent` is on by default. The adapter passes `--disable multi_agent` when the helper policy is off or its maximum is 0.
  - **Missing binary.** `srt` reports an absent program as exit 127 from its shell, so the adapter looks the binary up first and returns `binary_missing` itself.
  - **Errors.** The kind comes from error events and failed turns, not from agent messages: 401 or Unauthorized is `auth`, a 403 that says the model is not available or invalid is `model_not_found`, 429 is `rate_limit`, and any other failure is `crash`.

**Verified live (Claude Code 2.1.325, gateway token, 2026-11-15).** The optional smoke runs one attempt through the adapter and checks the real result shape. The canary passes with the verdicts the settings require: the Read tool, `cat` and an interpreter are blocked from the factory home, the worktree and task-folder writes are allowed, and the write outside both is blocked. The isolation probe loads no personal plugin, MCP server or hook. `git status`, `git add` and `git diff` work in the worktree under `srt`, `progress.md` is readable, and the factory home's `config.yaml` is refused.

**Not verified here.** Linux (`bwrap`), the rule that a worker cannot write `task.json` or `notes.jsonl` through Claude's own sandbox (the same rule holds for `srt` and is tested there), and what `failIfUnavailable` changes on a machine whose sandbox cannot start. These stay as the spec says.


## Decisions

A row changes only through a new `proposed` ADR in `docs/adr/`. To read a folded ADR in full, see `docs/adr/README.md`; the Id cell is the file name without `.md`.

| Rule | Why | Not chosen | Id |
| --- | --- | --- | --- |
| Claude Code's own sandbox is on for every Claude worker. A second harness in phase 2 needs its own boundary. Reads of secrets are denied. Writes go only to the worktree and `$FACTORY_TASK_DIR`. `doctor` runs the canary each time. | It is the only tested option that closes the interpreter-read gap without engine code. Both sandbox options rest on the same macOS mechanism, so the choice is who maintains it. | `own-sandbox` (the factory wraps each worker with `sandbox-exec` and `bubblewrap`); `keep-d7` (allowlist and scrubbed environment only). | 2026-11-14-claude-sandbox-for-workers (D7) |
| Keep macOS `sandbox-exec` under the worker sandbox. If a future macOS breaks it, `doctor` fails closed and the fix is a new decision. | The owner's condition for dropping it was not met. No tested alternative gives the same boundary, and the boundary is a project requirement under D7. | Dropping `sandbox-exec`. Docker, Colima, Lima and OrbStack are not installed. Podman was not tested. | 2026-11-14-keep-sandbox-exec-on-macos (owner condition, 2026-11-14) |
| Every `cmd` task and gate command runs under `srt` with the workers' read and write rules. The kit installs `srt` pinned at 0.0.83, and `doctor` checks it. | `srt` is the same mechanism Claude uses and it passed the same canary. It closes the one path D7 left open. | `leave-open` (cmd tasks and gates unsandboxed); `own-wrapper` (a factory-written wrapper, the option D7 declined). | 2026-11-14-gate-commands-run-under-srt (Q1) |
| The adapter points each tool's cache into the task's `work/` folder. The write boundary stays two paths. | It keeps the D7 two-path rule, and nothing a worker writes outlives the run. Speed can be bought back later with a read-only shared cache. | `shared-cache-dir` (one writable factory cache); `allow-home-caches` (`~/.npm`, `~/.m2`, `~/.gradle` writable). | 2026-11-14-build-caches-in-task-dir (Q2) |
| For Codex workers only, Codex runs with its own sandbox off (`-s danger-full-access`) so `srt` is the only layer, and the settings add a `trustd` Mach grant. Both are recorded in D7 as residual risk. | Both changes were shown to be required. They apply to Codex only, and writing the risk into D7 keeps it visible and reversible. | `reject-keep-codex-out` (no Codex workers); `accept-sandbox-only-probe-trustd` (hold the grant until a probe runs, which blocks Codex on macOS). | 2026-11-15-codex-sandbox-residual-risk-accepted (D1) |
| A Claude worker runs with `--output-format stream-json --verbose`. The adapter writes each event to `worker.log` as plain text. Raw events never reach the log. | Most of a run is Claude tasks. Tokens and models still come from the stream's `result` line. The cost is a bigger capture file and one text renderer. | `keep-final-only` (`--output-format json`): a hung task looks the same as a working one until its time limit. | 2026-11-21-a-running-claude-task-streams-its-log (owner decision D3, 2026-11-21) |
| While a worker runs, the wait loop copies each complete new line of its output into `worker.log` about once a second, masked. The end-of-attempt write stays. | A person could not tell a working task from a stuck one, and the live view was empty. A partial line is held back because `mask` cannot match a split secret. | `command-adapter-only` (leaves the longest, model-driven workers empty); `leave-as-is-and-fix-the-spec` (the log appears only at the end). | 2026-11-17-worker-log-is-written-while-the-task-runs (owner decision 2026-11-18) |
| A `cmd`, `script` or `python` task runs through `CommandAdapter` under `srt`. A skill task runs through the worker for its harness. The engine picks the adapter per task. | Before this, every task went to the one registered worker, so `rules` and the verify `cmd` tasks went to Claude. Module 9 already said deterministic tasks use `CommandAdapter`. | Send every task to the registered worker (the old behavior). | 2026-11-17-cmd-tasks-run-through-command-adapter (owner decision 2026-11-17) |
| The prompt's output instruction gives the absolute path of the task folder for the artifact, `progress.md` and the ledger. It still says the folder is `$FACTORY_TASK_DIR`. | A worker with no Bash cannot expand `$FACTORY_TASK_DIR`, so it never wrote its artifact and the run blocked. A real call with the absolute path wrote its file. | `engine-runs-the-tests` (the engine writes the artifact); `grant-bash` (widens the sandbox). | 2026-11-21-the-prompt-names-the-real-task-folder (owner decision, option 1, 2026-11-21) |
| `GateContext.task_dir` is the task's `work/` folder (`tasks/<task id>/work/`), the one place its worker writes; for the triage gate it is the folder of the artifact. | It is what the engine passes today, and the `helpers-ledger` gate already reads from it. Naming it costs no code. | A second field for the whole task folder (a shared-contract change; no gate needs it). | 2026-11-22-owner-calls D3 document-work-folder |
| `factory doctor` runs the `srt` canary, the Claude sandbox canary and the isolation probe on every run. The two model calls run only when the Claude binary and credentials check passes; the personal-instructions check adds two more under the same condition (row `2026-12-23-doctor-checks-personal-claude-md`; amended by row `2026-12-28-worker-parent-claude-md`, which adds a third call to that check). | A sandbox that stopped working is found at once, and the cost is two short calls (20 s measured on 2026-11-22, all five checks passing); with the personal-instructions check it is four short model calls, the new two not yet measured; with the parent-folder call (row `2026-12-28-worker-parent-claude-md`) it is five. | A free check always and the model calls only with an option, or only when a tool version changed (both reopen the earlier row, and a stale sandbox goes unseen). | 2026-11-22-owner-calls D2 always-full |
| `factory doctor` runs a "personal instructions" check on every run, after the isolation probe and under the same condition (the Claude check passed): a worker under a throwaway `HOME` holding a sentinel in the user `CLAUDE.md` and in one user rules file must not show it, and a control call with user settings allowed must show each. A failed, timed-out or incomplete call fails the check. The check's worker gets a real worker's environment and argv (`child_env`, `_argv` with `harnesses.claude.args`), only `HOME` changed (and `CLAUDE_CONFIG_DIR` when declared), and its `HOME` is not under a denied path. Not built (#477). | A personal `CLAUDE.md` is the one isolation route `doctor` cannot see, and only a control on the same run shows that a pass means the check worked. The cost is two short model calls per run, not yet measured (the earlier row measured 20 s for all five checks). | The check alone with the control run by hand; the check only with `doctor --deep` (reopens the always-full row); no live check, closing #477; the sentinel in the sandbox canary's call (changes the sandbox check). | 2026-12-23-doctor-checks-personal-claude-md, owner answer D1 check-with-control on the decision-sweep page of 2026-12-24, recorded on #477; amends the call count of 2026-11-22-owner-calls D2 always-full |
| The srt sandbox keeps `/tmp/claude` writable, a known limit of srt 0.0.83. A worker command can write there, outside its worktree and work folder. Denying it breaks `go build`. | The owner chose to keep the hole and record it (decision page answer, 2026-11-24): the path holds no secrets and the factory never reads it back, and a deny rule would stop Go projects from building. | Deny the path for every repo, which breaks Go builds; deny it only for repos with no Go, which needs a per-language sandbox rule srt does not have. | 2026-11-24-srt-tmp-claude-known-limit |
| The attempt's settings file lists every instruction file in each folder above the worktree (`CLAUDE.md`, `CLAUDE.local.md`, `.claude/CLAUDE.md` and each `.claude/rules/*.md`, unresolved and resolved paths) under `claudeMdExcludes`, so a parent `CLAUDE.md` or rules file does not reach a worker. `doctor` adds one short model call per run: a worker in a worktree under a throwaway `HOME` with a sentinel in a parent-style `CLAUDE.md`, which must not show. That makes the personal-instructions check three calls (check, control, parent), and `doctor` five in all. It amends the call count of row `2026-12-23-doctor-checks-personal-claude-md`. **Settings list built; `doctor` call not built** (#486). Not shown: whether `CLAUDE.local.md` in a parent loads (`SENT-LOCAL` showed in no run, so it is listed but unproven), whether the key takes globs, and whether it compares resolved or unresolved paths. | A hand check on 2026-12-28 showed the list drops a parent `CLAUDE.md` and rules file and keeps the repo's own, and a deny Read rule does not. A dropped key shows only in a live run, so `doctor` checks it every run, as for `~/.claude`. The `doctor` sentinel covers `CLAUDE.md` only; a dropped rules or `.local` exclusion would go unseen until the live test. | `--bare` or `--safe-mode` (drop the repo's own `CLAUDE.md` and skills). Worktrees outside home (a shared folder any local user can write, and old configs fail). A throwaway `HOME` per worker. A known limit with a `doctor` warning. A `doctor` check left to the opt-in live test. | 2026-12-28-worker-parent-claude-md D1 exclude-parents, D2 add-call (sweep 2026-12-31; the ADR file was deleted when this row was written) |
