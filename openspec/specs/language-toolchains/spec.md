---
module: 17A
build_wave: "1"
---
# language-toolchains Specification

## Purpose
Each language in a repo has a toolchain profile: how to detect it, and the deterministic commands to format, lint, test and build it. The engine formats each task's files once, after its worker has stopped, and gates on a clean lint, so joined code is formatted whatever the worker produced, in any supported language. Mid-attempt checkpoints never format, because a formatter would rewrite files the worker is still editing.

## Requirements

### Requirement: Maven and Gradle Java, TypeScript, Python and Go fixtures are detected with the right variant
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Maven and Gradle Java, TypeScript, Python and Go fixtures are detected
- **CRITERION:** Maven and Gradle Java, TypeScript, Python and Go fixtures are detected with the right variant. (test: factory/engine/tests/toolchains/test_toolchains.py::test_detection_picks_the_right_profile_and_variant (Maven, Gradle, npm, ruff, go, dotnet), ::test_a_repo_with_java_and_typescript_detects_both)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/toolchains/test_toolchains.py::test_detection_picks_the_right_profile_and_variant` passes
- **Test:** factory/engine/tests/toolchains/test_toolchains.py::test_detection_picks_the_right_profile_and_variant

### Requirement: After a worker leaves unformatted code, the task's final commit contains formatted code, and a checkpoint take
The module SHALL meet the criterion named in the scenario below.

#### Scenario: After a worker leaves unformatted code, the task's final commit contai
- **CRITERION:** After a worker leaves unformatted code, the task's final commit contains formatted code, and a checkpoint taken while the worker runs does not run the formatter. (test: factory/engine/tests/engine/test_format_after_worker.py::test_the_tasks_final_commit_holds_formatted_code_and_notes_stay_out, ::test_a_formatter_that_fails_fails_the_attempt_and_the_unformatted_file_is_not_committed, ::test_a_cmd_task_is_never_formatted_even_when_it_writes_a_python_file; factory/engine/tests/toolchains/test_toolchains.py::test_format_changed_files_runs_each_profile_on_its_own_files_only, ::test_a_build_tool_formatter_runs_once_with_no_file_arguments. The tests use a stub `ruff`; no test formats a Java fixture)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_format_after_worker.py::test_the_tasks_final_commit_holds_formatted_code_and_notes_stay_out` passes
- **Test:** factory/engine/tests/engine/test_format_after_worker.py::test_the_tasks_final_commit_holds_formatted_code_and_notes_stay_out

### Requirement: A lint violation fails `lint-clean`, and the feedback record lists file, line and rule
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A lint violation fails `lint-clean`, and the feedback record lists fil
- **CRITERION:** A lint violation fails `lint-clean`, and the feedback record lists file, line and rule. (test: factory/engine/tests/toolchains/test_toolchains.py::test_a_lint_violation_fails_lint_clean_and_lists_file_line_and_rule, ::test_a_lint_violation_reaches_the_feedback_record_with_file_line_and_rule (stub ruff on PATH; build_feedback writes the record))
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/toolchains/test_toolchains.py::test_a_lint_violation_fails_lint_clean_and_lists_file_line_and_rule` passes
- **Test:** factory/engine/tests/toolchains/test_toolchains.py::test_a_lint_violation_fails_lint_clean_and_lists_file_line_and_rule

### Requirement: Repo hooks run on the join commit and before push, and a failing hook routes to rework; checkpoint commits ski
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Repo hooks run on the join commit and before push, and a failing hook 
- **CRITERION:** Repo hooks run on the join commit and before push, and a failing hook routes to rework; checkpoint commits skip hooks. (test: factory/engine/tests/engine/test_repo_hooks_route.py::test_a_failing_repo_hook_on_the_join_commit_routes_the_run_back_to_implement, ::test_checkpoints_skip_the_pre_commit_hook_and_only_the_join_runs_it, ::test_a_failing_pre_push_hook_routes_the_run_back_to_rework_and_does_not_crash_the_tick; factory/engine/tests/gitops/test_gitops.py::test_a_failing_pre_push_hook_is_git_hook_failed_with_its_output. The push route is `_push_hook_failed` in engine.py. The join-commit hook's output reaches the feedback record through `JoinResult.hook_output`, section 18, test ::test_a_failing_repo_hook_on_the_join_commit_routes_the_run_back_to_implement)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_repo_hooks_route.py::test_a_failing_repo_hook_on_the_join_commit_routes_the_run_back_to_implement` passes
- **Test:** factory/engine/tests/engine/test_repo_hooks_route.py::test_a_failing_repo_hook_on_the_join_commit_routes_the_run_back_to_implement

