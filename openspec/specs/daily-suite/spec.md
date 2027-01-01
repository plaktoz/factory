# daily-suite Specification

## Purpose
The daily full-suite check. It runs the engine and launcher test suites on `origin/main` in a throwaway worktree and sends one Telegram message a run: `ok` or the failure. A pull request runs the fast checks; this check finds a break in a file nobody touched the next morning, not weeks later. It is a tool of this repo (`.claude/skills/daily-suite/`), not part of the kit that `factory init` copies, so no phase-1 module depends on it. The skill's own steps are in `.claude/skills/daily-suite/SKILL.md`; this file is the contract those steps keep.

## Requirements

### Requirement: A run tests `origin/main` in a throwaway worktree and never writes outside `~/.factory/daily-suite/`
The check SHALL fetch `origin/main` (or the ref in `SUITE_REF`), add a detached worktree of it in a temporary folder, run the engine and launcher suites there, and remove the worktree when it ends. It never edits, commits or pushes. It writes only under `SUITE_OUT` (default `~/.factory/daily-suite/`).

#### Scenario: a checkout with edits cannot change the result
- **CRITERION:** The suites run from the worktree's code, using the main checkout's virtual environments with `PYTHONPATH` pointed at the worktree. (test: .claude/skills/daily-suite/test_run.py::test_the_suites_run_from_the_worktrees_code_not_an_edit_in_the_main_checkout, commit d9457cc; also checked live 2026-12-15, a run on `origin/main` `5e0d1a6` passed with the engine at 1642 passed, the launcher at 269 and the quarantined test at 1)
- **WHEN** `run.sh run` is started
- **THEN** the log's first line names `origin/main` and the short commit, and the temporary worktree is gone when the script exits
- **Test:** .claude/skills/daily-suite/test_run.py::test_the_suites_run_from_the_worktrees_code_not_an_edit_in_the_main_checkout, which swaps stub suites in for the real ones

### Requirement: The engine suite runs without the quarantine list, then the quarantined tests run alone
The engine suite SHALL run with `-n 6` and `-m "not flaky_under_load"`. The launcher suite SHALL run on one core. The tests in `tests/flaky_under_load.txt` SHALL then run alone with `-n 0`. A failure in that last run is a real break and fails the check. Exit code 5 (no test selected) is not a failure, because the list may be empty. A line in a list file that names no test fails the suite's collection, so a rename cannot leave a stale entry.

#### Scenario: a test that fails only under load does not fail the check
- **CRITERION:** A test in `flaky_under_load.txt` that fails in the parallel run does not fail the check, and fails it if it fails alone. (not ticked: whether the quarantine removes false alarms is not shown, and needs about a week of daily runs; `docs/tasks.md` item, Lane G)
- **WHEN** the daily run has run for a week
- **THEN** the log shows each day's quarantined run, and no day failed on a test that passes alone
- **Test:** none, because it needs a week of scheduled runs

### Requirement: Every run sends one Telegram message, `ok` or the failure, so a day with no message means it did not run
On a pass the check SHALL write `last-ok` (`ok origin/main <sha> in <n>m`) and call `~/.claude/channels/telegram/notify.sh` once with `daily-suite: ok origin/main <sha> in <n>m` (decision `2026-12-15-winston-wolf-silence` D1).

#### Scenario: a green run sends one ok message
- **CRITERION:** A green run calls the notifier once with `daily-suite: ok origin/main <sha> in <n>m`. (test: factory/launcher/tests/test_daily_suite.py::test_a_green_run_sends_one_ok_message, ::test_a_failing_run_sends_one_failure_message_and_no_ok)
- **WHEN** both suites pass
- **THEN** one message names the commit and the minutes, and `last-ok` holds the same line
- **Test:** factory/launcher/tests/test_daily_suite.py::test_a_green_run_sends_one_ok_message

### Requirement: A failed run sends one failure message and exits 1
On a failure the check SHALL call `~/.claude/channels/telegram/notify.sh` once with the commit, the failing suites, the minutes taken, up to five `FAILED` or `ERROR` lines and the log path, and exit 1. A failed fetch or worktree is reported the same way.

