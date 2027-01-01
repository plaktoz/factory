---
name: daily-suite
description: The daily full-suite check. Run the engine and launcher test suites on origin/main in a clean worktree, and send one message a run. Use when the owner asks whether main is green, asks to run or set up the daily suite, or asks why it failed. A day with no report means it did not run.
---

A pull request runs the fast checks. This skill runs the full suites (about 6 minutes for the engine, more with the launcher) once a day, so a change that breaks a file nobody touched shows up the next morning and not weeks later. It runs on `origin/main` in a throwaway worktree, so an edit in a checkout cannot change the result.

## Steps

1. **Run it.** `.claude/skills/daily-suite/run.sh run`. It fetches `origin/main` (three tries, `FETCH_WAIT` seconds apart, default 30), runs both suites with `-n 6`, and writes `~/.factory/daily-suite/<date>.log`. Done when it exits: 0 means green and it wrote `last-ok`.
2. **On a failure** it sends one Telegram message naming the failing tests and the log path. Read the log's `FAILED` and `ERROR` lines. Run each failing test alone with its suite's venv (`factory/engine/.venv/bin/python -m pytest <id> -n 0`). A test that passes alone and failed under load is flaky: say so and file an issue, do not fix it here. A test that fails alone is a real break: find the merge that caused it with `git log` on the test's subject, and open a fix.
3. **Set up the daily run.** Follow the numbered table "Set up, run and check that it works" in `openspec/specs/daily-suite/spec.md`. In short: `run.sh run` once by hand, `run.sh install`, then run the `launchctl bootstrap` line it prints (this is the manual step; `install` loads nothing), then `launchctl kickstart gui/$(id -u)/com.factory.daily-suite` and read `~/.factory/daily-suite/last-ok` about 7 minutes later. `run.sh remove` deletes the entry. launchd runs a job missed during sleep when the Mac wakes.

## Which tests run where

Two lists beside the engine's `tests/conftest.py` mark tests, so one file holds each list and no decorator is needed:

- `tests/slow_tests.txt` (`slow`): 10 s or more. A pull request can run `pytest -m "not slow and not flaky_under_load"` (the fast run; it also leaves out the quarantined tests), about 1.5 minutes faster than the full suite; this daily run runs them all.
- `tests/flaky_under_load.txt` (`flaky_under_load`): passes alone, fails under load or on a slow network. The daily run leaves it out of the main run and then runs it alone. It fails the run only if it fails alone, which is a real break.
- A line in either list that names no test fails the whole-suite collection, so a rename cannot leave a stale entry.
- Tiers, in both suites (`tests/tiers.py` in the engine, shared by the launcher's `tests/conftest.py`): `tests/e2e_tests.txt` (`e2e`, a whole run through the CLI) and `tests/integration_tests.txt` (`integration`, starts a process). Every other test is `unit`, and a unit test that starts a process on its own thread fails with the list to add it to. `pytest -m unit` runs only the unit tier, a few seconds per suite; a pull request's fast run is still the filter above. This daily run runs every tier.
- To add a test to the quarantine, show first that it passed alone and failed in a full run, then add its id. Take it out after 14 daily runs where it passed.

## Rules

- Send one message a run: `ok` on a pass, the failure otherwise. A day with no message means the check did not run.
- It never edits, commits or pushes. It reads `origin/main` and writes only under `~/.factory/daily-suite/`.
- One run at a time (a lock folder). A second start exits at once.
- `.claude/skills/winston-wolf/run.sh` is a stub left from the rename (#452): it runs this check for the job installed under the old name. Delete it once `com.factory.daily-suite` is loaded and has sent its first message.