### Requirement: A repo with Java and TypeScript gets one verify test task for each language the run changed, run in parallel
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A repo with Java and TypeScript gets one verify test task for each lan
- **CRITERION:** A repo with Java and TypeScript gets one verify test task for each language the run changed, run in parallel. (test: factory/engine/tests/engine/test_verify_languages.py::test_a_repo_changed_in_two_languages_gets_one_test_task_for_each_and_the_report_gate_passes, ::test_only_the_language_the_run_changed_gets_a_test_task; factory/engine/tests/toolchains/test_toolchains.py::test_a_java_and_typescript_repo_gets_one_test_task_per_language_with_no_dependencies, ::test_only_the_languages_with_changed_files_get_a_test_task. The shipped feature verify stage uses `tasks_from: languages` (factory/engine/tests/engine/test_verify_languages.py::test_the_shipped_feature_verify_stage_builds_one_test_task_per_changed_language, which runs the shipped feature.yaml on a repo changed in TypeScript and Python). Parallel start of tasks with no `needs` is tested for any task list (engine/test_engine.py::test_tasks_with_no_needs_start_together_up_to_the_concurrency_limit))
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_verify_languages.py::test_a_repo_changed_in_two_languages_gets_one_test_task_for_each_and_the_report_gate_passes` passes
- **Test:** factory/engine/tests/engine/test_verify_languages.py::test_a_repo_changed_in_two_languages_gets_one_test_task_for_each_and_the_report_gate_passes

### Requirement: The test step of the TypeScript, Python and Go profiles, and of the Maven profile under srt with its host allo
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The test step of the TypeScript, Python and Go profiles, and of the Ma
- **CRITERION:** The test step of the TypeScript, Python and Go profiles, and of the Maven profile under srt with its host allowed, leaves a `*.junit.xml` file in the task folder, a failing test run still leaves it and exits non-zero, and the step refuses to run (exit 2, no file) without `FACTORY_TASK_DIR`. (test: factory/engine/tests/workers/test_command_adapter.py::test_the_python_test_argv_writes_a_junit_file_into_the_task_folder_under_srt, ::test_a_failing_python_test_run_exits_one_and_still_leaves_its_report, ::test_the_maven_test_argv_writes_one_merged_junit_file_into_the_task_folder, ::test_a_failing_maven_test_run_exits_nonzero_and_still_leaves_its_report, ::test_a_stale_surefire_report_from_an_earlier_run_is_not_copied, ::test_the_go_test_argv_converts_go_test_json_into_a_junit_file_in_the_task_folder_under_srt, ::test_a_failing_go_test_run_exits_one_and_names_the_failed_test_in_its_report, ::test_a_package_that_does_not_build_is_a_failed_case_not_an_empty_report, ::test_the_python_test_argv_refuses_to_run_without_a_task_folder; TypeScript: ::test_the_typescript_test_argv_writes_its_junit_file_into_the_task_folder_under_srt, which uses a stub `npm`, the real jest run being a hand check in PR #197. The Maven tests run `mvn` directly, not under srt, and need the plugins in `~/.m2`; they skip without them)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_command_adapter.py::test_the_python_test_argv_writes_a_junit_file_into_the_task_folder_under_srt` passes
- **Test:** factory/engine/tests/workers/test_command_adapter.py::test_the_python_test_argv_writes_a_junit_file_into_the_task_folder_under_srt

### Requirement: The test step of the Gradle and C profiles leaves a `*.junit.xml` file in the task folder, a failing run still
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The test step of the Gradle and C profiles leaves a `*.junit.xml` file
- **CRITERION:** The test step of the Gradle and C# profiles leaves a `*.junit.xml` file in the task folder, a failing run still leaves it, and each step refuses to run without `FACTORY_TASK_DIR` (exit 2). Unsandboxed, on Gradle 9.9.2 and dotnet 11.0.100; not verified under srt, which needs `allowLocalBinding` (see the paragraph above). (test: factory/engine/tests/workers/test_command_adapter.py::test_the_gradle_test_argv_writes_one_junit_file_into_the_task_folder, ::test_a_failing_gradle_test_run_exits_nonzero_and_still_leaves_its_report, ::test_the_gradle_test_argv_refuses_to_run_without_a_task_folder, ::test_the_dotnet_test_argv_writes_a_junit_file_into_the_task_folder, ::test_a_failing_dotnet_test_run_exits_nonzero_names_the_failed_test_and_marks_a_skip, ::test_the_dotnet_test_argv_refuses_to_run_without_a_task_folder)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_command_adapter.py::test_the_gradle_test_argv_writes_one_junit_file_into_the_task_folder` passes
- **Test:** factory/engine/tests/workers/test_command_adapter.py::test_the_gradle_test_argv_writes_one_junit_file_into_the_task_folder

### Requirement: `lint-clean` checks only the files the task changed, and a failure always says why
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A lint error in an untouched file does not fail the gate
- **CRITERION:** `lint-clean` passes a task that changed only a file no profile owns, even when another file has a lint error; it fails a task whose changed file has one, listing its file, line and rule; and a failing step whose output no parser reads still gives the feedback its raw tail. (test: factory/engine/tests/toolchains/test_toolchains.py::test_lint_clean_passes_when_only_an_untouched_file_has_a_lint_error, ::test_lint_clean_fails_on_a_changed_file_only_and_names_it_in_the_feedback, ::test_a_failing_step_whose_output_matches_no_form_gives_the_feedback_its_raw_tail, ::test_parse_findings_reads_the_default_ruff_block_form, ::test_parse_findings_reads_the_format_check_unformatted_form)
- **WHEN** a task changes `README.md` in a repo whose `old.py` has a lint error
- **THEN** the gate passes, and a changed `.py` file with an error fails it with that file in `details.findings`
- **Test:** factory/engine/tests/toolchains/test_toolchains.py::test_lint_clean_passes_when_only_an_untouched_file_has_a_lint_error, ::test_lint_clean_fails_on_a_changed_file_only_and_names_it_in_the_feedback, ::test_a_failing_step_whose_output_matches_no_form_gives_the_feedback_its_raw_tail

