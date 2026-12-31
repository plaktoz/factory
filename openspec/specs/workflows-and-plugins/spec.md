---
module: 5
build_wave: "2"
---
# workflows-and-plugins Specification

## Purpose
A workflow is a YAML list of stages; each stage holds parallel tasks, a join rule, gates and what happens on failure or rejection. Plugins insert stages, tasks or gates without editing workflow files.

## Requirements

### Requirement: The feature workflow loads with the seven stages in order (spec, plan, implement, verify, review, security, ar
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The feature workflow loads with the seven stages in order (spec, plan,
- **CRITERION:** The feature workflow loads with the seven stages in order (spec, plan, implement, verify, review, security, archive). `spec` and `archive` are command tasks, `plan` is a human approval with a gate, `security` has a gate that cannot be skipped, and `verify` is `tasks_from: languages` with a `test-report` gate. (test: factory/engine/tests/workflow/test_workflow.py::test_feature_runs_spec_plan_implement_verify_review_security_archive_in_order, ::test_spec_is_a_command_task_that_validates_the_change, ::test_plan_is_a_worker_task_with_one_approval_stop_that_gates_first, ::test_security_is_required_and_its_gate_cannot_be_skipped, ::test_archive_runs_last_in_the_branch_as_a_command_task)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_workflow.py::test_feature_runs_spec_plan_implement_verify_review_security_archive_in_order` passes
- **Test:** factory/engine/tests/workflow/test_workflow.py::test_feature_runs_spec_plan_implement_verify_review_security_archive_in_order

### Requirement: A request whose keyword triage picks `feature` resolves to a workflow that loads, and `feature` is offered at
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A request whose keyword triage picks `feature` resolves to a workflow 
- **CRITERION:** A request whose keyword triage picks `feature` resolves to a workflow that loads, and `feature` is offered at a triage stop. (test: factory/engine/tests/intake/test_intake.py::test_a_request_with_the_word_add_routes_to_the_shipped_feature_workflow, ::test_triage_candidates_offer_only_workflows_that_load; factory/engine/tests/engine/test_engine.py::test_a_triage_stop_offers_only_workflows_that_load)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/intake/test_intake.py::test_a_request_with_the_word_add_routes_to_the_shipped_feature_workflow` passes
- **Test:** factory/engine/tests/intake/test_intake.py::test_a_request_with_the_word_add_routes_to_the_shipped_feature_workflow

### Requirement: The one-shot feature workflow loads with the six stages in order (spec, implement, verify, review, security, a
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The one-shot feature workflow loads with the six stages in order (spec
- **CRITERION:** The one-shot feature workflow loads with the six stages in order (spec, implement, verify, review, security, archive), has no `plan` stage and no approval stop, and `implement` needs `spec`. Triage chooses it for a `feature` request that names no runbook, and `feature` for one that names runbooks. (test: factory/engine/tests/workflow/test_workflow.py::test_feature_oneshot_runs_spec_implement_verify_review_security_archive_in_order, ::test_feature_oneshot_has_no_plan_stage_and_no_approval_stop, ::test_feature_oneshot_implement_is_one_task_that_needs_spec, ::test_feature_oneshot_keeps_security_required_and_archive_last, ::test_feature_oneshot_is_feature_without_its_plan_stage, ::test_built_in_workflow_loads_without_problems[feature-oneshot]; factory/engine/tests/intake/test_intake.py::test_a_feature_request_that_names_no_runbook_resolves_to_the_one_shot_workflow, ::test_a_feature_request_that_names_runbooks_resolves_to_the_planned_workflow)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_workflow.py::test_feature_oneshot_runs_spec_implement_verify_review_security_archive_in_order` passes
- **Test:** factory/engine/tests/workflow/test_workflow.py::test_feature_oneshot_runs_spec_implement_verify_review_security_archive_in_order

### Requirement: A feature run whose verify stage's report has zero test cases blocks with `gate.no_test_results`
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A feature run whose verify stage's report has zero test cases blocks w
- **CRITERION:** A feature run whose verify stage's report has zero test cases blocks with `gate.no_test_results`. (test: factory/engine/tests/engine/test_verify_languages.py::test_a_feature_run_that_changes_no_tested_language_blocks_with_no_test_results, which runs the shipped feature.yaml; the gate's own test is in test_verify_report.py)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_verify_languages.py::test_a_feature_run_that_changes_no_tested_language_blocks_with_no_test_results` passes
- **Test:** factory/engine/tests/engine/test_verify_languages.py::test_a_feature_run_that_changes_no_tested_language_blocks_with_no_test_results

### Requirement: All built-in workflows and `_triage` load without problems
The module SHALL meet the criterion named in the scenario below.

#### Scenario: All built-in workflows and `_triage` load without problems
- **CRITERION:** All built-in workflows and `_triage` load without problems. (not ticked: new-app has no file in `factory/workflows/` yet, so "all" is not testable. The six that exist load: factory/engine/tests/workflow/test_workflow.py::test_built_in_workflow_loads_without_problems, parametrised over `_triage`, bug-fix, chore, feature, feature-oneshot and research)
- **WHEN** the module is built
- **THEN** this criterion is met
- **Test:** none, because new-app has no file in `factory/workflows/` yet, so "all" is not testable. The six that exist load: factory/engine/tests/workflow/test_workflow.py::test_built_in_workflow_loads_without_problems, parametrised over `_triage`, bug-fix, chore, feature, feature-oneshot and research

### Requirement: A cycle in `needs`, an unknown skill, an unknown check or an unknown `goto` stage are each reported with their
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A cycle in `needs`, an unknown skill, an unknown check or an unknown `
- **CRITERION:** A cycle in `needs`, an unknown skill, an unknown check or an unknown `goto` stage are each reported with their path. (test: factory/engine/tests/workflow/test_workflow.py::test_a_needs_cycle_between_stages_is_reported_with_its_path, ::test_a_needs_cycle_between_tasks_is_reported_with_its_stage, ::test_an_unknown_skill_is_reported_with_its_path, ::test_an_unknown_check_is_reported_with_its_path, ::test_an_unknown_goto_is_reported_with_its_path)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_workflow.py::test_a_needs_cycle_between_stages_is_reported_with_its_path` passes
- **Test:** factory/engine/tests/workflow/test_workflow.py::test_a_needs_cycle_between_stages_is_reported_with_its_path

### Requirement: Two tasks that can run together with overlapping write scopes fail unless one `needs` the other or the file is
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Two tasks that can run together with overlapping write scopes fail unl
- **CRITERION:** Two tasks that can run together with overlapping write scopes fail unless one `needs` the other or the file is in `shared_files`. (test: factory/engine/tests/workflow/test_workflow.py::test_two_parallel_tasks_with_overlapping_scopes_fail, ::test_a_needs_between_the_tasks_lifts_the_overlap, ::test_a_literal_file_in_shared_files_is_exempt)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_workflow.py::test_two_parallel_tasks_with_overlapping_scopes_fail` passes
- **Test:** factory/engine/tests/workflow/test_workflow.py::test_two_parallel_tasks_with_overlapping_scopes_fail

### Requirement: A plugin whose `insert` is `after: verify` puts its stage immediately after `verify` in the merged workflow's
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A plugin whose `insert` is `after: verify` puts its stage immediately 
- **CRITERION:** A plugin whose `insert` is `after: verify` puts its stage immediately after `verify` in the merged workflow's stage list, records `plugin:<name>` as that stage's `source` in `run.json`, and leaves the workflow file on disk byte-for-byte unchanged. (test: factory/engine/tests/workflow/test_plugins.py::test_an_enabled_plugin_with_after_verify_puts_its_stage_right_after_verify, ::test_loading_a_plugin_leaves_the_workflow_file_byte_for_byte_unchanged; factory/engine/tests/engine/test_plugin_tasks.py::test_a_plugin_stage_after_verify_records_its_plugin_as_its_source_in_run_json; factory/engine/tests/state/test_state.py::test_a_run_json_written_before_stage_source_still_reads_and_its_stages_read_as_workflow; owner approved the StageState change 2026-12-23, D3, #475)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_plugin_tasks.py::test_a_plugin_stage_after_verify_records_its_plugin_as_its_source_in_run_json` passes
- **Test:** factory/engine/tests/engine/test_plugin_tasks.py::test_a_plugin_stage_after_verify_records_its_plugin_as_its_source_in_run_json

### Requirement: A plugin stage inserted `after: verify` makes the stage that followed `verify` wait for it, and a skipped plug
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A plugin stage inserted `after: verify` makes the stage that followed 
- **CRITERION:** A plugin stage inserted `after: verify` makes the stage that followed `verify` wait for it, and a skipped plugin stage is passed through. With `blocking: false`, a failing gate in the inserted stage is reported in the summary and does not stop the next stage. (not ticked: the chain and `blocking: false` are built and tested (test_plugins.py::test_the_stage_that_followed_verify_now_waits_for_the_inserted_stage; factory/engine/tests/engine/test_plugin_tasks.py::test_a_failed_gate_in_a_non_blocking_stage_lets_the_next_stage_start_and_is_named_in_the_summary_and_pr, ::test_a_failed_check_in_a_non_blocking_stage_is_reported_and_the_next_stage_starts, #475). Left: a skipped plugin stage passed through, because the engine does not evaluate a manifest-level `when` yet, so no plugin stage can be skipped)
- **WHEN** the module is built
- **THEN** this criterion is met
- **Test:** none, because the skipped-stage half is not built: the engine does not evaluate a manifest-level `when` yet, so no plugin stage can be skipped. The chain and `blocking: false` are tested

### Requirement: `expand_helpers` returns sibling tasks for `none` and the task itself for `native`
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `expand_helpers` returns sibling tasks for `none` and the task itself 
- **CRITERION:** `expand_helpers` returns sibling tasks for `none` and the task itself for `native`. (test: factory/engine/tests/workflow/test_workflow.py::test_expand_helpers_native_returns_the_task_itself, ::test_expand_helpers_none_returns_one_sibling_per_hint)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_workflow.py::test_expand_helpers_native_returns_the_task_itself` passes
- **Test:** factory/engine/tests/workflow/test_workflow.py::test_expand_helpers_native_returns_the_task_itself

### Requirement: An approved `tasks.md` is read into tracks by its `(runbook: <name>, needs: <n>)` headings; a plan with no tra
The module SHALL meet the criterion named in the scenario below.

#### Scenario: An approved `tasks.md` is read into tracks by its `(runbook: <name>, n
- **CRITERION:** An approved `tasks.md` is read into tracks by its `(runbook: <name>, needs: <n>)` headings; a plan with no track is refused with `plan.no_tracks`, and a runbook named twice, a `needs` that is not an earlier section and a track with no lines are each refused with `config.invalid`. (test: factory/engine/tests/workflow/test_tracks.py::test_each_runbook_heading_is_one_track_with_its_runbook_needs_and_lines, ::test_a_plan_with_no_track_is_refused_with_plan_no_tracks, ::test_a_track_id_is_its_runbook_so_a_runbook_named_twice_is_refused, ::test_needs_that_names_a_missing_section_is_refused_with_the_section_named, ::test_a_track_that_needs_itself_or_a_later_section_is_refused_so_the_order_is_acyclic, ::test_a_track_with_no_lines_is_refused_because_it_would_build_a_task_with_no_work; mutation: dropping the rule that a heading with no runbook ends a track fails 1 test)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_tracks.py::test_each_runbook_heading_is_one_track_with_its_runbook_needs_and_lines` passes
- **Test:** factory/engine/tests/workflow/test_tracks.py::test_each_runbook_heading_is_one_track_with_its_runbook_needs_and_lines

### Requirement: A failure edge may name `route: owning-tracks`, and an edge with no `route` has `route` None; an unknown route
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A failure edge may name `route: owning-tracks`, and an edge with no `r
- **CRITERION:** A failure edge may name `route: owning-tracks`, and an edge with no `route` has `route` None; an unknown route value is refused at load. (test: factory/engine/tests/workflow/test_workflow.py::test_a_failure_edge_with_no_route_keeps_its_goto_and_max_and_has_route_none, ::test_a_failure_edge_may_name_the_owning_tracks_route, ::test_an_unknown_route_value_is_refused_at_load_with_the_allowed_values)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_workflow.py::test_a_failure_edge_with_no_route_keeps_its_goto_and_max_and_has_route_none` passes
- **Test:** factory/engine/tests/workflow/test_workflow.py::test_a_failure_edge_with_no_route_keeps_its_goto_and_max_and_has_route_none

### Requirement: The engine ticks one track's `- [ ]` lines in an approved `tasks.md` when that track passes its gate, and chan
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The engine ticks one track's `- [ ]` lines in an approved `tasks.md` w
- **CRITERION:** The engine ticks one track's `- [ ]` lines in an approved `tasks.md` when that track passes its gate, and changes no other byte. Ticking twice changes nothing, an unknown track is refused, and a line inside a code fence is not ticked. A worker never writes `tasks.md` (Q23). (test: factory/engine/tests/workflow/test_tracks.py::test_ticking_a_track_ticks_only_that_tracks_lines, ::test_ticking_is_idempotent_and_keeps_every_other_byte, ::test_ticking_an_unknown_track_is_refused_with_the_tracks_that_exist, ::test_a_line_inside_a_code_fence_is_never_ticked; mutation: disabling the box change fails 2 tests and ignoring the track filter fails 1). The engine call is built: when a tracks stage's join passes, `engine.py` `_tick_passed_tracks` ticks each track in the run worktree's approved `tasks.md` (`tracks.py` `tick_track_on_pass`), and records a `tracks_ticked` event. The decision is Q23 in `docs/archive/feature-openspec.md`: the engine, not a worker, ticks `tasks.md`. The commit that built this function cited a decision id that does not exist; the fold row that carries Q23 is the feature-workflow ADR, `2026-12-03-feature-workflow-on-openspec`.
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_tracks.py::test_ticking_a_track_ticks_only_that_tracks_lines` passes
- **Test:** factory/engine/tests/workflow/test_tracks.py::test_ticking_a_track_ticks_only_that_tracks_lines

### Requirement: A runbook loads from `.factory/config/runbooks` or the kit, needs a description of at most 200 characters, ref
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A runbook loads from `.factory/config/runbooks` or the kit, needs a de
- **CRITERION:** A runbook loads from `.factory/config/runbooks` or the kit, needs a description of at most 200 characters, refuses an unknown key, extends one base one level deep (a field replaces, a list is not added to), and refuses a review skill that does not resolve. (test: factory/engine/tests/workflow/test_runbooks.py::test_a_runbook_loads_with_its_description_skill_and_task_fields, ::test_a_runbook_with_no_description_is_refused_at_load, ::test_a_description_over_the_length_limit_is_refused, ::test_a_repo_override_wins_over_the_shipped_runbook, ::test_extends_replaces_a_field_the_file_writes_and_keeps_the_rest, ::test_extends_is_one_level_deep, ::test_a_review_list_names_review_skills_and_each_must_resolve, ::test_an_unknown_key_is_refused_at_load; mutation: skipping review resolution fails 1 test)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_runbooks.py::test_a_runbook_loads_with_its_description_skill_and_task_fields` passes
- **Test:** factory/engine/tests/workflow/test_runbooks.py::test_a_runbook_loads_with_its_description_skill_and_task_fields

### Requirement: The three shipped runbooks (`contract`, `backend`, `frontend`) load from the real kit with no repo override, e
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The three shipped runbooks (`contract`, `backend`, `frontend`) load fr
- **CRITERION:** The three shipped runbooks (`contract`, `backend`, `frontend`) load from the real kit with no repo override, each with a description of at most 200 characters, `skill: implement`, and no `scope`, and their skill resolves; a repo override of a shipped name wins. (test: factory/engine/tests/workflow/test_shipped_runbooks.py::test_a_shipped_runbook_loads_with_the_real_kit_and_no_repo_override, ::test_a_shipped_runbook_names_no_scope_so_the_repos_apps_decide, ::test_a_repo_override_of_a_shipped_name_wins; mutation: adding a `scope` key to a shipped file fails 1 test)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_shipped_runbooks.py::test_a_shipped_runbook_loads_with_the_real_kit_and_no_repo_override` passes
- **Test:** factory/engine/tests/workflow/test_shipped_runbooks.py::test_a_shipped_runbook_loads_with_the_real_kit_and_no_repo_override

### Requirement: `tasks_from: tracks` makes one task per track of an approved `tasks.md`, from its runbook, with the track's `n
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `tasks_from: tracks` makes one task per track of an approved `tasks.md
- **CRITERION:** `tasks_from: tracks` makes one task per track of an approved `tasks.md`, from its runbook, with the track's `needs` as its dependencies. A track whose runbook is missing is refused, a plan with no track is refused with `plan.no_tracks`, and two parallel tracks with overlapping scopes are refused by the generated-list checks. (test: factory/engine/tests/workflow/test_tasks_from_tracks.py::test_each_track_becomes_one_task_with_its_runbooks_skill_and_scope, ::test_a_track_needs_the_task_of_the_track_it_names, ::test_a_track_whose_runbook_is_missing_is_refused_with_the_runbook_named, ::test_a_plan_with_no_track_is_refused_with_plan_no_tracks, ::test_two_parallel_tracks_with_overlapping_scopes_are_refused_like_any_generated_task, ::test_a_track_that_waits_for_another_may_overlap_it; mutation: skipping the static checks fails 1 test)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_tasks_from_tracks.py::test_each_track_becomes_one_task_with_its_runbooks_skill_and_scope` passes
- **Test:** factory/engine/tests/workflow/test_tasks_from_tracks.py::test_each_track_becomes_one_task_with_its_runbooks_skill_and_scope

### Requirement: A task may carry a `gate` list in the same shape as a stage gate, and a task with none has none
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A task may carry a `gate` list in the same shape as a stage gate, and 
- **CRITERION:** A task may carry a `gate` list in the same shape as a stage gate, and a task with none has none. (test: factory/engine/tests/workflow/test_workflow.py::test_a_task_may_carry_a_gate_list_in_the_same_shape_as_a_stage_gate)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_workflow.py::test_a_task_may_carry_a_gate_list_in_the_same_shape_as_a_stage_gate` passes
- **Test:** factory/engine/tests/workflow/test_workflow.py::test_a_task_may_carry_a_gate_list_in_the_same_shape_as_a_stage_gate

### Requirement: Tasks from `tasks_from` failing the schema stop the stage before any worker starts
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Tasks from `tasks_from` failing the schema stop the stage before any w
- **CRITERION:** Tasks from `tasks_from` failing the schema stop the stage before any worker starts. (test: factory/engine/tests/workflow/test_workflow.py::test_generated_tasks_that_fail_the_workflow_schema_are_refused; the check is expand_tasks_from, which raises config.invalid before returning any task, so no worker can start from a bad list; the stage loop that calls it is module 6B and is not merged)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_workflow.py::test_generated_tasks_that_fail_the_workflow_schema_are_refused` passes
- **Test:** factory/engine/tests/workflow/test_workflow.py::test_generated_tasks_that_fail_the_workflow_schema_are_refused

### Requirement: With `task_template`, each plain question becomes one task built from the template, an item can override a tem
The module SHALL meet the criterion named in the scenario below.

#### Scenario: With `task_template`, each plain question becomes one task built from 
- **CRITERION:** With `task_template`, each plain question becomes one task built from the template, an item can override a template field, the question reaches that task's prompt, and a bad template fails when the workflow loads. (test: factory/engine/tests/workflow/test_workflow.py::test_each_plain_question_becomes_a_task_built_from_the_template, ::test_a_question_can_override_a_template_setting, ::test_a_question_list_with_no_template_is_refused_with_the_fix_named, ::test_a_templated_question_with_no_question_text_is_refused, ::test_the_spec_research_stage_with_a_task_template_loads, ::test_a_template_that_is_not_a_valid_task_is_refused_when_the_workflow_loads, ::test_a_template_on_a_stage_without_tasks_from_is_refused; factory/engine/tests/workers/test_prompt_and_ledger.py::test_a_task_built_from_a_question_list_shows_its_question_in_the_prompt. No engine-level test runs a templated stage: the engine reads the artifact at `tasks/<tasks_from>`, not where the scope task writes it, see tasks.md item 22)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_workflow.py::test_each_plain_question_becomes_a_task_built_from_the_template` passes
- **Test:** factory/engine/tests/workflow/test_workflow.py::test_each_plain_question_becomes_a_task_built_from_the_template

### Requirement: A plugin task with `cmd`, `script` or `python` runs without an LLM, writes its artifact and log, and follows t
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A plugin task with `cmd`, `script` or `python` runs without an LLM, wr
- **CRITERION:** A plugin task with `cmd`, `script` or `python` runs without an LLM, writes its artifact and log, and follows the exit code rules. (test: factory/engine/tests/engine/test_plugin_tasks.py::test_a_plugin_cmd_task_runs_in_the_engine_and_a_non_zero_exit_routes_through_on_fail, ::test_a_plugin_script_runs_from_its_plugin_folder_and_writes_its_artifact, ::test_a_plugin_function_runs_from_its_plugin_folder_through_the_engine, real srt through the engine; ::test_a_plugin_script_exit_1_routes_through_on_fail_and_exit_2_blocks_as_a_task_error; ::test_a_plugin_task_gets_its_plugins_folder_and_a_workflow_task_gets_none; mutation: `plugin_dir=None` fails 3 tests, a script exit 1 treated as a task error fails 1 (#427), commit 571c643)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_plugin_tasks.py::test_a_plugin_cmd_task_runs_in_the_engine_and_a_non_zero_exit_routes_through_on_fail` passes
- **Test:** factory/engine/tests/engine/test_plugin_tasks.py::test_a_plugin_cmd_task_runs_in_the_engine_and_a_non_zero_exit_routes_through_on_fail

### Requirement: A plugin whose files changed after `enable` is switched off with a message naming the changed file
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A plugin whose files changed after `enable` is switched off with a mes
- **CRITERION:** A plugin whose files changed after `enable` is switched off with a message naming the changed file. (test: factory/engine/tests/workflow/test_plugins.py::test_a_plugin_whose_file_changed_after_enable_is_off_with_a_message_naming_the_file, ::test_a_changed_file_in_a_plugin_folder_names_that_file_in_the_reason; mutation: reason without the file name fails 2 tests, ignoring the hash fails 2)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_plugins.py::test_a_plugin_whose_file_changed_after_enable_is_off_with_a_message_naming_the_file` passes
- **Test:** factory/engine/tests/workflow/test_plugins.py::test_a_plugin_whose_file_changed_after_enable_is_off_with_a_message_naming_the_file

### Requirement: A `.sh` script on a system not listed in `os:` fails the workflow at load, not mid-run
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A `.sh` script on a system not listed in `os:` fails the workflow at l
- **CRITERION:** A `.sh` script on a system not listed in `os:` fails the workflow at load, not mid-run. (test: factory/engine/tests/workflow/test_plugins.py::test_a_sh_script_on_an_unlisted_system_fails_the_workflow_at_load, ::test_a_sh_script_on_a_listed_system_is_accepted; mutation: disabling the .sh check fails 1 test)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_plugins.py::test_a_sh_script_on_an_unlisted_system_fails_the_workflow_at_load` passes
- **Test:** factory/engine/tests/workflow/test_plugins.py::test_a_sh_script_on_an_unlisted_system_fails_the_workflow_at_load

### Requirement: A plugin task with no `srt` on PATH fails with `sandbox.srt_missing` before its command starts, and writes not
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A plugin task with no `srt` on PATH fails with `sandbox.srt_missing` b
- **CRITERION:** A plugin task with no `srt` on PATH fails with `sandbox.srt_missing` before its command starts, and writes nothing to the worktree. (test: factory/engine/tests/engine/test_plugin_tasks.py::test_a_plugin_task_with_no_srt_fails_with_srt_missing_before_it_runs_and_writes_nothing, a plugin script task through the engine and the real CommandAdapter with srt hidden; the script's file and the task's artifact are not written, commit 571c643)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_plugin_tasks.py::test_a_plugin_task_with_no_srt_fails_with_srt_missing_before_it_runs_and_writes_nothing` passes
- **Test:** factory/engine/tests/engine/test_plugin_tasks.py::test_a_plugin_task_with_no_srt_fails_with_srt_missing_before_it_runs_and_writes_nothing

### Requirement: A plugin whose `plugin-hashes.json` cannot be read is off for the run, and the run's summary names the reason
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A plugin whose `plugin-hashes.json` cannot be read is off for the run,
- **CRITERION:** A plugin whose `plugin-hashes.json` cannot be read is off for the run, and the run's summary names the reason. (test: factory/engine/tests/engine/test_plugin_tasks.py::test_an_unreadable_hash_file_puts_the_plugin_and_the_reason_in_the_run_summary, ::test_a_plugin_changed_after_enable_is_named_in_the_summary_and_one_never_enabled_is_not, ::test_a_run_with_every_plugin_on_has_no_plugins_off_section; the off half: factory/engine/tests/workflow/test_plugins.py::test_an_unreadable_hash_file_turns_every_plugin_off_and_the_summary_says_why; mutation: no `plugin_off` record fails 2 tests, commit 571c643)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_plugin_tasks.py::test_an_unreadable_hash_file_puts_the_plugin_and_the_reason_in_the_run_summary` passes
- **Test:** factory/engine/tests/engine/test_plugin_tasks.py::test_an_unreadable_hash_file_puts_the_plugin_and_the_reason_in_the_run_summary

### Requirement: A run whose `requires.skills` names a skill missing from `skills.lock` refuses to start, and the error names t
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A run whose `requires.skills` names a skill missing from `skills.lock`
- **CRITERION:** A run whose `requires.skills` names a skill missing from `skills.lock` refuses to start, and the error names the skill. (test: factory/engine/tests/workflow/test_plugins.py::test_a_run_refuses_to_start_when_a_recorded_plugin_requires_a_skill_the_lock_lacks, ::test_a_plugin_that_requires_a_skill_missing_from_the_lock_refuses_to_enable; mutation: disabling the missing check fails 2 tests)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_plugins.py::test_a_run_refuses_to_start_when_a_recorded_plugin_requires_a_skill_the_lock_lacks` passes
- **Test:** factory/engine/tests/workflow/test_plugins.py::test_a_run_refuses_to_start_when_a_recorded_plugin_requires_a_skill_the_lock_lacks

### Requirement: A failing hook is logged and the run carries on unchanged
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A failing hook is logged and the run carries on unchanged
- **CRITERION:** A failing hook is logged and the run carries on unchanged. (test: factory/engine/tests/engine/test_plugin_tasks.py::test_a_hook_that_exits_non_zero_is_an_event_and_the_run_goes_on_unchanged, ::test_a_hook_gets_its_plugin_folder_and_the_event_on_stdin, ::test_a_hook_that_cannot_start_is_logged_and_the_run_goes_on, ::test_a_hook_past_hook_timeout_minutes_is_killed_and_logged_as_a_failed_hook (real srt, the PID is gone after the kill), ::test_hook_timeout_minutes_is_read_from_the_machine_file_and_defaults_to_ten, ::test_a_bad_hook_timeout_minutes_fails_each_hook_before_it_starts_and_the_run_goes_on; mutation: no hook runner fails 5 tests, the timeout key not read fails 3, commit 571c643)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_plugin_tasks.py::test_a_hook_that_exits_non_zero_is_an_event_and_the_run_goes_on_unchanged` passes
- **Test:** factory/engine/tests/engine/test_plugin_tasks.py::test_a_hook_that_exits_non_zero_is_an_event_and_the_run_goes_on_unchanged

### Requirement: A plugin Python function that raises is a task error (exit 2)
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A plugin Python function that raises is a task error (exit 2)
- **CRITERION:** A plugin Python function that raises is a task error (exit 2). (test: factory/engine/tests/workers/test_plugin_runner.py::test_a_function_that_raises_is_a_task_error, factory/engine/tests/workers/test_command_adapter.py::test_a_plugin_function_that_raises_is_a_task_error)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_plugin_runner.py::test_a_function_that_raises_is_a_task_error` passes
- **Test:** factory/engine/tests/workers/test_plugin_runner.py::test_a_function_that_raises_is_a_task_error

### Requirement: A plugin that cannot be loaded, whether by a syntax error, any other error at import or a `sys.exit`, is a tas
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A plugin that cannot be loaded, whether by a syntax error, any other e
- **CRITERION:** A plugin that cannot be loaded, whether by a syntax error, any other error at import or a `sys.exit`, is a task error (exit 2). (test: factory/engine/tests/workers/test_plugin_runner.py::test_a_syntax_error_at_import_is_a_task_error, ::test_any_other_error_raised_at_import_is_a_task_error)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_plugin_runner.py::test_a_syntax_error_at_import_is_a_task_error` passes
- **Test:** factory/engine/tests/workers/test_plugin_runner.py::test_a_syntax_error_at_import_is_a_task_error

### Requirement: A plugin result with `passed: false` and no `status` is a check failure (exit 1), and a result that cannot be
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A plugin result with `passed: false` and no `status` is a check failur
- **CRITERION:** A plugin result with `passed: false` and no `status` is a check failure (exit 1), and a result that cannot be written as JSON is a task error (exit 2). (test: factory/engine/tests/workers/test_plugin_runner.py::test_a_result_with_passed_false_and_no_status_is_a_check_failure, ::test_a_result_that_cannot_be_written_as_json_is_a_task_error)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_plugin_runner.py::test_a_result_with_passed_false_and_no_status_is_a_check_failure` passes
- **Test:** factory/engine/tests/workers/test_plugin_runner.py::test_a_result_with_passed_false_and_no_status_is_a_check_failure

### Requirement: A workflow whose `join` is `quorum:N` with N above the stage's task count is refused at load
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A workflow whose `join` is `quorum:N` with N above the stage's task co
- **CRITERION:** A workflow whose `join` is `quorum:N` with N above the stage's task count is refused at load. (test: factory/engine/tests/workflow/test_workflow.py::test_a_quorum_larger_than_the_task_count_is_refused)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_workflow.py::test_a_quorum_larger_than_the_task_count_is_refused` passes
- **Test:** factory/engine/tests/workflow/test_workflow.py::test_a_quorum_larger_than_the_task_count_is_refused

### Requirement: A feature workflow with no `review-security` task before `archive` is refused at load
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A feature workflow with no `review-security` task before `archive` is refused at load
- **CRITERION:** A `feature` or `feature-oneshot` workflow that has no `review-security` task in a stage `archive` waits for, directly or through other stages, is refused at load with `config.invalid`, and the message names `review-security` and `archive`. A workflow of another type is not checked. (test: factory/engine/tests/workflow/test_feature_security_review.py::test_a_feature_workflow_with_no_security_review_is_refused_and_the_message_names_archive)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workflow/test_feature_security_review.py::test_a_feature_workflow_with_no_security_review_is_refused_and_the_message_names_archive` passes
- **Test:** factory/engine/tests/workflow/test_feature_security_review.py::test_a_feature_workflow_with_no_security_review_is_refused_and_the_message_names_archive

### Requirement: A feature request labelled `architecture` stops at an architecture decision file that validates, before `plan`
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A feature request labelled `architecture` stops at an architecture decision file that validates, before `plan`
- **CRITERION:** #476 AC-1. A feature request with the `architecture` label stops at an architecture decision file that validates, before `plan`: the run is `awaiting_approval` at stage `architecture`, `decisions/architecture.1.yaml` passes `decision.schema.json`, its packet is a `decision` kind with the architect's options and a sha that matches, and only triage and the `architect` task have run. The rules, `classify` and a person's triage answer each reach it, and so does a repo's own `feature.yaml`. (test: factory/engine/tests/engine/test_architecture_stop.py::test_a_labelled_feature_request_stops_at_an_architecture_decision_file_that_validates_before_plan, ::test_the_classify_path_reaches_the_stop, ::test_a_persons_answer_at_the_triage_stop_reaches_the_stop, ::test_a_repos_own_feature_workflow_still_loads_and_a_labelled_run_stops_and_its_first_building_task_gets_the_choice)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_architecture_stop.py::test_a_labelled_feature_request_stops_at_an_architecture_decision_file_that_validates_before_plan` passes
- **Test:** factory/engine/tests/engine/test_architecture_stop.py::test_a_labelled_feature_request_stops_at_an_architecture_decision_file_that_validates_before_plan

### Requirement: The same feature request without the `architecture` label goes straight to `plan`
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The same feature request without the `architecture` label goes straight to `plan`
- **CRITERION:** #476 AC-2. The same request without the label goes straight to `plan`: no `architect` task runs, no architecture decision file is written and the run has no `architecture` stage. (test: factory/engine/tests/engine/test_architecture_stop.py::test_the_same_request_without_the_label_goes_straight_to_plan, ::test_an_unlabelled_run_of_a_repos_own_feature_workflow_never_stops)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_architecture_stop.py::test_the_same_request_without_the_label_goes_straight_to_plan` passes
- **Test:** factory/engine/tests/engine/test_architecture_stop.py::test_the_same_request_without_the_label_goes_straight_to_plan

### Requirement: An answer to the architecture stop resumes the run, and the `plan` prompt names the chosen option
The module SHALL meet the criterion named in the scenario below.

#### Scenario: An answer to the architecture stop resumes the run, and the `plan` prompt names the chosen option
- **CRITERION:** #476 AC-3. An answer resumes the run, and the `plan` prompt names the chosen option (its name, its id and the decision's title, with the answer's notes); in `feature-oneshot` the `implement` prompt does, and in a repo's own workflow the first building task's does. A rework, a `goto` and a restarted engine do not ask again. (test: factory/engine/tests/engine/test_architecture_stop.py::test_an_answer_resumes_the_run_and_the_plan_prompt_names_the_chosen_option, ::test_a_feature_oneshot_run_stops_and_its_implement_prompt_names_the_choice, ::test_a_rework_of_plan_does_not_ask_again_and_the_new_plan_prompt_still_names_the_choice, ::test_a_persons_goto_to_spec_does_not_ask_again, ::test_a_restarted_engine_does_not_ask_again)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_architecture_stop.py::test_an_answer_resumes_the_run_and_the_plan_prompt_names_the_chosen_option` passes
- **Test:** factory/engine/tests/engine/test_architecture_stop.py::test_an_answer_resumes_the_run_and_the_plan_prompt_names_the_chosen_option

### Requirement: An architecture packet that fails blocks the run with the gate's reason and writes no architecture decision file
The module SHALL meet the criterion named in the scenario below.

#### Scenario: An architecture packet that fails blocks the run with the gate's reason and writes no architecture decision file
- **CRITERION:** #476 AC-4, as reworded at the 2026-12-24 decision sweep (D2 `blocked-file-is-fine`). A packet that fails the schema blocks the run with the gate's reason and writes no architecture decision file; the run blocks as any stage does, with a blocked file whose answers work. The packet is retried first, as an artifact that fails its schema is; a packet that is not JSON, or one whose options are the approval answers, fails the same way. Retry, goto and abort move the run; skip refuses and the file reopens. (test: factory/engine/tests/engine/test_architecture_stop.py::test_a_packet_that_fails_blocks_the_run_with_the_gates_reason_and_writes_no_architecture_decision_file, ::test_a_retry_answer_runs_the_architect_again_and_a_good_packet_then_asks_the_decision, ::test_a_goto_answer_runs_the_stage_again_at_a_new_visit_and_asks_the_decision, ::test_an_abort_answer_ends_the_run, ::test_a_skip_answer_is_refused_as_at_any_stage_with_no_skippable_gate_and_the_file_reopens)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_architecture_stop.py::test_a_packet_that_fails_blocks_the_run_with_the_gates_reason_and_writes_no_architecture_decision_file` passes
- **Test:** factory/engine/tests/engine/test_architecture_stop.py::test_a_packet_that_fails_blocks_the_run_with_the_gates_reason_and_writes_no_architecture_decision_file

## Design

# 5. Module: workflows and plugins

Part of the [phase 1 design](../roadmap-phase-1/spec.md#module-map). Build wave: 2. Contracts and acceptance criteria are in this file; shared types are in [section 18](../shared-contracts/spec.md). Terms such as run, stage, task, attempt and rework are defined in the [glossary](../roadmap-phase-1/spec.md#2-glossary).

A workflow is a YAML list of stages; each stage holds parallel tasks, a join rule, gates and what happens on failure or rejection. Plugins insert stages, tasks or gates without editing workflow files.

```yaml
name: bug-fix
type: bug                         # request type that selects this workflow
sink: pull_request                # pull_request | doc | comment
policy:
  write: true                     # false: detached worktree; a branch only at delivery into the repo
  deny_paths: [".github/**"]
defaults:
  retries: 2                      # extra attempts after a worker error
  timeout_minutes: 30
  checkpoint_every_minutes: 10
  max_restarts: 3                 # note-driven restarts per task
stages:
  - id: fix
    needs: [propose]              # stage order
    tasks:
      - id: backend
        skill: fix                # resolved through stages.map.yaml
        scope: ["services/api/**"]
        needs: []                 # task order inside the stage
        helpers: {mode: auto, max: 2, split_hints: [api-code, tests]}   # auto | native | off
        out: backend.json         # must match schemas/stage-report
    join: all                     # all | any | quorum:N
    gate:
      - {cmd: [make, build]}
      - {check: scope-diff}
      - {check: helpers-ledger, skippable: true}   # optional; `factory skip` can pass only a gate marked so
    on_fail: {goto: root-cause, max: 2}     # rework with a feedback record
    on_conflict: {goto: fix, max: 1}        # merge conflict at join
    approval: none                # none | human | when-low-confidence
    on_reject: {goto: propose}    # where a rework answer sends the run
```

**Rules the engine enforces**

- Tasks with no `needs` start together, up to the concurrency limit. A task with `cmd` and no `skill` runs without an LLM.
- Gates run in order and stop at the first failure. Prefer a command or schema check; use an LLM rubric only inside a task whose output a schema gate then reads.
- A gate may carry `skippable: true` (default `false`, and no shipped gate sets it). Only such a gate can be passed by `factory skip` on a blocked run ([module 8](../gates-and-rework/spec.md)). The one exception is `no-test-results`, the T1 block, which module 8 describes. A gate's id is the name its results carry: `cmd: [make, lint]` for a command, `schema: stage-report` for a schema, and the check name (`scope-diff`) for a check.
- `tasks_from` builds a stage's task list from an earlier artifact at run time. The engine validates the generated tasks against the workflow schema before starting them.
- **Join.** Phase 1a code waits for every task of a stage before its join, whatever `join` says. When a task fails for good, no new task starts, the tasks already running finish, and the run is blocked for a person (module 8). A failed check on a stage with `on_fail` is the exception: the stage's pending tasks still run, and every failed check routes back in one loop (#413). Every shipped workflow uses `all`. `any` and `quorum:N` load (`quorum:N` needs N no larger than the stage's task count), but no code acts on them yet. Their phase 1b rule: the join runs once one task (`any`) or N tasks (`quorum:N`) are done. Tasks still running then are stopped, as a timeout stops a task, and their changes are not joined. If so many tasks have failed that N cannot be reached, the stage fails and the run is blocked, as for any failed task.
- **A gate on a task** (E11). A task may carry its own `gate` list, in the same shape as a stage's. The engine runs it in the task's worktree when the worker has stopped and its files are committed, and before the task is marked done. The task gate judges by the same deny list as the stage gate: the task's `deny`, the workflow's `policy.deny_paths` and the deny paths that notes add. A task with no `gate` is unchanged.
- **Tracks in `tasks.md`** (E8, first half; `feature-openspec.md` Q20 and Q49). `tracks.py` `parse_tracks` reads an approved `tasks.md`. A track is a `## N. Title (runbook: <name>[, needs: <n> <m>])` heading, and its lines are the `- [ ]` items under it. `needs` names earlier section numbers, and the track's id is its runbook name, so one runbook is one track. It refuses a plan with no track (`plan.no_tracks`), a runbook named twice, a `needs` that is not an earlier section, and a track with no lines. A heading inside a code fence is not a track. **Not built:** a task from each track's runbook (E9, whose file format is not decided) and the `tasks_from: tracks` source that calls it.
- **Runbooks** (E9, owner decisions 2026-12-03; built 2026-12-03, see the next item). A runbook is a named task template in `factory/runbooks/<name>.yaml`, with a repo override in `.factory/config/runbooks/<name>.yaml` that wins (Q21). Its fields are a task's own (`skill`, `scope`, `deny`, `gate`, `timeout_minutes`, `model`, `helpers`), plus three of its own: `description`, one sentence of at most about 200 characters that the `plan` skill reads to assign scenarios, required and checked at load; `review`, a list of review skill names, each resolved like any skill at load; and `test: {cmd: [...]}`, the track's own test command (Q35). `extends: <runbook>` names one other runbook, one level deep (Q34): a field the file writes replaces that field of the runbook it extends, and a field it leaves out comes from there, so a list is replaced whole and never added to. The `review` stage of a feature run always runs `review-standards`, `review-spec` and `doubt`, and adds each runbook's `review` skills only for a track whose own diff changed a file, freezing that list once as `verify` freezes its languages. A runbook's default scope comes from the repo's `apps` in `factory.yaml` (module 3, `2026-12-03-repo-structure-in-factory-config`), and a shipped runbook names no folder. A runbook's own `scope` wins.
- **Runbooks** (E9, built 2026-12-03). `factory_engine/runbooks.py` `load_runbook` reads a runbook as a workflow is read: the repo's `.factory/config/runbooks/<name>.yaml` wins over the kit's `factory/runbooks/<name>.yaml`. A runbook needs a `description` of at most 200 characters, refused at load if missing or long. An unknown key is refused. `extends` names one base runbook: a field the file writes replaces that field, and a field it leaves out comes from the base; a base that itself extends is refused. Each `review` skill must resolve at load (`skills.unknown` otherwise). `test` is `{cmd: [...]}`. A runbook names a role and no language. The kit ships three runbooks in `factory/runbooks/`, one per role: `contract`, `backend` and `frontend`. Each names `skill: implement`, a `description`, and a `timeout_minutes`, and no `scope`, so its scope comes from the repo's `apps` (`repo_rules.default_scope_for_role`). `review` is left out because no review skill fits a runbook yet. Shipped runbooks are built and checked at load, and a repo override of the same name wins.
- **`tasks_from: tracks`** (E8, built 2026-12-03). `workflow.py` `expand_tracks` reads an approved `tasks.md` (`tracks.py` `parse_tracks`), and makes one task per track from its runbook (`runbooks.py` `load_runbook`): the runbook's skill, scope, deny, timeout, retries, model and helpers, and the track's `needs` as the tasks it waits for. It hands the tasks to the same checks as a generated list, so two parallel tracks with overlapping scopes are refused, and a track that waits for another may overlap it, because the order makes them not run together. The engine runs a `tasks_from: tracks` stage (`engine.py` `_track_specs`): it reads the `tasks.md` of the change the request names, from the run's worktree, once it exists, and freezes the track list in `tracks.json` so a later tick reads the same plan. The frozen list keeps every `TaskSpec` field, so a track reaches its worker with its runbook's skill, model, `when` and gate (issue #350; test: `test_a_track_task_reaches_its_worker_with_the_runbook_skill_and_model`); a `tracks.json` an older engine wrote without them is a `config.invalid` error whose hint is to delete the file, after which the next tick builds the tracks again from the approved plan (test: `test_a_tracks_json_frozen_by_an_older_engine_is_an_error_that_names_the_fix`). A reset that covers the stage deletes `tracks.json`, so after a rework the stage builds the tracks of the newly approved plan (issue #351; test: `test_a_reworked_plan_builds_only_the_tracks_it_now_names`); a stage still running keeps its list. With no approved plan yet the stage has no tasks and the run waits; a plan that exists but is invalid is an error. A track has no question, so the question lookup skips this source. The shipped `feature.yaml` uses it: its `implement` stage is `tasks_from: tracks`, with `route: owning-tracks` on its `on_fail` edge, so a track that fails its own per-task gate reruns alone. Its `verify` edge has `route: owning-tracks` too, so a failed test reruns only the track that owns it (G1, decision `g1-wired`; test: `factory/engine/tests/engine/test_verify_routes_failed_tests.py::test_the_shipped_feature_verify_routes_a_failed_test_to_its_owning_track_only`). The shipped `factory/runbooks/` folder is built (see the Runbooks item above).
- With `task_template`, the artifact is a list of plain questions, `[{"id": "q1", "question": "..."}]`, and each task is the template plus the item's own fields; an item may override a template field, such as `timeout_minutes`. The question goes into that task's prompt under "Your question". The template is checked as a task when the workflow loads, so a bad template fails before any run starts. A question list on a stage with no `task_template` is refused, and so is `task_template` on a stage with no `tasks_from` (owner decision, 2026-11-21).
- Lookup order: `.factory/config/workflows/`, then `factory/workflows/`. The built-in workflows, their phases and where each is specified are in the table under **Built-in workflows and scope**, below.
- A workflow file is checked against `factory/schemas/workflow.schema.json`. Only `stages` is required. A file that omits keys gets these values: `name` from the file name, `type` from the name, `policy.write: false`, `sink: pull_request` when it writes and `comment` when it does not, and the `defaults` values in the example above. A task with `cmd` and no `skill` gets `retries: 0` unless it sets its own. A task may set `max_interruptions`, an integer of 0 or more, default 3. Its Nth interruption by an engine crash fails it, so with 3 the third crash fails the task and two still resume ([module 8](../gates-and-rework/spec.md)).
- A stage with `verify` as its id has `sync_base: true` unless the file says otherwise.
- **A feature workflow keeps its security review** (Decisions, `2026-12-03-feature-needs-security-review`). `validate_workflow` refuses a workflow whose `type` is `feature` when no stage that `archive` waits for, through `needs` directly or through other stages, has a task with `skill: review-security`. It is a `config.invalid` problem like the others, with the path `stages`, and its message names `review-security` and `archive`. The rule reads `type`, not the file name, so a repo file named `feature.yaml` with no `type` (which gets `feature` from its name) is checked, and so is `feature-oneshot`. A feature workflow with no `archive` stage is not checked, because nothing in it carries the change's specs to the pull request. The check cannot tell whether the skill does its job; module 10 owns that.
- `load_workflow` reports every problem it finds in one `config.invalid` error, each with the file, the line where the YAML has one, and the path inside the file. It also resolves each task's `skill` through module 10. `validate_workflow` takes no repo, so it does not check skill names.
- The overlap check runs at load, on each stage's own tasks. Helper siblings (`expand_helpers`) are made later, when a stage starts, so they are not checked against each other or against other tasks. Their scope is the parent's, so a split task writes the same files as the task it came from. Two parallel tasks overlap when their scopes can match the same file. A listed file in `shared_files` clears an overlap only when it is the one file the two scopes share. Two glob scopes that overlap are always reported, because one listed file cannot cover every file they match.

**Built-in workflows and scope**

In phase 1a this module builds loading, validation, `expand_tasks_from` and `expand_helpers`. The engine runs the three shipped workflows. Plugins, hooks, plugin `when` and `tasks_from` for plugins are phase 1b, and so are new-app and research ([phase split](../roadmap-phase-1/spec.md#phase-split)); `feature` ships in phase 1b with seven stages (see the feature section below). The research example below ships as `factory/workflows/research.yaml` (#474).

| Workflow | Phase | Shipped file | Where it is specified |
| --- | --- | --- | --- |
| `_triage` | 1a | `factory/workflows/_triage.yaml` | [module 4](../intake-and-triage/spec.md), which holds its YAML and the triage stop |
| bug-fix | 1a | `factory/workflows/bug-fix.yaml` | This file, the example below; the failure classes in [module 8](../gates-and-rework/spec.md) |
| chore | 1a | `factory/workflows/chore.yaml` | This file, the example below |
| feature | 1b | `factory/workflows/feature.yaml` | The feature section below. Four stages today, to become `spec`, `plan`, `implement`, `verify`, `review`, `security` and `archive` (Decisions, `2026-12-03-feature-workflow-on-openspec`). Its verify stage runs one test task for each language the run changed, with a `test-report` gate (owner decision 2026-11-25, `feature-verify-per-language`). [Module 11](../human-stops/spec.md) gives an architecture stage that feature runs only for a request labelled `architecture` (row `2026-12-23-feature-runs-may-stop-for-architecture`), but no engine code evaluates the label yet (#476) or reads a skill's architect packet |
| feature-oneshot | 1b | `factory/workflows/feature-oneshot.yaml` | The one-shot feature section below. `feature` without its `plan` stage and its approval stop. Triage picks it for a `feature` request that names no runbook ([module 4](../intake-and-triage/spec.md)) |
| new-app | 1b | none | No stage list. [Module 11](../human-stops/spec.md) gives its architecture stage, which always runs |
| research | 1b | `factory/workflows/research.yaml` | This file, the example below, shipped as written (#474). Read-only, `doc` sink: the report reaches the repo as a pull request that adds `docs/research/<run id>.md`, and the branch is made only at delivery (test: `factory/engine/tests/engine/test_research_run.py::test_a_research_run_gathers_each_question_and_delivers_one_report_pull_request`) |
| reviewer-eval | phase 2 | `factory/workflows/reviewer-eval.yaml`, shipped in the kit | Not in this file. It is phase 2 work that stayed on main. It is its own workflow, not a stage in `bug-fix.yaml`: nothing starts it except a person who runs the eval by hand |

**Bug-fix workflow**

```yaml
name: bug-fix
type: bug
sink: pull_request
policy:
  write: true                     # without this the file's policy.write is false: a detached worktree and no branch
  deny_paths: [".github/**"]
defaults: {retries: 2, timeout_minutes: 30, checkpoint_every_minutes: 10, max_restarts: 3}   # the values a file gets when it omits the key
stages:
  - id: reproduce
    tasks: [{id: repro, skill: reproduce, out: repro.json}]
    gate: [{cmd: [scripts/repro-fails.sh]}]          # a failing test must exist
  - id: root-cause
    needs: [reproduce]
    tasks: [{id: cause, skill: root-cause, out: cause.json}]
    gate: [{schema: stage-report}, {check: evidence-cites-code}]
  - id: propose
    needs: [root-cause]
    tasks: [{id: plan, skill: propose, out: plan.json}]
    approval: human
    on_reject: {goto: root-cause}
  - id: fix
    needs: [propose]
    tasks:
      - {id: backend, skill: fix, scope: ["services/api/**"],
         helpers: {mode: auto, max: 2, split_hints: [api-code, tests]}, out: backend.json}
      - {id: frontend, skill: fix, scope: ["web/**"], needs: [backend], out: frontend.json}
    join: all
    gate: [{cmd: [make, build]}, {check: scope-diff}, {check: helpers-ledger}]
    on_fail: {goto: root-cause, max: 2}
    on_conflict: {goto: fix, max: 1}
  - id: verify
    needs: [fix]
    tasks:
      - {id: be-tests, cmd: [make, test-api], out: be.junit.xml}
      - {id: fe-tests, cmd: [npm, --prefix, web, test], out: fe.junit.xml}
      - {id: e2e, cmd: [make, e2e], needs: [be-tests, fe-tests], out: e2e.junit.xml}
    join: all
    gate: [{cmd: [scripts/repro-now-passes.sh]}, {schema: test-report}]
    on_fail: {goto: fix, max: 3}
  - id: review
    needs: [verify]
    tasks:
      - {id: standards, skill: review-standards, out: standards.json}
      - {id: spec, skill: review-spec, out: spec.json}
    join: all
    gate: [{check: no-blocking-findings}]
    on_fail: {goto: fix, max: 1}
```

The two review tasks replace one skill that would otherwise start two subagents, so the engine sees both. The verify stage has no LLM tasks.

**Chore workflow** (phase 1a)

A chore is a small change with no root-cause analysis and no approval stop. It has one worker task, then the repo's own check, and it has no review stage, so a chore costs one worker run. Its scope is the whole repo except the deny paths. Merge policy ([module 13](../delivery/spec.md)) decides whether a chore auto-merges.

```yaml
name: chore
type: chore
sink: pull_request
policy: {write: true, deny_paths: [".github/**"]}
stages:
  - id: implement
    tasks: [{id: change, skill: implement, scope: ["**"], helpers: {mode: off}, out: change.json}]
    gate: [{check: scope-diff}, {check: lint-clean}]
    on_fail: {goto: implement, max: 2}
  - id: verify
    needs: [implement]
    tasks: [{id: check, cmd: [scripts/check], out: check.log}]
    on_fail: {goto: implement, max: 2}
```

`scripts/check` must write `$FACTORY_TASK_DIR/check.log` itself. A `cmd` task is done only when it exits 0 and leaves its `out` file there, so a script that only prints and exits 0 still fails the task. For the sandbox grants such a script may need, see module 17A, "Traps for a command that runs a repo's own script".

**Research workflow**

```yaml
name: research
type: research
sink: doc
policy: {write: false}
stages:
  - id: scope
    tasks: [{id: questions, skill: scope, out: questions.json}]
    approval: human                     # you confirm the sub-questions, a plain list such as:
                                        #   [{"id": "q1", "question": "What does the vendor charge per seat?"}]
  - id: gather
    needs: [scope]
    tasks_from: questions.json          # one task per sub-question, in parallel
    task_template: {skill: gather, helpers: {mode: off}, timeout_minutes: 20}   # each question's task starts from this
    join: all
    gate: [{schema: source-notes}]
  - id: synthesize
    needs: [gather]
    tasks: [{id: draft, skill: synthesize, out: report.md}]
  - id: critique
    needs: [synthesize]
    tasks: [{id: red-team, skill: critique, out: critique.json}]
    gate: [{check: every-claim-has-source}]
    on_fail: {goto: synthesize, max: 1}
```

**Feature workflow**

The shipped file is `factory/workflows/feature.yaml`. It has the seven stages the owner decided on 2026-12-03 (Decisions, `2026-12-03-feature-workflow-on-openspec`, which supersedes `2026-11-24-the-feature-workflow-stage-list`): `spec`, `plan`, `implement`, `verify`, `review`, `security` and `archive`. **`implement` is one task per approved track** (E8, E9), read from the approved plan. The design of the unbuilt parts is in [`feature-openspec.md`](../../../docs/archive/feature-openspec.md): tracks in section 5A, track tests in section 5B and the router in section 4B.4. Keyword triage sends a request with "add" to `feature`, and the file lets that route start (`triage.py` `KEYWORDS`).

```yaml
name: feature
type: feature
sink: pull_request
policy:
  write: true
  deny_paths: [".github/**"]
defaults:
  retries: 2
  timeout_minutes: 30
  checkpoint_every_minutes: 10
  max_restarts: 3
stages:
  # Command task: the request's change must validate with `openspec validate --strict` (E4, Q8, Q10).
  - id: spec
    tasks: [{id: validate, cmd: [factory, change, validate]}]
  # A worker writes tasks.md from the change. The owner approves it, and gates run first (E1).
  - id: plan
    needs: [spec]
    tasks: [{id: plan, skill: plan, scope: ["openspec/changes/*/tasks.md", "openspec/changes/*/specs/*/spec.md"], out: tasks.md}]
    gate: [{check: scope-diff}]
    approval: human
    on_reject: {goto: plan}
    on_fail: {goto: plan, max: 2}
  - id: implement
    needs: [plan]
    tasks_from: tracks
    gate: [{check: scope-diff}, {check: lint-clean}]
    on_fail: {goto: implement, max: 2, route: owning-tracks}
  - id: verify
    needs: [implement]
    tasks_from: languages
    gate: [{schema: test-report}]
    on_fail: {goto: implement, max: 2, route: owning-tracks}   # a failed test reruns only its track (G1)
  - id: review
    needs: [verify]
    tasks:
      - {id: standards, skill: review-standards, out: standards.json}
      - {id: spec, skill: review-spec, out: spec.json}
      - {id: doubt, skill: doubt, out: doubt.json}
    join: all
    gate: [{check: no-blocking-findings}]
    on_fail: {goto: implement, max: 1}
  # Required: no `skippable`, and archive waits for it (4B.3).
  - id: security
    needs: [review]
    tasks: [{id: security, skill: review-security, out: security.json}]
    gate: [{check: no-blocking-findings}]
    on_fail: {goto: implement, max: 1}
  # Command task, in the run's branch, so the pull request carries the merged specs (E6).
  - id: archive
    needs: [security]
    tasks: [{id: archive, cmd: [factory, change, archive]}]
```

- **Spec.** A command task, `factory change validate`, which runs `openspec validate <id> --strict` on the change the request names. A request with no change, a repo with no `openspec/` folder and a change not in the base branch each stop the run with a named code (`change.not_named`, `change.no_openspec`, `change.missing`).
- **Plan and human approval.** The `plan` skill writes `tasks.md` into the change folder, and the owner approves it. This is the one approval stop, except for a request labelled `architecture` (see "Architecture stop for a labelled request"). `plan` has a gate, so it joins and runs its gates before the owner is asked (E1, module 6). `propose` is no longer in this workflow and stays in `bug-fix`.
- **Implement.** One worker writes the change and its tests in the whole repo (scope `**`, as in chore), so no two parallel tasks overlap. `implement` loops to itself on a failed gate, with the loop count of 2, as chore does.
- **Verify.** One test task for each language the run changed, from the project's language profiles (`tasks_from: languages`, module 17A "Verify wiring"), run in parallel. Each task writes a JUnit file into its folder, and the `{schema: test-report}` gate reads them, so a run that changed no language with a test step has 0 test cases and blocks with `gate.no_test_results` (T1, module 8). A test that fails still leaves its report (module 17A, test step), so the gate fails with the failed cases and the run goes back to `implement`, at most twice. The zero-test-case block is not a rework: it blocks the run for a person. The stage no longer runs the repo's `scripts/check`: the owner chose per-language tests over keeping `scripts/check` and over running both (2026-11-25, `feature-verify-per-language`, in [`docs/decisions.md`](../../../docs/decisions.md)). Chore and bug-fix keep `scripts/check`.
- **A repo with no language profile.** A profile is detected from a file such as `pyproject.toml` (module 17A), so a repo whose only check is `scripts/check` and that has no such file gets no test task, and its feature runs block on T1 until it has a profile or the owner skips the gate with `factory skip`. The pilot repo `plaktoz/test-adapters` is Python with only the standard library and `scripts/check`: a feature run there relies on the Python profile (pytest, detected from `pyproject.toml`) or needs a profile of its own.
- **Review.** Two review skills, as bug-fix does. `no-blocking-findings` blocks on a medium or high finding, and a finding sends the run back to `implement` once.
- **Architecture stop for a labelled request** (owner decision, 2026-12-23, row `2026-12-23-feature-runs-may-stop-for-architecture`; built, #476). No workflow file or plugin may name a stage `architecture` or a task `architect`: both ids are the engine's, and either is refused at load with `config.invalid` (`workflow.reserved_id_problems`). Every generated task list (tracks, questions and a model's own list) passes `expand_tasks_from`, which refuses the id `architect` (test: `factory/engine/tests/workflow/test_tasks_from_tracks.py::test_a_generated_list_that_names_the_architect_task_is_refused_whatever_the_artifact`). The owner's choice reaches the first building stage only while the packet is the one the owner approved: a packet edited after its answer gives no line, and so does a choice edited after approval that is not one of the packet's options (`decisions.chosen_lines` checks the sha and the choices; tests: `factory/engine/tests/engine/test_architecture_stop.py::test_a_hand_edited_approved_packet_gives_the_builders_no_choice`, `::test_an_approved_choice_edited_after_approval_gives_the_builders_no_line`). The owner's choice goes to the first skill stage of the workflow, not of a plugin (test: `factory/engine/tests/workflow/test_workflow.py::test_the_owners_choice_goes_to_the_first_workflow_stage_not_a_plugin_stage_inserted_ahead_of_plan`) (tests: `factory/engine/tests/workflow/test_workflow.py::test_a_workflow_file_may_not_name_the_architecture_stage_the_engine_adds`, `factory/engine/tests/workflow/test_plugins.py::test_a_plugin_may_not_insert_the_architecture_stage_the_engine_adds`). A request labelled `architecture` when its run is created stops a `feature` or `feature-oneshot` run for the owner's architecture choice before anything builds, and the answer reaches the first worker that builds: `plan` in `feature`, `implement` in `feature-oneshot`. An unlabelled run never stops for it, and a label added after the run starts has no effect. **How it is built.** No workflow file names the stop, and `workflow.schema.json` is unchanged. The label is matched as triage matches type labels (`triage.asks_architecture`: `strip().lower()` of each of `request.source.labels`, which a GitHub issue's labels, a markdown request's `labels:` front matter and `factory add --files` all fill). When the engine loads the run's workflow (`Engine._load`) and that workflow's `type` is `feature` (the shipped `feature` and `feature-oneshot`, or a repo's own `feature.yaml`), `workflow.with_architecture_stage` puts an `architecture` stage ahead of the first stage: one `architect` task (skill `architect`, `out: packet.json`, the workflow's default retries and timeout), `approval: human`, and every stage that needed nothing now needs it. So it sits after triage and before `spec`, every lookup of the loaded workflow's stages finds it, and the path is the same whichever way triage picked the workflow (the rules, `classify`, or a person's answer at the triage stop). A run an older engine started past triage with no such stage keeps going without one. When the task ends, the engine checks the packet (`decisions.decision_packet`): JSON, the `packet` schema once the engine has computed its `sha` and set its `stage`, the packet rules, and options that are neither the approval answers nor the blocked ones, which would make `kind_of` class it as another stop. The check is logged as the gate `decision-packet` of stage `architecture`. A good packet is written with `decisions.request(kind="decision")`, and the run waits as `awaiting_approval` with an attention item of kind `decision`. A bad packet is an artifact gate failure: the `architect` task runs again with the reason as feedback, up to its retries, and then the run blocks as any stage does, with the usual blocked file at `decisions/architecture.<visit>.yaml` whose retry, goto and abort answers work (skip refuses, since the stage has no skippable gate). **The answer.** An approved choice is given to each skill task of the first stage after the stop that runs a skill (`workflow.first_building_stage`: a skill task, a `tasks_from: tracks` stage or a skill template), as lines in its prompt's "Notes from the operator" (the option's name and id, the decision's title, who chose, and the answer's notes). A command task such as `spec`'s `validate` gets none. A question (`status: question`) sends the run back to the `architecture` stage at a new visit with the questions as the architect's feedback, and the stop asks again with the new packet. A decision stop has no rework or reject: its options are the architect's, so `record` refuses those ids; `factory stop` ends the run. **Asked once.** An approved stop is a done stage, and every rework edge, a person's `goto` and a blocked run's goto go back no further than the stage they name, so a rework to `plan` or `implement`, a `goto spec` or a restarted engine does not ask again. The choice is read from the stop's open visit at each attempt of a building task, so after `factory reopen` the run is not sent back and the stop is not asked again by the engine: a new answer recorded in the reopened file reaches the next attempt of the first building stage, and while it is reopened and unanswered that stage's tasks get no choice. (tests: factory/engine/tests/engine/test_architecture_stop.py, factory/engine/tests/workflow/test_workflow.py::test_no_feature_file_names_an_architecture_stage_and_the_stop_goes_ahead_of_the_first_stage)
- **Merge.** Feature is not in `auto.workflows`, so every feature pull request needs human review (module 13). Phase 1 keeps it that way.
- **When a loop runs out.** Each `on_fail` and `on_conflict` edge counts its own loops. `on_reject` has no `max` and no limit ([module 8](../gates-and-rework/spec.md)). When an `on_fail` or `on_conflict` loop would pass its `max`, the run is blocked for a person, with the reason naming the edge and its limit (`rework.py` `_go`). The `plan` approval has no limit: a rework answer goes to `plan` again, as the approval stop is always a person's choice.
- **Test.** `test_feature_runs_spec_plan_implement_verify_review_security_archive_in_order`, `test_spec_is_a_command_task_that_validates_the_change`, `test_plan_is_a_worker_task_with_one_approval_stop_that_gates_first`, `test_security_is_required_and_its_gate_cannot_be_skipped` and `test_archive_runs_last_in_the_branch_as_a_command_task` (`factory/engine/tests/workflow/test_workflow.py`) check the shape. `test_built_in_workflow_loads_without_problems[feature]` checks that it loads. `test_the_shipped_feature_verify_stage_builds_one_test_task_per_changed_language` and `test_a_feature_run_that_changes_no_tested_language_blocks_with_no_test_results` (`factory/engine/tests/engine/test_verify_languages.py`) run the shipped file through the engine.

**One-shot feature workflow**

The shipped file is `factory/workflows/feature-oneshot.yaml` (`feature-openspec.md` Q19, Q28 and section 10A item 11). Triage chooses it, instead of `feature`, when a `feature` request's `runbooks` list is empty (module 4, `workflow_for`). Its `type` is still `feature`. It is the feature file with the `plan` stage removed: `spec`, `implement`, `verify`, `review`, `security` and `archive`, in that order. `implement` needs `spec`, runs as one task, and has no approval stop, so a one-shot run asks the owner nothing until the pull request, except a request labelled `architecture`, which stops before `implement` ("Architecture stop for a labelled request"; not built, #476). Every other stage is the same as in `feature.yaml`, `security` is still required and cannot be skipped, and the two files are changed together. A stage has no condition field today (the architecture stop may need one, #476), so the choice is made once at triage and the file carries no branch. A request that names runbooks gets `feature` and its `plan` stage.

- **Test.** `test_feature_oneshot_runs_spec_implement_verify_review_security_archive_in_order`, `test_feature_oneshot_has_no_plan_stage_and_no_approval_stop`, `test_feature_oneshot_implement_is_one_task_that_needs_spec`, `test_feature_oneshot_keeps_security_required_and_archive_last` and `test_feature_oneshot_is_feature_without_its_plan_stage` (`factory/engine/tests/workflow/test_workflow.py`).

**Plugins**

A plugin is a folder in `.factory/config/plugins/` with one manifest. `factory plugins enable <name>` validates it and prints the merged workflow.

```yaml
# .factory/config/plugins/frontend-review/plugin.yaml
name: frontend-review
version: 0.1.0
requires: {skills: [impeccable]}         # must be in skills.lock
applies_to: [bug-fix]                     # goto fix exists only in bug-fix; feature has no fix stage and new-app has no stage list yet
when: {changed_paths: ["web/**"]}        # skipped if no UI files changed
insert:
  after: verify
  stage:
    id: frontend-review
    tasks:
      - {id: design-audit, skill: impeccable-audit, scope: ["web/**"], helpers: {mode: off}, out: audit.json}
      - {id: design-critique, skill: impeccable-critique, scope: ["web/**"], helpers: {mode: off}, out: critique.json}
    join: all
    gate: [{schema: review-findings}, {check: no-blocking-findings}]
    on_fail: {goto: fix, max: 2}
```

- **Hook points.** A plugin can insert a stage before or after a named stage (`insert`, which `plugin.schema.json` has), add a task to a stage, add a gate to a stage, or replace a task's skill. The last three have no keys in `plugin.schema.json` yet, so the schema must gain them before a manifest may use them. Phase 1b syntax: `add_task: {stage: <id>, task: {...}}`, `add_gate: {stage: <id>, gate: {...}}` and `replace_skill: {stage: <id>, task: <id>, skill: <name>}`. An added task or gate goes after the stage's existing ones. `replace_skill` changes a task's skill, because a stage has no skill of its own.
- **`when`.** The engine evaluates only `confidence_below` today (triage, `_when_holds`). Any other key holds, so a `changed_paths` condition is not enforced in phase 1a. In phase 1b, `when: {changed_paths: [...]}` on a task is checked when the task is due to start, against the files the run branch changes from its base. That is the diff the scope check reads (`gitops.changed_files`). If no changed file matches any glob, the task is skipped: it is recorded as done with no attempts, as `_skip_task` records a skipped task. A manifest-level `when` is checked when the run reaches the inserted stage. If it does not hold, the stage is marked skipped and none of its tasks or gates run.
- Plugins apply in file order and never edit workflow files. Each added stage records its source, such as `plugin:frontend-review`, in `run.json` (`StageState.source`, #475); every other stage records `workflow`.
- A plugin applies only to the workflows its `applies_to` names, by workflow name (`bug-fix`), not by the `type` key (`bug`). Its `goto` must name a stage in each of them. Phase 1b runs the goto check of `validate_workflow` on the merged workflow, so a plugin stage whose `goto` names a missing stage fails the load with `config.invalid` at `stages.<id>.on_fail.goto`, before any worker starts.
- The gate reads only the findings JSON, so free-form skill output never decides pass or fail. Impeccable needs a one-time design context per repo, listed as a plugin setup step; check its license and command names before pinning.

**Report schemas**

The spec gave no fields to four report schemas, so a gate that names one could not run. Wave 3 drafted them in `factory/schemas/`, and the owner accepted the drafts as the phase 1 schemas (wave 3, decision D1). They are the smallest shape the skills and gates need. Real model output has not been run against them yet, so the first live run may show a field to change; change the schema and its tests together.

| Schema | Written by | Fields | Read by |
| --- | --- | --- | --- |
| `stage-report` | reproduce, root-cause, propose, fix, implement | `stage`, `summary`; `claims[]` of `claim`, `file`, `line`; optional `files_changed` | `{schema: stage-report}`; `evidence-cites-code` requires at least one claim and checks each cited file and line exists in the worktree |
| `test-report` | the engine, from the verify tasks' JUnit files (`write_test_report`) | `total`, `failed[]` (test names) | `{schema: test-report}` |
| `review-findings` | review-standards, review-spec, critique, plugin reviewers | `findings[]` of `file`, `line`, `severity` (low, medium, high), `rule`, optional `message` | `no-blocking-findings`: a finding of **medium or high** blocks (the owner accepted this; it matches `review_findings_at_or_above: medium` in module 13) |
| `source-notes` | gather | `sources[]` of `address`, `says`, `trust` (free text; no scale is specified) | `{schema: source-notes}`. The check `every-claim-has-source` matches each claim of `report.md` to these addresses: every paragraph, list item and table row outside the unknowns and sources sections cites `[n]` (defined in the report's Sources list) or an address, and every cited address is in some gather task's `source-notes` ([module 8](../gates-and-rework/spec.md); owner decision D2, 2026-12-23, #474). The `synthesize` skill states this format |

`questions.json` is a list of plain questions, `{id, question}`, not `source-notes` (owner decision, 2026-11-21). `source-notes` is what each `gather` task writes. The research workflow is phase 1b; its file ships (#474). A critique whose source check fails sends the run back to `synthesize` once, and a second failure blocks the run for a person (test: `factory/engine/tests/engine/test_research_run.py::test_a_critique_failure_goes_back_to_synthesize_once_and_the_second_failure_blocks`).

**Deterministic plugin tasks, checks and hooks**

A plugin can add work that runs without any LLM: a command, a script file or a Python function it ships. Each one has a timeout, a log, an artifact and a gate, and costs no tokens. Each one runs under `srt`, with the same read and write rules as a worker (see Safety).

| Kind | In the manifest | How it runs |
| --- | --- | --- |
| Command | `cmd: ["npm", "run", "lint"]` | An argument list, run in the worktree under `srt`. The engine quotes each element, so none is read as shell syntax |
| Script | `run: {script: scripts/scan_licenses.py, args: [...]}` | The script path is taken from the plugin folder, and the task's worktree is the working folder. Under `srt`, `.py` runs with the engine's Python, an executable file runs directly, and `.sh` runs with `sh`. `.ps1` is Windows only, so it is phase 2. `os:` says where the script may run |
| Python function | `run: {python: checks.licenses:scan}` | Imported from the plugin folder in a separate Python process under `srt`, using the engine's Python |
| Skill | `skill: impeccable-audit` | An LLM worker, as before |

```yaml
# .factory/config/plugins/license-check/plugin.yaml
name: license-check
version: 0.1.0
applies_to: [bug-fix]                     # goto fix exists only in bug-fix
os: [linux, macos, windows]               # where its scripts may run
insert:
  after: verify
  stage:
    id: license-check
    tasks:
      - id: scan
        run: {script: scripts/scan_licenses.py, args: ["--out", "licenses.json"]}
        out: licenses.json
        timeout_minutes: 5
    gate:
      - {schema: plugin:license-check/report}                 # plugin-shipped JSON Schema
      - {check: plugin:license-check/no-forbidden-licenses}   # function in gates/
    on_fail: {goto: fix, max: 1}
hooks:
  - on: [pr_opened, run_done]
    run: {script: hooks/post_to_teams.py}  # side effect only, never blocks the run
```

**Plugin manifest fields** (`plugin.schema.json`; the schema rejects any other key)

| Field | Required | Meaning |
| --- | --- | --- |
| `name`, `version` | yes | The plugin's name and version string |
| `applies_to` | yes | Workflow names it applies to, such as `bug-fix` |
| `insert` | yes | `stage` (required) with `id` (required), `needs`, `tasks`, `join`, `gate`, `on_fail`, `on_conflict`, `approval`, `on_reject` and `blocking` (a boolean, default `true`), and `after` or `before` naming the stage it goes next to. No other key is allowed. `blocking: false` with `on_fail` is refused with `config.invalid` |
| `requires` | no | `skills`: skill names that must be in `skills.lock` |
| `when` | no | A condition on the run, checked when the inserted stage is reached (see below) |
| `os` | no | Systems the plugin's scripts may run on: `linux`, `macos`, `windows` |
| `hooks` | no | A list of `{on, run}`; `on` names events, `run` a `script` or `python` with its `args` |

The schema does not yet take `add_task`, `add_gate` or `replace_skill`; those are phase 1b, as the hook points below say. It takes `blocking` (#475, below).

**The contract a deterministic task follows**

- **Inputs.** Environment variables `FACTORY_RUN_ID`, `FACTORY_STAGE`, `FACTORY_TASK_ID`, `FACTORY_WORKTREE` and `FACTORY_TASK_DIR`. A Python function also gets the same values as JSON on stdin.
- **Outputs.** Its artifact goes in `FACTORY_TASK_DIR`; stdout and stderr go to `worker.log`. A Python function returns its result as JSON on stdout.
- **Exit codes** depend on the kind of task:
  - **`cmd` tasks** (and gate commands) wrap tools the factory does not control, such as `make`, `npm` and `pytest`, whose exit codes vary. The engine first checks that the binary exists and starts. After that, 0 means passed and any non-zero exit means the check failed, so the stage's `on_fail` rework applies. A missing binary, a timeout or a kill by signal is a task error.
  - **Plugin `script` and `python` tasks** are written to this contract: 0 passed; 1 the check found a problem, so `on_fail` rework applies; 2 or higher the task itself failed, a worker error retried up to `retries`. The engine routes an exit 1 as it routes a `cmd` task's check failure (D2): a `task_gate_failed` event with the exit code, and feedback whose gate names the script or function and its args (#427).
  - A task error in a deterministic task defaults to 0 retries, because a rerun gives the same answer
- **Working folder.** The worktree; nothing is written outside it and `FACTORY_TASK_DIR`.
- **Checks.** A plugin check gets the `GateContext` as JSON on stdin and prints a `GateResult` as JSON. It runs in a separate process, so a faulty plugin cannot break the engine.
- **Hooks.** A hook runs after the named event, with the event as JSON on stdin. A failing hook is logged and never stops or changes the run. Built (#427): after each pass, `engine.py` `_run_hooks` runs each hook of each plugin that is on for the run's workflow once for each event in `events.jsonl` whose type its `on` names. The hook runs through the command adapter under `srt`, from its plugin's folder, with the whole event (`seq`, `ts`, `type`, `run_id`, `data`) as JSON on stdin. Its own folder, `hooks/<event seq>-hook-<plugin>-<index>/work/` in the run folder, is both its working folder and its task folder, so `srt` lets it write nowhere the run reads. The engine records a `hook_done` event for exit 0 and a `hook_failed` event for anything else (`plugin`, `hook` index, `event_seq`, `on`, `reason`, `exit_code`). Those two events are the record a later pass reads, so each hook runs once for each event, and an engine that stops between a hook and its record runs it again. A hook's own record never starts a hook. A hook that cannot start (no `srt`, a script that is not in the plugin) is a `hook_failed` event too.
- **Failures.**
  - *Invalid stdin.* A Python function reads its context as JSON on stdin. Input that is not JSON is a task error (exit 2), and the function is not called.
  - *Raised error or bad import.* The rule is: exit 1 is only for a check that ran and found a problem. Anything that stops the plugin from running to a result is a task error (exit 2). That covers a function that raises, a function that calls `sys.exit`, a module or function that does not exist, a syntax error in the module, and any other error raised, or `sys.exit` called, while the module is imported. The message goes to stdout, and so to `worker.log`.
  - *Bad result.* A check returns a GateResult as JSON. `passed: false` is a check failure (exit 1), and `passed: true` passes (exit 0). A result dict may also carry a `status` of `passed` (exit 0) or `check_failed` (exit 1), and `status` wins over `passed`. Any other `status` is a task error (exit 2). A result that is neither a dict nor a bool, or that cannot be written as JSON, is a task error (exit 2). A bool maps true to 0 and false to 1.
  - *Timeout.* The engine kills the task's process group at its `timeout_minutes`, and the attempt is a worker error. A deterministic task has 0 retries by default, so the task fails and the run is blocked for a person (module 8).
  - *Hook.* A hook that fails or times out is logged, and the run carries on. A hook is killed after 10 minutes. No manifest key sets that limit in phase 1: the machine file's `hook_timeout_minutes` does (#427), a number above 0, 10 when unset. A hook killed at the limit is a `hook_failed` event with reason `timeout`. Any other value is a `hook_failed` event with the value in its reason, and the hook does not start. A file error while the hook's folder is made or the hook starts (a full disk, a permission error) is a `hook_failed` event with no exit code, and the run carries on (test: factory/engine/tests/engine/test_plugin_tasks.py::test_a_hook_that_hits_a_file_error_is_logged_and_the_run_goes_on, ::test_a_hook_whose_folder_cannot_be_made_is_logged_and_the_run_goes_on).

**Safety**

- `factory plugins enable` lists every command, script and function the plugin will run, then records a hash of the plugin folder in `$FACTORY_HOME/plugin-hashes.json`, keyed by repo key. The hash is never stored in the repo, so a commit cannot approve its own plugin change.
- If any plugin file changes later, the plugin is switched off until enabled again, so reviewed code is the code that runs. The hash is checked each time a run loads its workflow, so a plugin edited while a run goes is off from that run's next load on: its stage leaves the merged workflow, a plugin task not yet started never runs, and the run goes on through the stages that are left and names the plugin in its summary (#445). A run does not keep the reviewed copy instead: a plugin task runs from the repo's plugin folder, because srt denies reading the kit snapshot under the factory home (decision `plugin-task-runs-from-the-repo-folder`), so keeping the plugin on would run the edited code. A run whose snapshot is made after a change finds the hash changed, so the plugin is off for that run. (test: factory/engine/tests/engine/test_plugin_tasks.py::test_a_plugin_edited_before_its_stage_starts_never_runs_and_the_run_finishes, ::test_a_plugin_edited_while_its_stage_runs_leaves_the_run_to_finish)
- **When a plugin cannot be trusted or sandboxed, the plugin stops; nothing runs unreviewed or unsandboxed** (owner decision, 2026-11-24). (a) `srt` is missing for a plugin task: the task fails fast with `sandbox.srt_missing` and runs nothing, as a worker does (module 9). (b) `plugin-hashes.json` cannot be read, or the plugin's hash does not match it: the plugin is off for the run, and the run's summary says why. Built (#427): as a run delivers, the engine records a `plugin_off` event (`plugin`, `reason`) for each plugin that is off and that names the run's workflow, or whose manifest cannot be read (`plugins.off_plugins`). It names a plugin in the repo's folder when the hash file cannot be read, and a plugin the hash file records otherwise, so a plugin never enabled is not named. `summary.md` then ends with a `## Plugins off` section, one line for each: `- <plugin>: <reason>`. A run with no plugin off has no such section. (c) `requires.skills` names a skill that is not in `skills.lock`: the run refuses to start, and the error names the skill. These rules are phase 1b, with plugins; the phase 1a engine has no plugin loader yet.
- A plugin's commands, scripts, Python functions, checks and hooks run under `srt` with the same read and write rules as a worker (module 9). A plugin task runs from the repo's plugin folder (`engine.py` `_plugin_dir`, from the stage's `source: plugin:<name>`), the folder whose hash the load checked. The kit snapshot's copy is under the factory home, which `srt` denies. A plugin check is a Python function, so it is covered by the same rule. The factory home and the credential folders cannot be read, and writes reach only the worktree and the task folder. Network is denied unless the task names hosts: a workflow `cmd` task may carry `network: {allow, mach, local_binding}` and a profile step its own `network` key (module 17A), and only that one task's srt settings get them. A plugin task has no such key, so it has no network. `srt` is a boundary the factory does not own, so enable only plugins you have read.

**Module contract: 5 Workflows and plugins**

- **Depends on:**
  - 3: `load_config`, `validate`
  - 8: `known_checks`
  - 10: `resolve_skill`, used to fail fast on unknown names
  - 17A: `language_tasks`, which builds one test task for each detected language the run changed. The engine calls it for `tasks_from: languages` (from the engine's freeze-languages step in `engine.py`, which writes `languages.json` once per run), and the shipped `feature.yaml` uses that source. Its signature is in 17A, which takes the worktree, the config, the step and the changed paths, not an artifact file.
- **Writes:** nothing at run time; `plugins enable` records the reviewed hash in `$FACTORY_HOME/plugin-hashes.json`.
- **CLI it backs:** `plugins enable`, `plugins disable`.

```python
# workflow.py
def load_workflow(repo: Path, cfg: Config, name: str, *, apply_plugins: bool = True,
                  config_root: Path | None = None) -> Workflow
    """Lookup .factory/config/workflows, then factory/workflows; apply plugins; validate. `plugins enable` passes
    `apply_plugins=False` to read the workflow as the file has it, before it merges the plugin's insert. A run passes
    `config_root`, its kit snapshot's `.factory/config`, so a repo override edited after the snapshot cannot change it."""
def validate_workflow(wf: Workflow, cfg: Config) -> list[Problem]
    """duplicate stage and task ids, needs on unknown or cyclic stages and tasks, a task that does not set exactly one of skill,
    cmd or run (a run task is a plugin task, phase 1b; the phase 1a code checks skill and cmd only), unknown check names, unknown goto targets, a quorum larger than the stage's tasks, overlapping parallel
    write scopes, shared_files owners that are not tasks. Schema and skill names are checked by load_workflow."""
def expand_tasks_from(stage: Stage, artifact: Path) -> list[TaskSpec]   # validated like static tasks
    """artifact is a JSON array with one task object per item. Each item must match the workflow schema's task form,
    and the list must pass the checks of a static stage (needs, cycles, overlapping scopes). With the stage's
    task_template, each item is {id, question} plus any task field it overrides."""
def expand_helpers(task: TaskSpec, subagents: Literal["native", "none"]) -> list[TaskSpec]
    """native: [task]; none or mode off: one sibling task per split hint.

    Each sibling is a copy of the task with `id` = `<task id>-<hint>`, `out` = the task's `out` with `-<hint>` before
    the extension (`backend.json` -> `backend-api-code.json`; no extension -> `<out>-<hint>`), and every other field
    (`skill`, `scope`, `deny`, `needs`, `model`, `retries`, `timeout_minutes`) copied from the parent. Its `helpers` is `{mode: off, max: 0, split_hints: []}` with the parent's timeout, so it does
    not split again. A task with no split hints comes back unchanged, so a stage has the same shape with helpers off
    as with them on."""
# plugins.py
def enable_plugin(repo: Path, cfg: Config, name: str) -> Workflow    # returns merged result to show
def disable_plugin(repo: Path, name: str) -> None

# types.py (owned by 18, so 5 and 8 never import each other)
@dataclass
class Workflow: name: str; type: str; sink: str; policy: Policy; defaults: Defaults; stages: list[Stage]
                regenerate_at_join: list[str]; join_cmd: list[str] | None; shared_files: dict[str, str]
@dataclass
class Stage:    id: str; needs: list[str]; tasks: list[TaskSpec]; tasks_from: str | None; join: str
                gate: list[GateSpec]; on_fail: OnFail | None; on_conflict: OnFail | None
                approval: str; on_reject: str | None; sync_base: bool; source: str; task_template: dict | None; blocking: bool   # workflow or plugin:<name>; with tasks_from, the fields each question's task starts from; blocking: false only on a plugin stage that reports without stopping the run (#475), true otherwise
@dataclass
class TaskSpec: id: str; skill: str | None; cmd: list[str] | None; run: RunSpec | None; scope: list[str]; deny: list[str]
                needs: list[str]; helpers: HelperPolicy; out: str | None; timeout_minutes: int
                retries: int; model: str | None; when: dict | None; max_interruptions: int; network_domains: list[str]; network_mach: list[str]; network_local_binding: bool; gate: list[GateSpec]   # gate: the task's own gates, run in its worktree when the task ends and before the join, [] when none (E11); max_interruptions: 3 when the file omits it; network_domains: hosts this task may reach under srt (17A), [] when none; network_mach: macOS Mach services this task's srt settings grant (17A, only com.apple.trustd.agent), [] when none; network_local_binding: whether this task may use local ports under srt (17A, issue 255, Gradle and the C# test step), false when its profile step does not name it. A workflow `cmd` task sets all three through its `network` key, `{allow: [hosts], mach: [service], local_binding: true}`, checked as 17A says ("The `network` key on a workflow `cmd` task"); a skill task that carries the key is refused with `config.invalid`
```

- **Fields.** `GateSpec`, `RunSpec`, `OnFail` and `HelperPolicy` are defined in [section 18](../shared-contracts/spec.md). `Policy` and `Defaults` are not in section 18, so their fields are these, as in `types.py`:
  - `GateSpec`: `kind` (`cmd`, `check` or `schema`), `cmd`, `check`, `schema`, `args` (empty from a workflow file) and `skippable` (default false).
  - `RunSpec`: exactly one of `script` or `python`, and `args`, a list of strings.
  - `OnFail`: `goto` (a stage id), `max` (the loop count) and `route`, which is `None` or `owning-tracks` (E16, the router's edge field, built 2026-12-03). With `None` an edge reroutes every task of the target stage, as it always has. With `owning-tracks` the router sends each problem to the tracks whose scope owns its file. The router itself (E14) and the task reset (E15) are not built.
  - `HelperPolicy`: `mode` (`auto`, `native` or `off`), `max`, `split_hints` and `timeout_minutes` (optional). When a task has no `helpers` key, the mode is `off` and the maximum is 0.
  - `Policy`: `write` (a boolean, default false) and `deny_paths` (a list of globs). It is the `policy:` key.
  - `Defaults`: `retries`, `timeout_minutes`, `checkpoint_every_minutes` and `max_restarts`, the `defaults:` key. Each has the value in the example above when a file omits it.
- **Join-time keys.** `regenerate_at_join` lists files that are not joined from task changes, such as lockfiles and generated code. At each join, a task's edits to them are dropped from its diff. `join_cmd` is a command, as a list, that runs once after the last task joins, and only when `regenerate_at_join` is not empty. If it exits 0, the listed files are staged and committed as `chore: regenerate lockfiles at join`. If it exits non-zero, nothing is committed, and the join still succeeds. `shared_files` maps a file to the task that owns it. Load checks that the owner is a task, and a listed file clears the overlap check. The engine does not order the other tasks after the owner, so a workflow that needs that order must also add `needs`.

- **Run and test:** `pytest factory/engine/tests/workflow` against the built-in workflows that ship (`_triage`, bug-fix and chore in phase 1a, feature and feature-oneshot in phase 1b) and broken fixtures; `factory plugins enable frontend-review --json`.
- **Errors:** all fail fast at load or enable; no run starts on an invalid workflow.

Acceptance criteria:


**Choices made where this file was silent (2026-11-21, issue 55)**

- Phase 1b `any` and `quorum:N`: the join runs once enough tasks are done, tasks still running are stopped and not joined, and a quorum that cannot be reached fails the stage.
- Hook point keys `add_task`, `add_gate` and `replace_skill`, with the shapes shown above. An added task or gate goes after the stage's own, and `replace_skill` acts on a task because a stage has no skill.
- A plugin manifest's `when` is checked when the run reaches the inserted stage. If it fails, the stage is marked skipped.
- **An inserted stage joins the chain** (owner decision D4, 2026-11-22). The stage waits for the stage `after` names, and the stage that followed it waits for the inserted stage, so the loader rewrites that next stage's `needs` in the merged workflow. A plugin author lists no order. A `before` insert does the same in the other direction: the named stage waits for the inserted one. A skipped inserted stage (its `when` fails) is passed through, so the next stage waits for what the skipped stage waited for.
- **A stage that reports without blocking** (owner decision D4, 2026-11-22, phase 1b, like GitLab's `allow_failure`). A manifest may mark its inserted stage `blocking: false`. The stage runs, its gate results and findings go into the run summary and the pull request, and a failure does not stop the next stage or add a rework loop. The default is `blocking: true`, which is the chain above. Built (#475): `plugin.schema.json` takes `insert.stage.blocking` as a boolean, so `blocking: "no"` fails the load with the key named, and the merged `Stage` carries it as `blocking`. Every gate of every task in such a stage runs, and each failed one is a `gate_failed` event with its stage; the join is kept, and the stage ends `done`, so the next stage starts; a task's failed check (D2) there is a `task_gate_failed` event and the task ends `done`. The stage never follows `on_fail`, so a manifest that sets `on_fail` beside `blocking: false` is refused at load with `config.invalid`. A failed artifact gate (a worker error) is still retried as in any stage. The summary's Evidence line names each failed gate with its stage (`extra: cmd: [make, lint]`), so the pull request body does too, and the failure fails `auto.require.gates`, so such a run is never auto-merged (module 13). Tests: `test_plugins.py::test_blocking_that_is_not_a_boolean_fails_the_plugin_load_with_the_key_named`, `::test_blocking_false_with_on_fail_is_refused_at_load`, `test_plugin_tasks.py::test_a_failed_gate_in_a_non_blocking_stage_lets_the_next_stage_start_and_is_named_in_the_summary_and_pr`, `::test_a_run_with_a_failed_non_blocking_gate_is_never_auto_merged`, `::test_a_failed_check_in_a_non_blocking_stage_is_reported_and_the_next_stage_starts`, `::test_a_non_blocking_stage_runs_and_names_every_failed_gate_of_every_task`.
- A `changed_paths` glob matches the files the run branch changes from its base, the diff the scope check reads.
- A hook is killed after 10 minutes, the same default as the repo hook timeout in module 17A.
- Hooks and plugin checks run under `srt` with the same rules as a plugin task, because no spec text gives them their own boundary.
- The merged workflow of a plugin is checked with the same goto check as any workflow, so a missing goto target fails the load.
- A plugin's `goto` must name a stage in every workflow its `applies_to` names.
- The license-check example's `applies_to` is narrowed to bug-fix, because only bug-fix has the `fix` stage its `goto` names.


## Decisions

A row changes only through a new `proposed` ADR in `docs/adr/`. To read a folded ADR in full, see `docs/adr/README.md`; the Id cell is the file name without `.md`.

| Rule | Why | Not chosen | Id |
| --- | --- | --- | --- |
| `RunSpec` has `script`, `python` and `args`. Exactly one of `script` and `python` is set. | It freezes what the spec already writes and changes no example. The schema can check it. | A tagged union with a `kind` field. | 2026-11-14-runspec-script-or-python (Q4) |
| Accept the draft report schemas as the phase 1 schemas. | The drafts are the smallest shape that makes bug-fix run. A live run will show whether a field is wrong. | Keep them as drafts until a live run. Also write a merge schema now. | 2026-11-15-accept-draft-report-schemas (wave 3 D1) |
| The bug-fix `verify` to `fix` loop has `max: 3`. | The shipped value is the one the tests pin. A walkthrough example is the easier thing to change. | Keep `max: 2` and change the walkthrough. | 2026-11-15-bug-fix-loop-count-3 (wave 3 D2) |
| Keep phase 2 PRs #39 and #40 on main. `reviewer-eval.yaml` ships in the phase 1 kit. | No work is needed. The owner accepted the cost that `factory init` copies the workflow. | Move the workflow out of the kit. Revert both PRs. | 2026-11-15-keep-reviewer-eval-on-main (wave 3 D3) |
| The reviewer eval is its own workflow, `reviewer-eval`, not a stage in `bug-fix.yaml`. A person starts it by hand. A scheduled or CI run, an eval stage in any shipped workflow, and cases under `factory/` each need a new ADR. | A stage would cost money on every bug fix, grade fixtures not the real change, and put fixtures in the kit. | An eval stage in `bug-fix.yaml`. | 2026-11-15-reviewer-eval-outside-bug-fix |
| Keep the nine choices made where this file was silent: joins, hook keys, `when`, `changed_paths`, timeout, `srt`, goto checks and the license example. | The section marks each choice as made where the file was silent, so a reader can tell it from a rule the file already had. | None recorded: the owner's walkthrough option list is not in the repo (the ADR says so). | 2026-11-21-keep-the-nine-module-5-choices |
| A plugin task exits 0 on pass, 1 on a failed check and 2 on a task error. A result with no `status` is decided by `passed`. | A check that reports `passed: false` must not pass the gate. | None recorded: the owner's walkthrough option list is not in the repo (the ADR says so). | 2026-11-21-plugin-exit-codes-match-the-spec |
| A research question list is plain questions. A `task_template` on the stage builds one task per question. | A plain list is the only form that shows just the questions, and the template keeps task settings in one place. | Full task objects written by the scope step. | 2026-11-21-research-questions-use-a-task-template (D2) |
| A plugin stage inserted `after` a stage joins the chain: the stage that followed it waits for it. A manifest may mark the stage `blocking: false` (phase 1b) so it reports its results and a failure does not stop the next stage. | `after: verify` reads as in the chain, and making each author rewire the stages invites a check that blocks nothing. The non-blocking mode is the owner's addition, like GitLab's `allow_failure`. | The author lists which stages wait for the plugin (easy to write a plugin that gates nothing; a larger manifest format). | 2026-11-22-owner-calls D4 splice-into-chain |
| A feature run starts from an OpenSpec change the owner wrote and merged. Its stages are `spec` (a command task, `openspec validate --strict`), `plan` (a worker writes `tasks.md`, and the owner approves it, the one approval stop, except a labelled request's architecture choice (row `2026-12-23-feature-runs-may-stop-for-architecture`)), `implement` (one task per approved track), `verify`, `review` (standards, spec and a doubt agent), `security` (required, not skippable) and `archive` (a command task, `openspec archive`). `propose` leaves the feature workflow and stays in `bug-fix`. A request that names no runbook is one-shot, with its own file `feature-oneshot.yaml`. No architecture stage, except for a labelled request (see `2026-12-23-feature-runs-may-stop-for-architecture`). **Built so far:** E1 (gates at an approval stage), E3 (the request fields), E11 and E12 (a gate on a task, and its retry). The shipped `factory/workflows/feature.yaml` is still the four-stage file until the remaining items land. | The owner wants a feature to start from a settled spec, so the approval lands once on a document a person can read, and each later worker reads the same document from the repo. OpenSpec 2.2.0 validates and archives what this repo needs, and the engine already has parallel tasks with a scope each, `needs` ordering and `tasks_from`. Option 2 (keep `propose`, add a schema gate and a prompt section) costs far less and loses because the owner would still approve a JSON plan read in a decision file, a vague request would still reach the `propose` worker, and no spec would exist to check the code against. | Keep `propose` and add a schema gate and a prompt section for the plan. Only pass `plan.json` into the `implement` prompt. An `architecture` stage, which needs a rule evaluator that no engine code has. | 2026-12-03-feature-workflow-on-openspec (supersedes 2026-11-24-the-feature-workflow-stage-list) |
| A runbook that `extends` another is combined field by field: a field the file writes replaces that field, and a field it leaves out comes from the runbook it extends. A list is replaced whole. | It is the rule the engine already uses to combine a task template with an item, and it never gives a repo a path it did not write. A shipped list is short enough to copy. | Add to lists and replace other fields. Replace by default and add to lists under `merge: true`. | 2026-12-03-runbook-format D1 replace-each-field |
| Each runbook has a required `description`, one sentence of at most about 200 characters, checked at load. The `plan` skill reads it with the specs to decide which track gets which scenario. | A sentence is the form a model reads best, and checking it at load refuses a runbook with none before a run. The choice of track stays in the plan, which the owner approves. | The plan reads each runbook's scope, which needs it to guess files first. A keyword list, which misses a scenario that uses none of the words. | 2026-12-03-runbook-format D2 description-field |
| A runbook may list `review` skills. The `review` stage always runs `review-standards`, `review-spec` and `doubt`, and adds a runbook's `review` skills only when that track's own diff changed a file. The list is frozen once, as `verify` freezes its languages. | It applies Q31, costs nothing for work that did not happen, and follows how `verify` already builds its tasks from what changed. | Run every runbook's review skills every time. Name no review skills in a runbook and add checks as plugins, which reverses Q31. | 2026-12-03-runbook-format D3 added-for-changed-tracks |
| A `feature` or `feature-oneshot` workflow is refused at load when no `review-security` task sits in a stage `archive` waits for, directly or through other stages. A workflow of another type is not checked. | A repo's own workflow file wins over the shipped one and a plugin cannot remove a stage, so only the loader keeps the review in (feature-openspec 4B.3, 10A item 12). `needs` decides "before", so a review beside or after `archive` does not count. | Checking in `factory doctor` only (a repo that never runs it keeps the gap); a stage field that marks a review required (a schema change); leaving the one-shot file out (it has no `plan` but opens the same pull request). | `2026-12-03-feature-needs-security-review` (feature-openspec 10A item 12) |
| A request labelled `architecture` when its run is created stops a `feature` or `feature-oneshot` run for the owner's architecture choice before anything builds. The answer reaches `plan` in `feature` and `implement` in `feature-oneshot`. An unlabelled run never stops for it, and a later label has no effect. Owner decision, 2026-12-23. Built (#476): the engine adds the stage when it loads a labelled feature run's workflow (see the feature section). | The owner chooses when to be asked (P3), and a label is a rule code can check without a guess (P2). How the stop is built (a stage condition in `workflow.schema.json`, or workflow files that triage picks) is #476's to decide, and a schema change there is its own stop trigger. | No new stop: the `plan` worker writes the choice into `tasks.md`, which the owner already approves (one question fewer, but free prose, and one-shot is never asked). Only `feature` stops. Keep the row: feature never stops. The full module 11 rule (a module count that needs a value, and a datastore or service no check can see before `plan`). | 2026-12-23-feature-runs-may-stop-for-architecture (option 1, owner answer in chat on 2026-12-23, recorded on #476; amends one row of 2026-12-03-feature-workflow-on-openspec) |