#### Scenario: a bad ref is reported, not ignored
- **CRITERION:** A ref that does not exist stops the run with `daily-suite: could not make a worktree`. (test: .claude/skills/daily-suite/test_run.py::test_a_ref_that_does_not_exist_exits_non_zero_and_says_it_could_not_make_a_worktree, ::test_a_bad_ref_leaves_no_worktree_behind, commit d9457cc)
- **WHEN** `SUITE_REF=nonexistent bash run.sh run` runs
- **THEN** the message is printed and no worktree is left behind
- **Test:** .claude/skills/daily-suite/test_run.py::test_a_ref_that_does_not_exist_exits_non_zero_and_says_it_could_not_make_a_worktree

### Requirement: A missing notifier is not an error, and a failed fetch names its reason
A missing `notify.sh` SHALL NOT be an error: the message goes to standard error only (no scenario: not tested). A failed fetch's message SHALL carry git's first error line, so the reason is not only in the log.

#### Scenario: a failed fetch is named in the message
- **CRITERION:** A fetch that fails sends one message `daily-suite: fetch of origin/main failed: <git's first error line>`, exits 1 and runs no suite. (test: .claude/skills/daily-suite/test_run.py::test_a_fetch_that_fails_is_named_in_the_message_with_git_s_reason_and_in_the_log, commit d9457cc)
- **WHEN** `git fetch origin main` fails (no network, a bad remote)
- **THEN** the message, standard error and the log each carry the reason
- **Test:** .claude/skills/daily-suite/test_run.py::test_a_fetch_that_fails_is_named_in_the_message_with_git_s_reason_and_in_the_log