### Requirement: A profile's `root` folder is detected, matched and run in, and a profile with no root works as before
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A profile with a `root` folder works in that folder
- **CRITERION:** A profile whose `root` names a folder detects its stack there, matches only its own folder's changed files, runs its lint, format and test steps in that folder, and a profile with no `root` runs at the repo root as before; a `root` that is missing or leaves the repo is refused at load; a root profile with no tests in its folder gives a JUnit file with 0 cases, not a pass. (test: factory/engine/tests/toolchains/test_toolchains.py::test_a_repo_with_a_backend_and_a_web_folder_detects_each_stack_in_its_own_root, ::test_a_web_profile_owns_its_own_files_and_not_the_backends_matching_glob, ::test_a_step_runs_in_its_root_not_the_repo_root, ::test_each_steps_file_arguments_are_relative_to_its_root, ::test_a_root_folder_that_does_not_exist_is_refused_at_load, ::test_a_root_that_leaves_the_repo_is_refused_at_load, ::test_a_profile_with_no_root_detects_and_runs_at_the_repo_root_as_before, ::test_a_root_profiles_test_step_runs_in_its_folder, ::test_a_root_profile_with_no_tests_in_its_folder_gives_zero_cases_not_a_pass)
- **WHEN** a repo holds `backend/pyproject.toml` and `web/package.json`, each profile naming its root
- **THEN** both profiles detect, each owns only its folder's files, and each lint step runs with its folder as its working directory
- **Test:** factory/engine/tests/toolchains/test_toolchains.py::test_a_root_profiles_test_step_runs_in_its_folder, ::test_a_root_profile_with_no_tests_in_its_folder_gives_zero_cases_not_a_pass

### Requirement: `factory doctor` reports a missing tool before any run starts, including the tool a wrapped test step runs
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `factory doctor` reports a missing tool before any run starts, includi
- **CRITERION:** `factory doctor` reports a missing tool before any run starts, including the tool a wrapped test step runs. (test: factory/engine/tests/toolchains/test_toolchains.py::test_doctor_reports_a_missing_tool_before_any_run, ::test_doctor_is_silent_about_tools_that_are_present, ::test_doctor_checks_the_test_tool_a_wrapped_test_step_runs_not_only_its_interpreter, ::test_doctor_still_checks_every_other_step_tool_and_the_wrapper_interpreter, ::test_doctor_names_python3_for_a_root_profile_whose_test_step_is_not_python)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/toolchains/test_toolchains.py::test_doctor_reports_a_missing_tool_before_any_run` passes
- **Test:** factory/engine/tests/toolchains/test_toolchains.py::test_doctor_reports_a_missing_tool_before_any_run

## Design

# 17A. Module: language toolchains, lint and format

Part of the [phase 1 design](../roadmap-phase-1/spec.md#module-map). Build wave: 1. Contracts and acceptance criteria are in this file; shared types are in [section 18](../shared-contracts/spec.md). Terms such as run, stage, task, attempt and rework are defined in the [glossary](../roadmap-phase-1/spec.md#2-glossary).

Each language in a repo has a toolchain profile: how to detect it, and the deterministic commands to format, lint, test and build it. The engine formats each task's files once, after its worker has stopped, and gates on a clean lint, so joined code is formatted whatever the worker produced, in any supported language. Mid-attempt checkpoints never format, because a formatter would rewrite files the worker is still editing.

```yaml
# factory/languages/java.yaml   (shipped; repo overrides in .factory/config/languages/java.yaml)
name: java
detect: {any_file: [pom.xml, build.gradle, build.gradle.kts]}
files: ["**/*.java"]
practices: own:practices/java
variants:
  maven:
    when: {file: pom.xml}
    format:       [mvn, -q, spotless:apply]
    format_check: [mvn, -q, spotless:check]
    lint:         [mvn, -q, checkstyle:check]
    network:      {test: [repo.maven.apache.org]}   # hosts a step reaches under srt; Go's step also names a Mach grant (see below)
    test:         [python3, -c, "<wrapper>"]   # runs mvn -q test and merges its surefire reports; see the shipped file
    build:        [mvn, -q, -DskipTests, package]
  gradle:
    when: {any_file: [build.gradle, build.gradle.kts]}
    format:       [gradlew, spotlessApply]       # gradlew or gradlew.bat, chosen per OS
    format_check: [gradlew, spotlessCheck]
    lint:         [gradlew, checkstyleMain]
    network:      {test: [services.gradle.org, github.com, release-assets.githubusercontent.com, repo.maven.apache.org]}   # hosts for the step's own download; the Gradle step does NOT run under srt (see Gradle and C# below)
    test:         [python3, -c, "<wrapper>"]   # runs gradlew cleanTest test and copies its JUnit XML; see the shipped file
    tools:        [gradlew]                    # doctor checks the wrapper, not the python3 interpreter
    build:        [gradlew, assemble]
