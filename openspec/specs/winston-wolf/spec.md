# winston-wolf Specification

## Purpose
The daily full-suite check. It runs the engine and launcher test suites on `origin/main` in a throwaway worktree and sends one Telegram message a run: `ok` or the failure. A pull request runs the fast checks; this check finds a break in a file nobody touched the next morning, not weeks later. It is a tool of this repo (`.claude/skills/winston-wolf/`), not part of the kit that `factory init` copies, so no phase-1 module depends on it. The skill's own steps are in `.claude/skills/winston-wolf/SKILL.md`; this file is the contract those steps keep.

## Requirements

### Requirement: A run tests `origin/main` in a throwaway worktree and never writes outside `~/.factory/winston-wolf/`
The check SHALL fetch `origin/main` (or the ref in `WOLF_REF`), add a detached worktree of it in a temporary folder, run the engine and launcher suites there, and remove the worktree when it ends. It never edits, commits or pushes. It writes only under `WOLF_OUT` (default `~/.factory/winston-wolf/`).

#### Scenario: a checkout with edits cannot change the result
- **CRITERION:** The suites run from the worktree's code, using the main checkout's virtual environments with `PYTHONPATH` pointed at the worktree. (not ticked: checked live 2026-12-15, a run on `origin/main` `5e0d1a6` passed with the engine at 1642 passed, the launcher at 269 and the quarantined test at 1; no test covers it)
- **WHEN** `run.sh run` is started
- **THEN** the log's first line names `origin/main` and the short commit, and the temporary worktree is gone when the script exits
- **Test:** none, because it needs the full suites, about 7 minutes, and a test would run them inside a test

### Requirement: The engine suite runs without the quarantine list, then the quarantined tests run alone
The engine suite SHALL run with `-n 6` and `-m "not flaky_under_load"`. The launcher suite SHALL run on one core. The tests in `tests/flaky_under_load.txt` SHALL then run alone with `-n 0`. A failure in that last run is a real break and fails the check. Exit code 5 (no test selected) is not a failure, because the list may be empty. A line in a list file that names no test fails the suite's collection, so a rename cannot leave a stale entry.

#### Scenario: a test that fails only under load does not fail the check
- **CRITERION:** A test in `flaky_under_load.txt` that fails in the parallel run does not fail the check, and fails it if it fails alone. (not ticked: whether the quarantine removes false alarms is not shown, and needs about a week of daily runs; `docs/tasks.md` item, Lane G)
- **WHEN** the daily run has run for a week
- **THEN** the log shows each day's quarantined run, and no day failed on a test that passes alone
- **Test:** none, because it needs a week of scheduled runs

### Requirement: Every run sends one Telegram message, `ok` or the failure, so a day with no message means it did not run
On a pass the check SHALL write `last-ok` (`ok origin/main <sha> in <n>m`) and call `~/.claude/channels/telegram/notify.sh` once with `winston-wolf: ok origin/main <sha> in <n>m` (decision `2026-12-15-winston-wolf-silence` D1). On a failure it SHALL call `~/.claude/channels/telegram/notify.sh` once with the commit, the failing suites, the minutes taken, up to five `FAILED` or `ERROR` lines and the log path, and exit 1. A missing `notify.sh` is not an error: the message goes to standard error only. A failed fetch or worktree is reported the same way.

#### Scenario: a green run sends one ok message
- **CRITERION:** A green run calls the notifier once with `winston-wolf: ok origin/main <sha> in <n>m`. (test: factory/launcher/tests/test_winston_wolf.py::test_a_green_run_sends_one_ok_message, ::test_a_failing_run_sends_one_failure_message_and_no_ok)
- **WHEN** both suites pass
- **THEN** one message names the commit and the minutes, and `last-ok` holds the same line
- **Test:** factory/launcher/tests/test_winston_wolf.py::test_a_green_run_sends_one_ok_message