### Requirement: A fetch that fails is tried three times before the run reports it
launchd runs a job missed during sleep when the Mac wakes, before the network is up (#511). `run` SHALL try `git fetch origin main` up to three times, waiting `FETCH_WAIT` seconds (default 30) between tries, and report a failed fetch only after the third.

#### Scenario: a fetch that fails once does not lose the day
- **CRITERION:** A first fetch that fails and a second that works let the run go on and send its one `ok` message. (test: .claude/skills/daily-suite/test_run.py::test_a_fetch_that_fails_once_is_tried_again_and_the_run_goes_on, commit 0c28429)
- **WHEN** the first `git fetch` fails with `Could not resolve host`
- **THEN** the run fetches again and tests `origin/main`
- **Test:** .claude/skills/daily-suite/test_run.py::test_a_fetch_that_fails_once_is_tried_again_and_the_run_goes_on

#### Scenario: a fetch that fails every try sends one message
- **CRITERION:** Three failed fetches send one `fetch of origin/main failed` message, after the third try. (test: .claude/skills/daily-suite/test_run.py::test_a_fetch_that_fails_every_try_sends_one_message_after_the_last_try, commit 0c28429)
- **WHEN** every `git fetch` fails
- **THEN** git is asked three times, and one message carries the last reason
- **Test:** .claude/skills/daily-suite/test_run.py::test_a_fetch_that_fails_every_try_sends_one_message_after_the_last_try

### Requirement: One run at a time, and a second start exits 0 and says it is already running
A run SHALL make the folder `<out>/lock` first and write its process id into `<out>/lock/pid`. If the folder exists and that process is alive, the run prints `daily-suite is already running` and exits 0.

#### Scenario: a second start while a run is alive exits 0
- **CRITERION:** A lock whose process is alive is respected. (test: factory/launcher/tests/test_daily_suite.py::test_a_lock_held_by_a_live_process_exits_0_and_says_it_is_already_running, ::test_a_run_writes_its_own_pid_into_the_lock_while_it_runs)
- **WHEN** `<out>/lock` exists and its process is alive
- **THEN** the lock holds the run's process id in `<out>/lock/pid`, and the start exits 0 with `daily-suite is already running`
- **Test:** factory/launcher/tests/test_daily_suite.py::test_a_lock_held_by_a_live_process_exits_0_and_says_it_is_already_running

### Requirement: A lock whose process is gone is cleared, so a killed run does not stop later ones
If the process is gone or there is no `pid` file, the run SHALL clear the folder and go ahead. The folder SHALL be removed when the run ends, including on failure. A killed run (`kill -9`, a reboot mid-run) therefore no longer stops the later ones. A reused process id can make a dead run's lock look alive until that program exits; this is rare and accepted.

#### Scenario: a leftover lock stops every later run
- **CRITERION:** A lock whose process is gone is cleared and the run goes ahead. (test: factory/launcher/tests/test_daily_suite.py::test_a_lock_left_by_a_dead_process_is_cleared_and_the_run_goes_ahead, ::test_a_lock_with_no_pid_file_counts_as_dead)
- **WHEN** `<out>/lock` exists and no run is alive
- **THEN** a start that finds a lock whose process is gone clears it and runs; a lock with no `pid` file counts as dead (decision `2026-12-15-winston-wolf-silence` D2)
- **Test:** factory/launcher/tests/test_daily_suite.py::test_a_lock_left_by_a_dead_process_is_cleared_and_the_run_goes_ahead

### Requirement: The daily job is a launchd entry for 07:30, and `install` writes it without loading it
`run.sh install` SHALL write `~/Library/LaunchAgents/com.factory.daily-suite.plist` and print the `launchctl bootstrap` line, and load nothing. `run.sh remove` SHALL unload the entry and delete the file. macOS only: on Linux the entry is not written (not built).

#### Scenario: install writes the entry and loads nothing
- **CRITERION:** `run.sh install` writes an entry that runs the script from `origin/main`, prints the `launchctl bootstrap` line and calls no `launchctl`. (test: factory/launcher/tests/test_daily_suite.py::test_install_writes_an_entry_that_runs_the_script_from_origin_main)
- **WHEN** `run.sh install` runs
- **THEN** the plist is written, the `launchctl bootstrap` line is printed, and nothing is loaded
- **Test:** factory/launcher/tests/test_daily_suite.py::test_install_writes_an_entry_that_runs_the_script_from_origin_main

### Requirement: The entry runs `run.sh` as it is on `origin/main`, even when its own fetch fails
The entry SHALL run `git fetch origin main` in `SUITE_REPO` and then, whether or not that fetch worked, pipe `run.sh` as it is on `origin/main` into `bash -s run`, not the file in the main checkout (decision D3). A failed fetch still reaches `run.sh`, which fetches again and sends the failure (#444).

#### Scenario: the scheduled job reports its own failed fetch
- **CRITERION:** When the entry's own fetch fails, the job still runs `run.sh` from the last fetched `origin/main`, which sends one `fetch of origin/main failed` message. (test: .claude/skills/daily-suite/test_run.py::test_the_scheduled_job_still_sends_a_message_when_its_own_fetch_fails)
- **WHEN** the plist's command runs and `git fetch origin main` fails
- **THEN** one message names the failed fetch, instead of no message
- **Test:** .claude/skills/daily-suite/test_run.py::test_the_scheduled_job_still_sends_a_message_when_its_own_fetch_fails

#### Scenario: the scheduled job reports that it has no script to run
- **CRITERION:** When the entry's fetch fails and there is no local `origin/main` (a first install), the job sends one `daily-suite: no origin/main copy of run.sh to run` message, exits non-zero, and does not run the checkout's copy (D3). (test: .claude/skills/daily-suite/test_run.py::test_the_scheduled_job_sends_a_message_when_no_origin_main_copy_of_the_script_exists)
- **WHEN** the plist's command runs, the fetch fails, and `git show origin/main:.claude/skills/daily-suite/run.sh` finds nothing
- **THEN** one message says so, instead of `bash -s run` running empty input and exiting 0 with no message
- **Test:** .claude/skills/daily-suite/test_run.py::test_the_scheduled_job_sends_a_message_when_no_origin_main_copy_of_the_script_exists

#### Scenario: the entry runs the script from origin/main
- **CRITERION:** The entry's command runs the `origin/main` copy of `run.sh`, so a branch checked out in the main folder does not change the check. (test: factory/launcher/tests/test_daily_suite.py::test_the_entrys_command_runs_the_origin_main_copy_not_the_checkout_copy, ::test_install_writes_an_entry_that_runs_the_script_from_origin_main)
- **WHEN** the checkout's `run.sh` is edited and the entry's command runs
- **THEN** the edit does not run, and one `ok` message is sent
- **Test:** factory/launcher/tests/test_daily_suite.py::test_the_entrys_command_runs_the_origin_main_copy_not_the_checkout_copy

### Requirement: The entry starts at 07:30 with a fixed environment and logs to `launchd.log`
The entry SHALL start at 07:30 with `PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin` and `SUITE_REPO=<repo>`, and log to `<out>/launchd.log`. launchd runs a job missed during sleep when the Mac wakes.

#### Scenario: the scheduled run starts under launchd
- **CRITERION:** After `launchctl kickstart gui/$(id -u)/com.factory.daily-suite`, launchd starts the job (`runs` goes from 0 to 1) and the run holds `<out>/lock`. (checked live 2026-12-15 21:29: before the kick `runs = 0` and `last exit code = (never exited)`; after it `state = running`, `runs = 1`; a second kicked run on 2026-12-15 22:34 was green on `3f49e17` in 8m, exit 0, and its `ok` message reached Telegram; the 07:30 timer itself fired on 2026-12-19 and sent a failure message, exit 1, `runs = 5`, so the schedule starts the job; that run's `git fetch` failed with `Could not resolve host: github.com`, which only `launchd.log` shows, so its message did not say the ref might be stale; its two test failures were timeouts while the laptop was off and passed alone three times; not covered by a test)
- **WHEN** the entry is loaded and `kickstart` is run
- **THEN** the job runs `run.sh run` with launchd's PATH, which is how the daily run starts
- **Test:** none, because it needs a real launchd load on the owner's machine

### Requirement: `scripts/daily-suite-clean-install.sh` brings the `factory` command up to date and keeps the old one when a step fails
The script SHALL fetch `origin/main` into the checkout (fast-forward only), build a new `~/factory-venv` beside the old one from `factory/launcher` (with `uv venv --relocatable`, because the launcher's shebang names the folder it was built in and the folder is renamed after), smoke-test it, and only then swap it in. It SHALL refuse, and change nothing, when the checkout has uncommitted changes or commits `origin/main` does not have, when `--venv`, `<venv>.new` or `<venv>.old` exists and is not a virtual environment (a folder with no `pyvenv.cfg`: `--venv "$HOME"` is refused), and for a dry run in a checkout that never fetched `origin/main`; it SHALL put a working `<venv>.old` that a killed run left back before it deletes anything (moving a half-built `<venv>` aside, never deleting it and never moving the good one onto it), and SHALL delete nothing when neither `<venv>` nor `<venv>.old` is known to work. "Works" means `bin/factory --help` exits 0 and prints `usage: factory`, run with `PYTHONDONTWRITEBYTECODE=1` (an editable install would otherwise write `.pyc` files into the checkout, also under `--dry-run`) and its whole process group killed after 20 seconds (a launcher that starts a child cannot leave it running), and the probe's group and temp file are removed if the script is interrupted, as is a `<venv>.new` this run began building (`uv` can create the folder before it writes `pyvenv.cfg`, and the next run would refuse it); and it SHALL NOT call `launchctl`. `--dry-run` SHALL print each step and change nothing. Issue #531, owner-approved 2027-01-01. The issue also named two launchd steps (take `com.factory.winston-wolf` out, write the `daily-suite` entry); both were done by hand on 2027-01-01 (PR #552), so the script does neither.

#### Scenario: the steps run in order, and a second run leaves the same state
- **CRITERION:** In a throwaway repo, `HOME` and stub `uv`, the script fast-forwards the checkout, runs `uv venv` with the old venv's Python and then `uv pip install -e <repo>/factory/launcher`, swaps the new venv in, and a second run leaves the same state. (test: factory/launcher/tests/test_clean_install.py::test_the_steps_run_in_order_and_a_second_run_leaves_the_same_state; factory/launcher/tests/test_clean_install.py::test_folders_a_killed_run_left_behind_do_not_stop_the_next_run; factory/launcher/tests/test_clean_install.py::test_the_first_install_with_no_old_venv_works, factory/launcher/tests/test_clean_install.py::test_a_run_killed_mid_swap_is_put_back_before_anything_is_deleted, factory/launcher/tests/test_clean_install.py::test_a_half_built_venv_next_to_a_good_old_one_is_moved_aside_and_the_good_one_restored, factory/launcher/tests/test_clean_install.py::test_a_venv_that_does_not_work_beside_an_old_one_is_not_guessed_at, factory/launcher/tests/test_clean_install.py::test_a_launcher_that_prints_usage_and_exits_nonzero_is_not_a_working_venv, factory/launcher/tests/test_clean_install.py::test_a_launcher_that_hangs_does_not_stop_the_repair_and_leaves_no_child_running, factory/launcher/tests/test_clean_install.py::test_an_interrupted_probe_leaves_no_temp_file_and_no_child_behind, factory/launcher/tests/test_clean_install.py::test_a_ctrl_c_during_the_build_removes_the_half_made_new_folder, factory/launcher/tests/test_clean_install.py::test_a_timeout_that_is_not_a_positive_whole_number_means_twenty_seconds_and_does_not_kill_a_healthy_command)
- **WHEN** the script runs twice
- **THEN** the venv is the new one and no `.new` or `.old` folder is left
- **Test:** factory/launcher/tests/test_clean_install.py::test_the_steps_run_in_order_and_a_second_run_leaves_the_same_state, factory/launcher/tests/test_clean_install.py::test_folders_a_killed_run_left_behind_do_not_stop_the_next_run, factory/launcher/tests/test_clean_install.py::test_the_first_install_with_no_old_venv_works, factory/launcher/tests/test_clean_install.py::test_a_run_killed_mid_swap_is_put_back_before_anything_is_deleted, factory/launcher/tests/test_clean_install.py::test_a_half_built_venv_next_to_a_good_old_one_is_moved_aside_and_the_good_one_restored, factory/launcher/tests/test_clean_install.py::test_a_venv_that_does_not_work_beside_an_old_one_is_not_guessed_at, factory/launcher/tests/test_clean_install.py::test_a_launcher_that_prints_usage_and_exits_nonzero_is_not_a_working_venv, factory/launcher/tests/test_clean_install.py::test_a_launcher_that_hangs_does_not_stop_the_repair_and_leaves_no_child_running, factory/launcher/tests/test_clean_install.py::test_an_interrupted_probe_leaves_no_temp_file_and_no_child_behind, factory/launcher/tests/test_clean_install.py::test_a_ctrl_c_during_the_build_removes_the_half_made_new_folder, factory/launcher/tests/test_clean_install.py::test_a_timeout_that_is_not_a_positive_whole_number_means_twenty_seconds_and_does_not_kill_a_healthy_command

#### Scenario: a dirty checkout, or one with an unpushed commit, stops before any change
- **CRITERION:** A checkout with uncommitted changes, and one with a commit `origin/main` does not have, each stop at the download step with exit 1 and change no venv and call nothing. (test: factory/launcher/tests/test_clean_install.py::test_a_dirty_checkout_stops_at_the_download_step_and_changes_nothing; factory/launcher/tests/test_clean_install.py::test_a_commit_origin_does_not_have_stops_at_the_download_step_and_changes_nothing, factory/launcher/tests/test_clean_install.py::test_a_folder_that_is_not_a_venv_is_refused_and_left_alone, factory/launcher/tests/test_clean_install.py::test_a_dry_run_in_a_checkout_that_never_fetched_origin_main_says_so_and_does_not_list_a_build)
- **WHEN** the checkout is dirty or ahead of `origin/main`
- **THEN** the script exits 1 and the old venv is untouched
- **Test:** factory/launcher/tests/test_clean_install.py::test_a_dirty_checkout_stops_at_the_download_step_and_changes_nothing, factory/launcher/tests/test_clean_install.py::test_a_commit_origin_does_not_have_stops_at_the_download_step_and_changes_nothing, factory/launcher/tests/test_clean_install.py::test_a_folder_that_is_not_a_venv_is_refused_and_left_alone, factory/launcher/tests/test_clean_install.py::test_a_dry_run_in_a_checkout_that_never_fetched_origin_main_says_so_and_does_not_list_a_build

#### Scenario: a failed build or smoke test keeps the old venv
- **CRITERION:** A failing `uv venv`, a failing `uv pip install`, a failing import, a failing `factory --help` and a `--help` that does not print `usage: factory` each leave the old venv in place and exit 1, and an editable target that is not `--repo` does the same. (test: factory/launcher/tests/test_clean_install.py::test_a_failing_build_or_smoke_test_leaves_the_old_venv_and_exits_1; factory/launcher/tests/test_clean_install.py::test_an_editable_target_that_is_not_the_repo_fails_the_smoke_test_and_keeps_the_old_venv; factory/launcher/tests/test_clean_install.py::test_the_new_venvs_editable_targets_are_the_repo_path, factory/launcher/tests/test_clean_install.py::test_the_new_venv_is_built_relocatable_because_it_is_renamed_after_the_build, factory/launcher/tests/test_clean_install.py::test_the_command_still_runs_after_a_real_venv_is_renamed_into_place, factory/launcher/tests/test_clean_install.py::test_the_probe_writes_nothing_and_a_dry_run_stays_read_only_even_with_an_old_venv_beside, factory/launcher/tests/test_clean_install.py::test_an_editable_target_that_only_starts_with_the_repo_path_is_not_accepted)
- **WHEN** a build or smoke-test step fails
- **THEN** the script exits 1 and the old venv is in place
- **Test:** factory/launcher/tests/test_clean_install.py::test_a_failing_build_or_smoke_test_leaves_the_old_venv_and_exits_1, factory/launcher/tests/test_clean_install.py::test_an_editable_target_that_is_not_the_repo_fails_the_smoke_test_and_keeps_the_old_venv, factory/launcher/tests/test_clean_install.py::test_the_new_venvs_editable_targets_are_the_repo_path, factory/launcher/tests/test_clean_install.py::test_the_new_venv_is_built_relocatable_because_it_is_renamed_after_the_build, factory/launcher/tests/test_clean_install.py::test_the_command_still_runs_after_a_real_venv_is_renamed_into_place, factory/launcher/tests/test_clean_install.py::test_the_probe_writes_nothing_and_a_dry_run_stays_read_only_even_with_an_old_venv_beside, factory/launcher/tests/test_clean_install.py::test_an_editable_target_that_only_starts_with_the_repo_path_is_not_accepted

#### Scenario: `--dry-run` changes nothing, and the script never calls `launchctl`
- **CRITERION:** `--dry-run` prints each step and writes nothing, and a normal run calls `launchctl` never; a bad flag is a usage error with exit 2. (test: factory/launcher/tests/test_clean_install.py::test_dry_run_writes_nothing_and_calls_no_launchctl; factory/launcher/tests/test_clean_install.py::test_the_script_never_calls_launchctl; factory/launcher/tests/test_clean_install.py::test_a_bad_flag_is_a_usage_error_with_exit_2)
- **WHEN** the script runs with `--dry-run`, with no flag, or with a bad flag
- **THEN** nothing is written under `--dry-run`, `launchctl` is never called, and a bad flag exits 2
- **Test:** factory/launcher/tests/test_clean_install.py::test_dry_run_writes_nothing_and_calls_no_launchctl, factory/launcher/tests/test_clean_install.py::test_the_script_never_calls_launchctl, factory/launcher/tests/test_clean_install.py::test_a_bad_flag_is_a_usage_error_with_exit_2

### Requirement: The owner runs the clean install once on this machine
After the script is merged, the owner SHALL run it once on the Mac that runs the daily check, because a session does not run it against the real `~/factory-venv`. Issue #531.

#### Scenario: the owner runs it once on this machine
- **CRITERION:** On the owner's Mac, `scripts/daily-suite-clean-install.sh` exits 0 and `~/factory-venv/bin/factory --help` works. (not ticked: the owner's step; a session does not run it against the real `~/factory-venv`)
- **WHEN** the owner runs the script on this machine
- **THEN** `~/factory-venv` is rebuilt from the latest `origin/main`
- **Test:** none, because it needs the owner's real `~/factory-venv`

## Set up, run and check that it works

Do these in order on the Mac that should run the daily check. Step 1 brings the install up to date and can be run again whenever it needs refreshing; steps 2 and 3 are a one-time setup. Step 7 is a manual step that can only be done after the change that introduced it (decision D3) is merged to `main`.

| # | Step | Command | You should see |
| --- | --- | --- | --- |
| 1 | Bring the install up to date | `scripts/daily-suite-clean-install.sh` (add `--dry-run` first to see each step) | It fetches `origin/main` into the checkout (fast-forward only), builds a new `~/factory-venv` beside the old one from `factory/launcher`, smoke-tests it (`factory --help`, both packages import, the editable targets are this checkout) and only then swaps it in, so a failed build leaves the old `factory` command in place. It refuses, and changes nothing, when the checkout has uncommitted changes or commits `origin/main` does not have. It calls no `launchctl`. Exit 0 on success, 1 when a step failed and the old state is kept, 2 on a usage error. Safe to run twice (#531). |
| 2 | Check what the check needs | `ls <repo>/factory/engine/.venv/bin/python <repo>/factory/launcher/.venv/bin/python ~/.claude/channels/telegram/notify.sh` | All three paths print. The check runs the suites with those two virtual environments and sends its message with `notify.sh`. A missing `notify.sh` is not an error, but nothing is sent. |
| 3 | Run it once by hand | `.claude/skills/daily-suite/run.sh run` | The terminal waits about 7 minutes and prints nothing on a pass. One Telegram message `daily-suite: ok origin/main <sha> in <n>m` arrives, and `~/.factory/daily-suite/last-ok` holds the same line. On a failure it prints one line and sends one failure message with the log path. |
| 4 | Install the daily entry | `.claude/skills/daily-suite/run.sh install` | It prints `wrote ~/Library/LaunchAgents/com.factory.daily-suite.plist` and a `launchctl bootstrap` line. It loads nothing. |
| 5 | Load it (the manual step) | The `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.factory.daily-suite.plist` line from step 4 | No output. If the entry is already loaded, the line fails with `Bootstrap failed: 5: Input/output error` (checked 2026-12-15) and changes nothing; run `launchctl bootout gui/$(id -u)/com.factory.daily-suite` first, then the line again. |
| 6 | Check it is loaded | `launchctl print gui/$(id -u)/com.factory.daily-suite` | The entry prints, with `state = not running` until 07:30 and a `StartCalendarInterval` of hour 7, minute 30. If it prints `Could not find service`, step 5 was not done. |
| 7 | Start it now the way the schedule does | `launchctl kickstart gui/$(id -u)/com.factory.daily-suite` | It returns at once and `launchctl print` shows `state = running`. About 7 minutes later `last exit code = 0`, one `ok` message arrives and `last-ok` has a new time. This runs the script from `origin/main`, so it only proves the new behavior once the change is on `main`. |
| 8 | Read the evidence | `cat ~/.factory/daily-suite/last-ok` and `ls -t ~/.factory/daily-suite/*.log \| head -1` | `last-ok` names the last green commit. The newest log ends with `done in <n>m; failing: none`. |

**Every day after that:** one Telegram message by about 07:40, either `ok` or the failure. No message by 08:00 means the check did not run. Look at step 6: `runs` that has not gone up, or a Mac that was off at 07:30, are the usual reasons. launchd is documented to start a job missed during sleep when the Mac wakes; a job missed while the Mac was off is not run (neither was tested here).

**If something is wrong**
- *`already running` and nothing else.* A run is still going (the lock holds a live process id), or the lock folder is left by an older version of the script. Look at `~/.factory/daily-suite/lock/pid` and `ps -p <pid>`. If the process is gone, a new run clears the lock itself; an older script does not, and `rm -r ~/.factory/daily-suite/lock` is the fix.
- *A failure message.* Open the log it names, find the `FAILED` lines, and follow `SKILL.md` step 2.
- *Nothing in `launchd.log`, and no run.* The entry is not loaded: step 5.
- *The 07:30 run behaves like the old script after the change merged.* `git -C <repo> fetch origin main` failed, or the Mac had no network; the entry runs whatever `origin/main` the last fetch got, and that run's own fetch fails too, so the day's message names the fetch failure. `~/.factory/daily-suite/launchd.log` shows the git error.
- *To stop it.* `.claude/skills/daily-suite/run.sh remove`.
- *Do not probe `notify.sh`.* It treats its first argument as the message text, so `notify.sh --help` sends the words "--help" to Telegram. Test the check, not the notifier.

## How to trigger it

| To | Run | What you see |
| --- | --- | --- |
| Test `origin/main` now, in a terminal | `.claude/skills/daily-suite/run.sh run` | One Telegram line `daily-suite: ok origin/main <sha> in <n>m` on a pass, and `~/.factory/daily-suite/last-ok` is rewritten. A failure prints one line and sends Telegram. The terminal waits about 7 minutes. |
| Test now, the way the schedule does | `launchctl kickstart gui/$(id -u)/com.factory.daily-suite` | Returns at once. The run is in the background under launchd's own PATH. Add `-k` to stop a run already going and start again. |
| Test another ref | `SUITE_REF=origin/<branch> .claude/skills/daily-suite/run.sh run` | The same run on that ref. It still fetches `origin/main` first. |
| Keep a log elsewhere | `SUITE_OUT=<folder> ... run.sh run` | The log, `last-ok` and the lock go in that folder. Use it to try a run without touching the real log or lock. |
| Set up the daily run | `run.sh install`, then the `launchctl bootstrap gui/$(id -u) <plist>` line it prints | The entry exists and the next 07:30 fires it. |
| Stop the daily run | `run.sh remove` | The entry is unloaded and its file is deleted. |
| See whether it is alive | `launchctl print gui/$(id -u)/com.factory.daily-suite` | `runs`, `last exit code` and `job state`. `cat ~/.factory/daily-suite/last-ok` names the last green commit. |
| Find out why it failed | `grep -E '^(FAILED|ERROR)' ~/.factory/daily-suite/<date>-<hhmm>.log` | The failing tests. Run each alone with its suite's venv and `-n 0`: if it passes alone it is flaky (file an issue); if it fails alone it is a real break (find the merge with `git log`, open a fix). |

Each run writes its own log, `<out>/<date>-<hhmm>.log`, so a second run on the same day does not replace the first (decision D4; test: factory/launcher/tests/test_daily_suite.py::test_a_run_does_not_empty_the_log_of_an_earlier_run_that_day). Two runs that start in the same minute share a name, and the second empties the first's log; a run takes about 7 minutes, so this needs two starts at the same minute.

## Decisions

A row changes only through a new `proposed` ADR in `docs/adr/`. The Id cell is the file name without `.md`.

| Rule | Why | Not chosen | Id |
| --- | --- | --- | --- |
| A test that fails only under load goes in `tests/flaky_under_load.txt` and runs alone after the main run. It is removed after 14 daily runs where it passed. | A full run was failing on tests that pass alone; running them alone separates a load problem from a break. Fixing the tests is not part of this check. | Rerun a failed test in the same run. Delete the test. | None recorded: the rule is in the skill's `SKILL.md` (Which tests run where) |
| Every run sends one Telegram message: `ok` with the commit and minutes, or the failure. A day with no message means the check did not run. | Until 2026-12-15 21:29 launchd had never started the job, so a silent green could not be told from a run that never happened. The owner chose a message on every run over the recommended doctor line. | A line in `factory doctor` that shows the last green time (the recommended option; silent until someone looks). A second morning job (another thing that can stop quietly). Leave it silent. | `2026-12-15-winston-wolf-silence` (D1 message-on-green, not the recommendation) |
| A lock records its run's process id, and a start clears a lock whose process is gone. | A run killed mid-suite left `<out>/lock`, and every later run printed "already running" and exited 0 with no message (tried by hand 2026-12-15). | Clear a lock older than 3 hours (a guess that can start two runs at once). Keep it and clear it by hand (it sticks silently). | `2026-12-15-winston-wolf-silence` (D2 clear-dead-lock) |
| The scheduled job runs the check's script as it is on `origin/main`, not the copy in the main checkout. | The tests already come from `origin/main`; the script that ran them came from whatever branch the main folder had out, and the main folder was on a work branch on 2026-12-15. The owner chose this over a pinned copy. | A pinned copy in `~/.factory/winston-wolf/` (a script fix reaches the schedule only after a reinstall; the recommended option). Run the main checkout's file as before (a checked-out branch changes the check). | `2026-12-15-winston-wolf-silence` (D3 run-from-origin, not the recommendation) |
| Each run writes its own log, `<date>-<hhmm>.log`. | A second run on 2026-12-15 emptied the log of the 12:37 run, so a failing morning run is lost when it is rerun to look. | One log per day with later runs appended (long files). One log per day that the last run replaces (loses the first). | `2026-12-15-winston-wolf-silence` (D4 log-per-run) |