```

| Language | Detected by | Format | Lint | Test |
| --- | --- | --- | --- | --- |
| Java | `pom.xml`, `build.gradle` | Spotless (google-java-format) | Checkstyle or PMD | Maven: `mvn -q test`, then the surefire `TEST-*.xml` files are merged into one `test.junit.xml` in the task folder; under srt the step reaches Maven Central only, through its `network` key (see the profile format below). Gradle: `python3 -c` runs `gradlew --no-daemon cleanTest test` and copies each `build/test-results/test/TEST-*.xml` that run wrote into one `test.junit.xml` in the task folder (`JAVA_HOME` defaults to the Homebrew JDK; Gradle's home defaults to the task folder). Verified without srt on Gradle 9.9.2 and JUnit 5.10.2 on a temp project: a passing run, a failing run that keeps its report, a second run that still writes one, and a stale report that is not copied. **Under srt not verified**: the step names four hosts (`services.gradle.org`, `github.com`, `release-assets.githubusercontent.com`, `repo.maven.apache.org`), each proven needed, but Gradle's lock service needs a loopback socket that srt denies unless `allowLocalBinding` is set, which no profile key can name (owner decision) |
| TypeScript, JavaScript | `package.json` | Prettier | ESLint | `npm test` with jest-junit, which writes `test.junit.xml` into the task folder |
| Python | `pyproject.toml` | `ruff format` | `ruff check` | `pytest --junitxml`, which writes `test.junit.xml` into the task folder |
| Go | `go.mod` | `gofmt` | `golangci-lint` | `go test -json ./...`, converted to `test.junit.xml` in the task folder |
| C# | `*.csproj` | `dotnet format` | `dotnet format --verify-no-changes` | `python3 -c` runs `dotnet test --logger trx` into a fresh folder and converts each TRX result to one JUnit case in the task folder (`test.junit.xml`); a failed test is a failure, a `NotExecuted` one a skip, and a run with no result writes no file. The SDK bundles no `junit` logger (dotnet 11.0.100), so the step converts TRX. Verified without srt on dotnet 11.0.100, xunit 2.9.3 and Test SDK 17.14.1 on a temp project: a passing run, a failing run that names the test, and a build error that leaves no file; the aborted-run case (no file) uses a stand-in `dotnet` that writes an empty TRX, because the real abort needs the grant srt denies. **Under srt not verified**: the step names `api.nuget.org` and the `com.apple.trustd.agent` grant (each proven needed for a cold restore), but vstest binds a loopback listener that srt denies unless `allowLocalBinding` is set, which no profile key can name (owner decision) |

These are defaults. A repo whose build lacks a tool (such as the Spotless plugin in `pom.xml`) gets a `factory doctor` warning with the fix. The factory never edits build files outside a run.

**The test step writes a JUnit report (owner correction, 2026-11-25).** The test tool follows the project type: JUnit for a Java project, Jest for a React or TypeScript project, pytest for Python. The engine's `test-report` gate reads JUnit only (`gates.parse_junit`; `Engine._test_report_for_stage` globs `*.junit.xml` in a task's work folder), so a `test` step must leave a `*.junit.xml` file in `$FACTORY_TASK_DIR`. A command runs with no shell, so `$FACTORY_TASK_DIR` is not expanded in an argv. A step that needs the folder is a short `node -e` or `python3 -c` program that reads the variable (the adapter sets it for a `cmd` task), runs the real tool, and exits with the tool's own exit code, so a failed test still leaves its report. Without the variable the program exits 2 and writes nothing. A wrapper's argv starts with an interpreter, so each wrapped profile lists the tool it runs in a `tools` key, and `factory doctor` checks that tool before a run; a tool missing at run time exits 127 with `<tool>: command not found`, which a `cmd` task counts as a check failure (`classify_exit`), not a task error, because the wrapper's own exit code is what the adapter sees. What was run, on 2026-11-25:

| Profile | What the test step does | Run with |
| --- | --- | --- |
| TypeScript (npm) | `node -e` runs `npm test` with `--reporters=jest-junit` and `JEST_JUNIT_OUTPUT_FILE` set | jest 29 and jest-junit 16, through CommandAdapter under srt (PR #197) |
| Python (ruff) | `python3 -c` execs `pytest --junitxml=$FACTORY_TASK_DIR/test.junit.xml` | pytest 9.1.0 on a temp project, through CommandAdapter under srt: a passing run, and a failing run that exits 1 and keeps the file |
| Java (maven) | `python3 -c` runs `mvn -q test`, then merges each `TEST-*.xml` that run wrote under a `surefire-reports` folder into one `test.junit.xml` in the task folder, the file the engine waits for. Surefire's `reportsDirectory` has no `-D` property (the plugin descriptor of 3.2.5 has no user property for it, and `-DreportsDirectory=` changed nothing), so the step reads the reports itself. A report older than the run's start is not merged. A build with no report writes no file | mvn 3.10.0, surefire 3.2.5 and JUnit 5.10.2 on a temp project: a passing run, a failing run that keeps its report, and a build that fails before any test (no report copied). Under srt with `repo.maven.apache.org` allowed (2026-11-25): a passing run on a temp JUnit 5 project, through the shipped step, with no `~/.m2` and the cache under the task folder; the same step with the host denied fails on plugin resolution |
| Go | `python3 -c` runs `go test -json ./...`, echoes the text, and writes one case per test. A package that does not compile is one failed case named for the package | go 1.27.3 on a temp module, through CommandAdapter under srt: passing, failing, and a package that does not compile |

**Gradle and C# (verified without srt, 2026-11-26, owner decision `gradle-and-csharp-verified`):** Gradle 9.9.2 writes its JUnit XML to `build/test-results/test/TEST-*.xml`, and an up-to-date `test` task writes none, so the step runs `cleanTest test`. The C# step uses the bundled `trx` logger because dotnet 11.0.100 has no `junit` logger (`Could not find a test logger ... 'junit'`); adding a JUnit logger package would be a new dependency, so it was not added. Both steps are in the table above, with their real-tool tests in `factory/engine/tests/workers/test_command_adapter.py`. **Under srt, both steps need a grant the shipped profiles now name** (owner decision `local-binding-is-a-per-step-grant`, 2026-11-29; issue #255, built in PR #252). Each tool needs a loopback socket (Gradle's lock service, vstest's listener) that srt denies (`Operation not permitted`, `Permission denied`) unless `allowLocalBinding` is set. The profile's `local_binding: true` on the step writes that grant into that one task's srt settings only (`TaskSpec.network_local_binding`); no other step gets it. The Gradle step passes under srt with its hosts and the grant (measured 2026-11-29, srt 0.0.83, Gradle 9.9.2, `java.yaml`); without the grant it fails at Gradle's file-lock service. The C# step names the same grant with its NuGet host and Mach service (`csharp.yaml`). Because the grant lets that one task reach any localhost port, including the dashboard, it is recorded as a trade-off, not a free change. The earlier decision that these steps are not sandboxed (`gradle-and-csharp-sandbox-not-supported`, 2026-11-26) is superseded by it. **Maven under srt (resolved 2026-11-25, owner decision `profile-steps-whitelist-their-registries`):** the adapter points `maven.repo.local` at an empty folder in the task folder, and srt allows no network by default, so `mvn` cannot resolve its plugins from Central. The Java test step's variant names one host under `network`, `repo.maven.apache.org`, and the engine allows that host for that one step. Maven's resolver ignores the JVM proxy properties srt's agent sets, so the step also passes `mvn -s` a settings file with srt's proxy (taken from `HTTPS_PROXY`, written into the task folder at mode 0600). Measured on `srt` 0.0.83 and Maven 3.10.0: with the host allowed the shipped step resolves its plugins and surefire runs the test; with it denied the same step fails with `Could not transfer artifact ... repo.maven.apache.org`. The other steps are verified the same way and need no host: npm (jest and jest-junit installed beforehand) and pytest pass with none. **Go under srt (verified 2026-11-25, owner decision `go-test-step-gets-the-trustd-grant`):** Go's module download is refused by TLS trust under srt (`x509: OSStatus -26276`) unless the step also names the `com.apple.trustd.agent` Mach service. The Go test step's variant names `network: {test: {allow: [proxy.golang.org], mach: [com.apple.trustd.agent]}}`. Measured on `go` 1.27.3 and `srt` 0.0.83 with a temp module requiring go-cmp: `ok  	probe	0.957s`, exit 0, through the factory's own settings builder; with `proxy.golang.org` removed the download is refused (`host is not on the allow list`); with the grant removed the proxy host alone fails with `x509: OSStatus -26276`. `sum.golang.org`, `storage.googleapis.com` and `github.com` were each removed in turn and the test still passed, so none is listed. The Mach service is named once, for this step; no other step gets it. **Still unverified under srt: Gradle and C#** (see the paragraph above: both need srt's `allowLocalBinding`). **Owner decision, 2026-11-26 (`gradle-and-csharp-sandbox-not-supported`):** Gradle and C# test steps are supported only outside the sandbox. Under srt, Gradle's native library (`libnative-platform.dylib`) fails to load and C#'s test host is also blocked; no srt rule was isolated, so the sandboxed run is not supported.

**The Maven step's failure cases.** Without `HTTPS_PROXY` (outside srt) the step passes no `-s` and writes no file. With `HTTPS_PROXY` set, the step writes the proxy settings file at mode 0600 into the task folder and removes it when `mvn` ends, on success, failure or a missing binary (exit 127); a test checks both the success and the failure path. A `HTTPS_PROXY` with no host or no numeric port exits 2 with `HTTPS_PROXY must be a URL with a host and a port` before `mvn` runs (tested for three malformed values). When srt itself is missing, the command never starts: `sandbox.srt_missing` is raised before the step runs (module 9).

**The `root` key (profile format; owner decision 2026-12-03; built, `root-profile-test-step-runs-in-its-folder`).** A repo's profile may name `root: <folder>`, such as `root: web`, for a stack whose manifest sits in a subfolder. Detection looks for the `detect` files in that folder; a changed file matches the profile's `files` globs under that folder; and each step runs with that folder as its working directory. A profile with no `root` detects at the repo root and runs there. Two profiles of one language can each name a root, and each needs its own `name` (for example `typescript-web` and `typescript-admin`): a repo profile replaces a shipped profile or another repo profile with the same `name`, and the verify task is called `test-<name>`. A `root` that is missing, absolute or contains `..` is refused at load with `config.invalid`. A step's file arguments are repo paths made relative to the root, so `web/app.ts` reaches a `web` profile's tool as `app.ts`. The test step of a `root` profile is wrapped in a `python3 -c` that changes into the root and then runs the profile's own command, so the `cmd` task carries no new field (`TaskSpec` is unchanged). A root with no tests writes a JUnit file with 0 cases, and the verify stage then blocks with `gate.no_test_results`; it does not pass. The wrapper needs `python3` on PATH. Without it the wrapped test step exits 127, which the shell reports as `command not found` (measured 2026-12-04: with `python3` removed from PATH, the adapter's log reads `python3: command not found`, and `classify_exit` gives `check_failed`). A `cmd` task counts that exit as a check failure (`classify_exit`), not a stop for a person. `factory doctor` names `python3` for every `root` profile that has a test step, whatever its own test command is (`toolchain:<name>:python3`), so a missing `python3` is reported before the run. Before this key, detection looked only at the repo root and every step ran in the worktree, so a repo with `web/package.json` and `backend/pyproject.toml` detected no language and its run blocked at verify with `gate.no_test_results` (checked on 2026-12-02 on three layouts). The key covers one repo with several stacks. A feature that spans several repos, and a repo that holds its stacks as git submodules (a task's worktree leaves a submodule folder empty), are not covered.

**The `network` key (profile format).** A variant may name the hosts its steps reach under srt: `network: {<step>: [host, ...]}`, where each step is one of `format`, `format_check`, `lint`, `test` or `build`. Each host is a plain lowercase hostname with a dot: no scheme, path, port, wildcard, IP address or empty string. A step may instead be a mapping, `{allow: [host, ...], mach: [service, ...]}`; `mach` takes only `com.apple.trustd.agent` (the Mach service Go's TLS trust needs under srt), and any other service is refused. The loader refuses any other value with `config.invalid`, and so refuses a step name it does not know. A step with no key gets no host and no grant. The grant reaches only that step's srt settings (`allowMachLookup`), as its hosts do; on Linux the key does nothing. A host named for one step is not given to another step or to any other task, and the factory home and the credential folders stay denied (tests: `factory/engine/tests/toolchains/test_step_network.py`).

**The `network` key on a workflow `cmd` task (2026-11-29, issue 249).** A repo's own `cmd` task, such as the `check` task of `verify` that runs `scripts/check`, is not a profile step, so it could not name hosts. A workflow task may now carry `network: {allow: [host, ...], mach: [service, ...]}`, checked by the same loader as a profile step (`toolchains._network`): the same plain-hostname rule, the same one allowed Mach service, `config.invalid` for anything else. A skill task refuses the key, because a worker's Bash runs under Claude's sandbox, which has no network key (module 9). The allowance reaches only that task's srt settings. A task with no key gets none.

**Traps for a command that runs a repo's own script.** The first four rows are the sandbox. The fifth is not, but it looks the same from outside: the run blocks at `verify` either way. Each was measured on 2026-11-29 with `srt` 0.0.83 and uv 0.13.5, on `scripts/check` of `plaktoz/test-adapters`. The task needs only what its row names. Add a row when a new repo finds a new trap.

| Symptom in `worker.log` | Cause | Minimal fix | Where it lives |
| --- | --- | --- | --- |
| `Could not acquire lock ... Operation not permitted ... ~/.cache/uv` | uv writes under the home folder, which srt denies | `UV_CACHE_DIR`, `UV_TOOL_DIR`, `UV_PYTHON_INSTALL_DIR`, `UV_TOOL_BIN_DIR` under the task folder | `cache_env` (every task gets it) |
| `Failed to fetch https://pypi.org/simple/...` and `tunnel error` | srt blocks hosts that are not allowed | `network.allow: [pypi.org, files.pythonhosted.org]` | the task's `network` key |
| `SSLCertVerificationError('OSStatus -26276')` from pip | the macOS trust store is read through `trustd`, which srt blocks | `network.mach: [com.apple.trustd.agent]` | the task's `network` key |
| `mktemp: mkdtemp failed on /var/folders/... Operation not permitted` | bare `mktemp -d` ignores `$TMPDIR` under srt, and the sandbox writes only to the worktree, the task folder and `/tmp/claude` | `mktemp -d "${TMPDIR:-/tmp}/name.XXXXXX"` | the repo's script |
| The script's own log ends with `all checks passed`, but the attempt ends `failed` and the run blocks with "verify needs a person" | Not a sandbox trap. A `cmd` task counts as done only when it exits 0 **and** leaves its `out` file in `$FACTORY_TASK_DIR` (`engine.py` `_record_result`); `check.log` was never written | The script writes its output to `$FACTORY_TASK_DIR/<out>` | the repo's script |