#### Scenario: a bad ref is reported, not ignored
- **CRITERION:** A ref that does not exist stops the run with `winston-wolf: could not make a worktree`. (not ticked: checked by hand 2026-12-15 with `WOLF_REF=nonexistent`, which printed the message, but the process exit code was not read; the check's `fail` returns 1 in the source and that was not run)
- **WHEN** `WOLF_REF=nonexistent bash run.sh run` runs
- **THEN** the message is printed and no worktree is left behind
- **Test:** none, because no test file exists for the script

### Requirement: One run at a time, and a second start exits 0 and says it is already running
A run SHALL make the folder `<out>/lock` first and write its process id into `<out>/lock/pid`. If the folder exists and that process is alive, the run prints `winston-wolf is already running` and exits 0. If the process is gone or there is no `pid` file, the run clears the folder and goes ahead. The folder is removed when the run ends, including on failure. A killed run (`kill -9`, a reboot mid-run) therefore no longer stops the later ones. A process id can be reused by an unrelated program, so a dead run's lock can look alive; that case is rare and ends when that program exits.

#### Scenario: a leftover lock stops every later run
- **CRITERION:** A lock whose process is gone is cleared and the run goes ahead; a lock whose process is alive is respected. (test: factory/launcher/tests/test_winston_wolf.py::test_a_lock_left_by_a_dead_process_is_cleared_and_the_run_goes_ahead, ::test_a_lock_held_by_a_live_process_exits_0_and_says_it_is_already_running, ::test_a_lock_with_no_pid_file_counts_as_dead, ::test_a_run_writes_its_own_pid_into_the_lock_while_it_runs)
- **WHEN** `<out>/lock` exists and no run is alive
- **THEN** the lock holds the run's process id in `<out>/lock/pid`; a start that finds a lock whose process is gone clears it and runs, and one whose process is alive exits 0 with `winston-wolf is already running`; a lock with no `pid` file counts as dead (decision `2026-12-15-winston-wolf-silence` D2)
- **Test:** factory/launcher/tests/test_winston_wolf.py::test_a_lock_left_by_a_dead_process_is_cleared_and_the_run_goes_ahead

### Requirement: The daily job is a launchd entry for 07:30, and `install` writes it without loading it
`run.sh install` SHALL write `~/Library/LaunchAgents/com.factory.winston-wolf.plist` and print the `launchctl bootstrap` line, and load nothing. The entry runs `git fetch origin main` in `WOLF_REPO` and then pipes `run.sh` as it is on `origin/main` into `bash -s run`, not the file in the main checkout (decision D3), at 07:30 with `PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin` and `WOLF_REPO=<repo>`, and logs to `<out>/launchd.log`. `run.sh remove` unloads the entry and deletes the file. launchd runs a job missed during sleep when the Mac wakes. macOS only: on Linux the entry is not written (not built).

#### Scenario: the scheduled run starts under launchd
- **CRITERION:** After `launchctl kickstart gui/$(id -u)/com.factory.winston-wolf`, launchd starts the job (`runs` goes from 0 to 1) and the run holds `<out>/lock`. (checked live 2026-12-15 21:29: before the kick `runs = 0` and `last exit code = (never exited)`; after it `state = running`, `runs = 1`; not covered by a test; the 07:30 timer itself has not fired yet)
- **WHEN** the entry is loaded and `kickstart` is run
- **THEN** the job runs `run.sh run` with launchd's PATH, which is how the daily run starts
- **Test:** none, because it needs a real launchd load on the owner's machine

#### Scenario: the entry runs the script from origin/main
- **CRITERION:** The entry's command runs the `origin/main` copy of `run.sh`, so a branch checked out in the main folder does not change the check. (test: factory/launcher/tests/test_winston_wolf.py::test_the_entrys_command_runs_the_origin_main_copy_not_the_checkout_copy, ::test_install_writes_an_entry_that_runs_the_script_from_origin_main)
- **WHEN** the checkout's `run.sh` is edited and the entry's command runs
- **THEN** the edit does not run, and one `ok` message is sent
- **Test:** factory/launcher/tests/test_winston_wolf.py::test_the_entrys_command_runs_the_origin_main_copy_not_the_checkout_copy

## How to trigger it

| To | Run | What you see |
| --- | --- | --- |
| Test `origin/main` now, in a terminal | `.claude/skills/winston-wolf/run.sh run` | One Telegram line `winston-wolf: ok origin/main <sha> in <n>m` on a pass, and `~/.factory/winston-wolf/last-ok` is rewritten. A failure prints one line and sends Telegram. The terminal waits about 7 minutes. |
| Test now, the way the schedule does | `launchctl kickstart gui/$(id -u)/com.factory.winston-wolf` | Returns at once. The run is in the background under launchd's own PATH. Add `-k` to stop a run already going and start again. |
| Test another ref | `WOLF_REF=origin/<branch> .claude/skills/winston-wolf/run.sh run` | The same run on that ref. It still fetches `origin/main` first. |
| Keep a log elsewhere | `WOLF_OUT=<folder> ... run.sh run` | The log, `last-ok` and the lock go in that folder. Use it to try a run without touching the real log or lock. |
| Set up the daily run | `run.sh install`, then the `launchctl bootstrap gui/$(id -u) <plist>` line it prints | The entry exists and the next 07:30 fires it. |
| Stop the daily run | `run.sh remove` | The entry is unloaded and its file is deleted. |
| See whether it is alive | `launchctl print gui/$(id -u)/com.factory.winston-wolf` | `runs`, `last exit code` and `job state`. `cat ~/.factory/winston-wolf/last-ok` names the last green commit. |
| Find out why it failed | `grep -E '^(FAILED|ERROR)' ~/.factory/winston-wolf/<date>-<hhmm>.log` | The failing tests. Run each alone with its suite's venv and `-n 0`: if it passes alone it is flaky (file an issue); if it fails alone it is a real break (find the merge with `git log`, open a fix). |

Each run writes its own log, `<out>/<date>-<hhmm>.log`, so a second run on the same day does not replace the first (decision D4; test: factory/launcher/tests/test_winston_wolf.py::test_a_run_does_not_empty_the_log_of_an_earlier_run_that_day). Two runs that start in the same minute share a name, and the second empties the first's log; a run takes about 7 minutes, so this needs two starts at the same minute.

## Decisions

A row changes only through a new `proposed` ADR in `docs/adr/`. The Id cell is the file name without `.md`.

| Rule | Why | Not chosen | Id |
| --- | --- | --- | --- |
| A test that fails only under load goes in `tests/flaky_under_load.txt` and runs alone after the main run. It is removed after 14 daily runs where it passed. | A full run was failing on tests that pass alone; running them alone separates a load problem from a break. Fixing the tests is not part of this check. | Rerun a failed test in the same run. Delete the test. | None recorded: the rule is in the skill's `SKILL.md` (Which tests run where) |
| Every run sends one Telegram message: `ok` with the commit and minutes, or the failure. A day with no message means the check did not run. | Until 2026-12-15 21:29 launchd had never started the job, so a silent green could not be told from a run that never happened. The owner chose a message on every run over the recommended doctor line. | A line in `factory doctor` that shows the last green time (the recommended option; silent until someone looks). A second morning job (another thing that can stop quietly). Leave it silent. | `2026-12-15-winston-wolf-silence` (D1 message-on-green, not the recommendation) |
| A lock records its run's process id, and a start clears a lock whose process is gone. | A run killed mid-suite left `<out>/lock`, and every later run printed "already running" and exited 0 with no message (tried by hand 2026-12-15). | Clear a lock older than 3 hours (a guess that can start two runs at once). Keep it and clear it by hand (it sticks silently). | `2026-12-15-winston-wolf-silence` (D2 clear-dead-lock) |
| The scheduled job runs the check's script as it is on `origin/main`, not the copy in the main checkout. | The tests already come from `origin/main`; the script that ran them came from whatever branch the main folder had out, and the main folder was on a work branch on 2026-12-15. The owner chose this over a pinned copy. | A pinned copy in `~/.factory/winston-wolf/` (a script fix reaches the schedule only after a reinstall; the recommended option). Run the main checkout's file as before (a checked-out branch changes the check). | `2026-12-15-winston-wolf-silence` (D3 run-from-origin, not the recommendation) |
| Each run writes its own log, `<date>-<hhmm>.log`. | A second run on 2026-12-15 emptied the log of the 12:37 run, so a failing morning run is lost when it is rerun to look. | One log per day with later runs appended (long files). One log per day that the last run replaces (loses the first). | `2026-12-15-winston-wolf-silence` (D4 log-per-run) |
