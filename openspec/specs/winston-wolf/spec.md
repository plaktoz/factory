# winston-wolf Specification

## Purpose
The daily full-suite check. It runs the engine and launcher test suites on `origin/main` in a throwaway worktree and says nothing unless a suite fails. A pull request runs the fast checks; this check finds a break in a file nobody touched the next morning, not weeks later. It is a tool of this repo (`.claude/skills/winston-wolf/`), not part of the kit that `factory init` copies, so no phase-1 module depends on it. The skill's own steps are in `.claude/skills/winston-wolf/SKILL.md`; this file is the contract those steps keep.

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

### Requirement: A green run says nothing, and a failing run sends one Telegram message
On a pass the check SHALL write `last-ok` (`ok origin/main <sha> in <n>m`) and send no message. On a failure it SHALL call `~/.claude/channels/telegram/notify.sh` once with the commit, the failing suites, the minutes taken, up to five `FAILED` or `ERROR` lines and the log path, and exit 1. A missing `notify.sh` is not an error: the message goes to standard error only. A failed fetch or worktree is reported the same way.

#### Scenario: a bad ref is reported, not ignored
- **CRITERION:** A ref that does not exist stops the run with `winston-wolf: could not make a worktree`. (not ticked: checked by hand 2026-12-15 with `WOLF_REF=nonexistent`, which printed the message, but the process exit code was not read; the check's `fail` returns 1 in the source and that was not run)
- **WHEN** `WOLF_REF=nonexistent bash run.sh run` runs
- **THEN** the message is printed and no worktree is left behind
- **Test:** none, because no test file exists for the script

### Requirement: One run at a time, and a second start exits 0 and says it is already running
A run SHALL make the folder `<out>/lock` first and, if that fails, print `winston-wolf is already running` and exit 0. The folder is removed when the run ends, including on failure. Today a run killed from outside (`kill -9`, a reboot mid-run) leaves the folder, and every later run then prints the same message and exits 0 with no Telegram message, so the daily check stops without a sign.

#### Scenario: a leftover lock stops every later run
- **CRITERION:** A lock left by a killed run is detected and cleared, or reported. (not ticked: not built; checked 2026-12-15, with a lock folder made by hand `run.sh run` printed `winston-wolf is already running` and exited 0, and the lock folder holds no process id today)
- **WHEN** `<out>/lock` exists and no run is alive
- **THEN** the lock holds the run's process id in `<out>/lock/pid`; a start that finds a lock whose process is gone clears it and runs, and one whose process is alive exits 0 with `winston-wolf is already running` (decision `2026-12-15-winston-wolf-silence` D2; not built)
- **Test:** none, because it is not built

### Requirement: `factory doctor` reports the age of the last green run and warns when it is older than 2 days
`factory doctor` SHALL print one line from `<out>/last-ok`: the commit and the age of the file, such as `winston-wolf: last green 2026-12-15, 2 days ago`. It SHALL warn when the file is older than 2 days or missing. A green run still sends no message, so silence in Telegram means green or not run; doctor is where the difference shows (decision `2026-12-15-winston-wolf-silence` D1).

#### Scenario: a check that has not run is visible in doctor
- **CRITERION:** `factory doctor` names the last green commit and its age, and warns past 2 days. (not ticked: not built; checked 2026-12-15 that `last-ok` holds `ok origin/main <sha> in <n>m` and that `factory doctor` takes `--as-scheduler` and `--json`)
- **WHEN** `last-ok` is 3 days old
- **THEN** doctor prints the warning with the date and the commit
- **Test:** none, because it is not built

### Requirement: The daily job is a launchd entry for 07:30, and `install` writes it without loading it
`run.sh install` SHALL write `~/Library/LaunchAgents/com.factory.winston-wolf.plist` and print the `launchctl bootstrap` line, and load nothing. The entry runs the check's `run.sh` as it is on `origin/main`, not the file in the main checkout (decision D3; not built: today the entry runs `/bin/bash <repo>/.claude/skills/winston-wolf/run.sh run`), at 07:30 with `PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin` and `WOLF_REPO=<repo>`, and logs to `<out>/launchd.log`. `run.sh remove` unloads the entry and deletes the file. launchd runs a job missed during sleep when the Mac wakes. macOS only: on Linux the entry is not written (not built).

#### Scenario: the scheduled run starts under launchd
- **CRITERION:** After `launchctl kickstart gui/$(id -u)/com.factory.winston-wolf`, launchd starts the job (`runs` goes from 0 to 1) and the run holds `<out>/lock`. (checked live 2026-12-15 21:29: before the kick `runs = 0` and `last exit code = (never exited)`; after it `state = running`, `runs = 1`; not covered by a test; the 07:30 timer itself has not fired yet)
- **WHEN** the entry is loaded and `kickstart` is run
- **THEN** the job runs `run.sh run` with launchd's PATH, which is how the daily run starts
- **Test:** none, because it needs a real launchd load on the owner's machine

## How to trigger it

| To | Run | What you see |
| --- | --- | --- |
| Test `origin/main` now, in a terminal | `.claude/skills/winston-wolf/run.sh run` | Nothing on a pass, and `~/.factory/winston-wolf/last-ok` is rewritten. A failure prints one line and sends Telegram. The terminal waits about 7 minutes. |
| Test now, the way the schedule does | `launchctl kickstart gui/$(id -u)/com.factory.winston-wolf` | Returns at once. The run is in the background under launchd's own PATH. Add `-k` to stop a run already going and start again. |
| Test another ref | `WOLF_REF=origin/<branch> .claude/skills/winston-wolf/run.sh run` | The same run on that ref. It still fetches `origin/main` first. |
| Keep a log elsewhere | `WOLF_OUT=<folder> ... run.sh run` | The log, `last-ok` and the lock go in that folder. Use it to try a run without touching the real log or lock. |
| Set up the daily run | `run.sh install`, then the `launchctl bootstrap gui/$(id -u) <plist>` line it prints | The entry exists and the next 07:30 fires it. |
| Stop the daily run | `run.sh remove` | The entry is unloaded and its file is deleted. |
| See whether it is alive | `launchctl print gui/$(id -u)/com.factory.winston-wolf` | `runs`, `last exit code` and `job state`. `cat ~/.factory/winston-wolf/last-ok` names the last green commit. |
| Find out why it failed | `grep -E '^(FAILED|ERROR)' ~/.factory/winston-wolf/<date>-<hhmm>.log` | The failing tests. Run each alone with its suite's venv and `-n 0`: if it passes alone it is flaky (file an issue); if it fails alone it is a real break (find the merge with `git log`, open a fix). |

Each run writes its own log, `<out>/<date>-<hhmm>.log`, so a second run on the same day does not replace the first (decision D4; not built: today the script still writes `<date>.log` and empties it at the start).

## Decisions

A row changes only through a new `proposed` ADR in `docs/adr/`. The Id cell is the file name without `.md`.

| Rule | Why | Not chosen | Id |
| --- | --- | --- | --- |
| A test that fails only under load goes in `tests/flaky_under_load.txt` and runs alone after the main run. It is removed after 14 daily runs where it passed. | A full run was failing on tests that pass alone; running them alone separates a load problem from a break. Fixing the tests is not part of this check. | Rerun a failed test in the same run. Delete the test. | None recorded: the rule is in the skill's `SKILL.md` (Which tests run where) |
| A green run is silent, and a failing run sends one Telegram message. `factory doctor` shows the age of the last green run and warns past 2 days, so a check that did not run is visible. | A message for a pass is noise. Until 2026-12-15 21:29 launchd had never started the job, so silence could not tell green from not run; `last-ok` already holds the time, so doctor needs no second job. | A second morning job (another thing that can stop quietly). A message on every green run (reverses the silent-green rule). Leave it silent (the check was dead for a day unseen). | `2026-12-15-winston-wolf-silence` (D1 check-at-doctor) |
| A lock records its run's process id, and a start clears a lock whose process is gone. | A run killed mid-suite left `<out>/lock`, and every later run printed "already running" and exited 0 with no message (tried by hand 2026-12-15). | Clear a lock older than 3 hours (a guess that can start two runs at once). Keep it and clear it by hand (it sticks silently). | `2026-12-15-winston-wolf-silence` (D2 clear-dead-lock) |
| The scheduled job runs the check's script as it is on `origin/main`, not the copy in the main checkout. | The tests already come from `origin/main`; the script that ran them came from whatever branch the main folder had out, and the main folder was on a work branch on 2026-12-15. The owner chose this over a pinned copy. | A pinned copy in `~/.factory/winston-wolf/` (a script fix reaches the schedule only after a reinstall; the recommended option). Run the main checkout's file as before (a checked-out branch changes the check). | `2026-12-15-winston-wolf-silence` (D3 run-from-origin, not the recommendation) |
| Each run writes its own log, `<date>-<hhmm>.log`. | A second run on 2026-12-15 emptied the log of the 12:37 run, so a failing morning run is lost when it is rerun to look. | One log per day with later runs appended (long files). One log per day that the last run replaces (loses the first). | `2026-12-15-winston-wolf-silence` (D4 log-per-run) |