**Sandbox audit of the shipped profile steps (2026-11-29, `srt` 0.0.83, `scripts/sandbox-probe.py`).** Each step was run under srt with the factory's own settings, on a small project with real dependencies where the step needs them. "Passes" means exit 0 with nothing blocked. The grants below are the least that passed.

| Profile | Step | Needs under srt | Result |
| --- | --- | --- | --- |
| python | `format_check`, `lint` (ruff) | nothing | Pass with no grants |
| python | `build` and `check` in `test-adapters` | `pypi.org`, `files.pythonhosted.org`, `trustd` (the `check` task, see above) | Pass |
| go | `build`, `format_check` (gofmt) | nothing | Pass with no grants |
| go | `test` with a real dependency | `proxy.golang.org` **and** `com.apple.trustd.agent` | Pass. The proxy alone fails with `x509: OSStatus -26276`. The step's shipped grants are the ones measured. |
| java | `test`, the shipped step | `repo.maven.apache.org` (its proxy settings file carries srt's credentials) | Pass |
| java | `build` (`mvn package`) | `repo.maven.apache.org`, with the same proxy settings file as the test step | Pass, as shipped since 2026-11-29: the step runs through a small Python wrapper that writes the file with srt's proxy username and password and removes it afterwards. Without the host it fails `Could not transfer artifact`. |
| csharp | `build` (`dotnet build`) | `api.nuget.org`, `com.apple.trustd.agent`, and NuGet's folders under the task folder (`NUGET_PACKAGES`, `NUGET_HTTP_CACHE_PATH`) | Pass, as shipped since 2026-11-29: the step runs through a wrapper that sets the two folders, as the `test` step does. With no grants it fails. `DOTNET_CLI_HOME` was not needed. |
| typescript | `format_check`, `lint` (prettier, eslint) | nothing, once dependencies are installed | Pass. On a clean checkout `npx --no-install` tries the registry and fails with 403, but that is the install step's need (`registry.npmjs.org`), not the check's. |
| typescript | `build` (`npm run build`) | nothing | Pass with no grants |
| gradle | `test` | its four hosts **and** `local_binding: true` (owner decision, issue 255); **plus `plugins.gradle.org` when the project declares a plugin from the portal** | Re-measured 2026-11-29 (Gradle 9.9.2, JUnit 5; `test.junit.xml` written). With the four hosts and `local_binding`, a plain project passes; a project that declares `com.diffplug.spotless` fails `Plugin ... was not found` until `plugins.gradle.org` is added. Without `local_binding` it fails `SocketException: Operation not permitted`. The shipped `test` step names the four hosts only, so a project with a portal plugin needs a repo-level override. srt has no narrower form of the grant on macOS: it allows any local port. |
| gradle | `format`, `format_check`, `lint`, `build` (spotless, checkstyle, assemble) | the same grant as the test step | Pass with it (exit 0, JDK 21, Spotless 7.0.2, checkstyle 10.18.2). Without it they fail `SocketException: Operation not permitted`, so all of Gradle needs the grant, not only `test`. Measured with a project that declares those plugins. The shipped profile names the grant on all four (issue 255), and since issue #354 `run_step` passes it to srt (before, it was dropped, so the engine's format step and the `lint-clean` gate ran without it; test: `test_a_gradle_step_with_local_binding_gets_allow_local_binding_through_run_step`). Re-measured 2026-12-20 (Gradle 8.10.2, Spotless 6.25.0, JDK 21, `scripts/sandbox-probe.py`): without `local_binding`, `spotlessApply` fails `SocketException: Operation not permitted` at `TcpIncomingConnector.accept`; with it, it next fails `Could not GET 'https://plugins-artifacts.gradle.org/...'`, and with that host added it exits 0. `plugins-artifacts.gradle.org` is not in the shipped profile, and the four steps get no `JAVA_HOME` or `GRADLE_USER_HOME` (the probe set both by hand): issue #373. |

Measured result: with the four uv variables, the two hosts, the `trustd` grant and the templated `mktemp`, `scripts/check` (import boundaries, ruff, mypy, 175 tests, wheel build) exits 0 under srt. Without the `trustd` grant (the cache variables and the two hosts set), the same script gets through lint, type check and tests and fails at the build's pip step on TLS. Without the two hosts, it fails at the first `uvx` call. A grant not on this list stays refused.

**Where lint and format run (decided: engine steps, plus repo hooks at join and push)**

1. **When a worker has stopped:** at the end of an attempt, and before a restart that delivers a note, the engine runs `format` on the task's changed files, then makes the final WIP commit. Checkpoints taken while the worker runs commit as they are.
2. **At each code stage's join:** the `lint-clean` gate runs `format_check` and `lint` on the files the task changed that a profile owns, and on no other file, so a lint error in a file the run did not touch cannot fail it (issue #248). Findings route back for rework, with file, line and rule in the feedback record. `parse_findings` reads ruff's one-line form, its default block form (`RULE message`, then ` --> file:line:col`) and `format --check`'s `unformatted:` form. When a step fails and none of its output parses, the feedback's `output_tail` carries the raw tail of that output, never an empty string.
3. **In verify:** `tasks_from: languages` makes one `test` task for each detected language whose files the run changed (a file matches a profile by its `files` globs), run in parallel. A language the run did not touch gets no task (owner decision D5, 2026-11-22). Built (2026-11-25): the engine reads it, and the shipped feature verify stage uses it (owner decision 2026-11-25, `feature-verify-per-language`); the wiring is under "Verify wiring" below the acceptance criteria.
4. **The repo's own git hooks** (pre-commit, husky, lefthook) run on each task commit at join and before push. A failing hook is a gate failure. WIP checkpoint commits skip hooks, so a slow hook never blocks a checkpoint.
5. **For people committing by hand:** `factory hooks install` (optional, off by default) writes a local git hook that runs `factory lint --staged`, so they get the same rules. Nothing is committed to the repo for this.

Every formatter and lint step runs under `srt`, with the same read and write rules as a `cmd` task (module 9), so a formatter cannot write outside the worktree or read the factory home (owner answer, 2026-11-22; a step adds about 0.4 s). The test steps are the exception to this paragraph only in scope: a test step is a `cmd` task when the engine runs it as a verify task, so it runs under srt like any `cmd` task (the wrapper is the argv). The Maven test step runs under srt with its one whitelisted host (see the Maven paragraph above), so no profile step is an exception to the srt rule.

**Rules for repo hooks**

- **Task branches are never pushed.** Checkpoint commits that skipped hooks stay local. Only the run branch, built from join commits that passed the hooks, is pushed.
- **A hook that edits files** (an auto-formatting pre-commit hook, for example) aborts the commit. The engine stages the hook's changes and retries the commit once; a second failure is rework.
- **Hook timeout.** Not built: no code reads `hook_timeout_minutes` (checked by grep 2026-11-24), so a hook that hangs is not ended by the engine. The planned rule: hooks get `hook_timeout_minutes` (default 10), and a timeout is reported as a hook failure, not a hang.
- **Hook tools are checked early.** `factory doctor` runs the repo's hooks once in dry-run mode where the framework supports it, so a hook needing a tool that isn't installed is found before a run, not at its join.
- **What counts as a failure.** A hook failure is rework: the hook's output goes into the feedback record for the stage that produced the commit. A hook that fails for reasons outside the change (network, missing tool) is reported as an infrastructure error and retried with backoff, then blocked.

In a repo with several languages, each changed file is matched to a profile by its `files` globs, and each profile's commands run for its own files. `mvn`, `gradlew` and `dotnet` format the whole project, so they run once with no file arguments.

**Module contract: 17A Language toolchains**

- **Depends on:** 3: `load_config`.
- **Writes:** nothing itself; its commands change files in the worktree, and 6B commits them.
- **CLI it backs:** `lint [--staged] [--fix]`, `hooks install`, `hooks remove`, toolchain checks in `doctor`.

```python
# toolchains.py
def detect(worktree: Path, cfg: Config) -> list[Toolchain]          # profiles that apply, variant chosen
def run_step(tc: Toolchain, step: Literal["format", "format_check", "lint", "test", "build"],
             worktree: Path, *, files: list[str] | None = None, log: Path) -> StepResult
def check_lint_clean(spec: GateSpec, ctx: GateContext) -> GateResult   # used by 8
def language_tasks(worktree: Path, cfg: Config, step: str, changed: list[str]) -> list[TaskSpec]   # for tasks_from: languages
def format_changed_files(worktree: Path, cfg: Config, changed: list[str], *, log_dir: Path) -> list[StepResult]   # step 1 below
def parse_findings(tc: Toolchain, output: str) -> list[Finding]        # file, line, rule, message
```

- **Run and test:** `pytest factory/engine/tests/toolchains` with fixture repos for each shipped language and stub tools; `factory lint --json`.
- **Errors:** a missing tool or build plugin fails fast before the stage, with a hint. A `root` profile's test step needs `python3` for its wrapper; doctor checks it too (see the `root` key). A formatter that exits non-zero is a task error. Lint findings are rework.

Acceptance criteria:


**Verify wiring: built (2026-11-25, item 58).** A stage with `tasks_from: languages` builds its tasks as follows. (1) `Engine._specs` takes the run and resolves the `languages` source (`_language_specs`); `tasks_from` still reads a JSON artifact for any other name. (2) The changed files are the run branch's diff against its base (`gitops.changed_files` of the run worktree, base from `gitops.base_ref`), not the implement branches: the implement join deletes each task's branch (`cleanup_after_join`), so those branches are gone when verify starts. (3) The list is decided once, when the stage first starts, and written to `languages.json` in the run folder; later ticks read that file, so a change made between ticks cannot change the stage's tasks. A rework or goto that resets the stage deletes the file and does not write it again, so the next verify decides from the reworked branch and writes a new `verify_languages` event (`_reset_tasks`, issue #352; test: `test_a_rework_decides_the_language_tasks_again_from_the_reworked_branch`). The file holds every `TaskSpec` field (`_spec_to_doc` is `dataclasses.asdict`; test: `test_a_frozen_task_spec_rebuilds_equal_to_the_original_on_every_field`). If git cannot read the diff, the error is raised before anything is written, so no list is frozen and the next tick tries again. (4) Each task is `toolchains.language_tasks`, with `out: test.junit.xml`, the file its test step writes. A changed file no test task covers is written to a `verify_languages` event with its name, so nothing is skipped silently; a build file (`pom.xml`, `package.json`) counts as covered by the language it configures (`toolchains.uncovered_files`). (5) A run with no test task has 0 test cases, so the T1 block (`gate.no_test_results`) still fires. (6) The Maven test step merges its surefire reports into one `test.junit.xml`, because the engine waits for that name; before, it copied each report under a longer name, so a Java task never finished. A `languages` stage takes no static tasks (refused at load).

Owner decision, 2026-11-25 (`feature-verify-per-language`): the shipped feature verify stage no longer runs `scripts/check`. It is `needs: [implement]`, `tasks_from: languages`, `gate: [{schema: test-report}]`, `on_fail: {goto: implement, max: 2}` (`factory/workflows/feature.yaml`), so a feature run is verified by the per-language test tasks. The owner chose this over keeping `scripts/check` and over running both. The stage list stays four stages. Chore and bug-fix keep `scripts/check`. A repo with no detected profile gets no test task and blocks on `gate.no_test_results` (T1), so a repo whose only check is `scripts/check` needs a profile before its feature runs can pass verify.


## Decisions

A row changes only through a new `proposed` ADR in `docs/adr/`. To read a folded ADR in full, see `docs/adr/README.md`; the Id cell is the file name without `.md`.

| Rule | Why | Not chosen | Id |
| --- | --- | --- | --- |
| After a skill task's worker stops with an artifact, the engine formats the task's changed files with each matching profile, then makes the final commit. A formatter that exits non-zero fails the attempt as a worker crash and the unformatted files are not committed. A missing formatter is `binary_missing`, a stop for a person. A `cmd` task is not formatted. | Both specs already promised it, and without it each style problem cost a worker round trip through the lint gate. | Leave formatting to the lint gate and the worker's rework (specs reworded, nothing built). | 2026-11-22-owner-calls D8 build-format-step |
| Verify makes a test task only for a language whose files the run changed. | A run that changed Python should not need the Java tools or wait for the Java tests. The owner took the faster option and accepted that a cross-language break can pass verify. | A test task for every language the repo has, whatever changed (safer, slower, and a missing tool for an unrelated language blocks the run). | 2026-11-22-owner-calls D5 changed-only |
| Every formatter and lint step runs under `srt`, like a `cmd` task and a gate command. A formatter that writes outside its worktree is refused. | The factory's rule is that every command it runs goes through the sandbox (module 9), and the formatter runs repo-controlled tool configs. `srt` adds about 0.39 s per call, measured on 2026-11-22 (median of 7; a plain call is 0.006 s). | Keep formatters and lint unsandboxed with a written exception (a second rule, and repo configs run with the engine's HOME). Sandbox only the format step (splits one risk into two rules). | 2026-11-22-formatter-runs-under-srt (owner answer 2026-11-22) |
| A language profile may name a `root` folder. Detection, `files` matching and every step then work inside that folder. A test step runs through a `python3 -c` wrapper that changes into the folder and then runs the profile's own command, so `python3` must be on PATH, and `factory doctor` checks it. A profile with no `root` detects and runs at the repo root, as before. | Detection looks only at the repo root, so a repo with `web/package.json` and `backend/pyproject.toml` found no language and its run blocked at verify (run on 2026-12-02). A repo override cannot fix it: its `detect` and its commands still use the root. The key guesses nothing. A `cmd` task has no folder field, so the wrapper carries the folder in the argv; measured on 2026-12-04, a missing `python3` exits 127 with `python3: command not found`, a check failure. | Detect one folder down automatically (it can misread a manifest in `node_modules/` or an example folder, and cannot tell two stacks of one language apart). Document a workaround and change nothing (the common full-stack layout needs extra files and a helper program per command). A `TaskSpec` folder field in place of the wrapper (no `python3` need for a root test step, but `TaskSpec` is a section 18 shared contract that every adapter reads). | 2026-12-02-detect-languages-in-subfolders (owner decision 2026-12-03, option 1); 2026-12-04-root-profile-test-step-wrapper (owner decision 2026-12-04, option 2) |
