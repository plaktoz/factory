---
scope: repo
repo: factory
topic: scheduled-jobs-in-the-launcher
status: proposed
supersedes: []
---

# Where a scheduled command runs: a jobs step in the launcher's tick

## Decision

Pending. Recommended: **a jobs step in `factory tick`** (option 1). The machine gets one file, `~/.factory/jobs.yaml`, that lists commands with a local time or an interval. Each tick starts every job that is due, as a detached child process in the job's own folder. The tick starts no worker and no run for a job, and the job's command is not sandboxed.

## Context

The owner wants one scheduler that runs many prompts across many repos. The first use is a daily knowledge-base job, `claude -p "/<skill>"` in that repo: it scrapes web pages, writes files in the repo, pushes a branch and opens a pull request.

Three facts settle where it can run:

- A factory worker cannot do that job. Its Bash has no network (module 9, "Network": the Claude sandbox settings carry no network key), it writes only in its worktree and task folder, and its prompt says never to commit or push (`prompt.py`, the Scope section).
- `factory tick` is already the one machine-wide scheduled entry. It takes a lock, reads every repo, and writes `tick.json` and a log (`tick.py`). `factory schedule install` writes its launchd or systemd entry.
- The installed `winston-wolf` plist shows the gap a one-off plist leaves. Launchd ran the missed job at wake, before the network was up, the fetch failed, and nothing retried it (#511, three silent days). Each new job as its own plist repeats that.

This is a stop trigger five ways. The owner agreed to the first three in chat on 2027-01-01; the last two are named here and are part of what the owner accepts:

1. **Scope.** The factory starts a command that is not a factory run. Vision row `2026-11-26-any-kind-of-work-with-checks` gates non-software work that runs as a factory run through workers (phase 2, P2-10). This ADR does not claim a kind of work has earned autonomy. A job is the operator's own command, run as the operator, and the factory only says when to start it.
2. **Recurring spend.** A scheduled `claude -p` spends tokens every day. Budget caps are on hold (vision section 6), so nothing limits it except `timeout_minutes`.
3. **Unattended writes.** An unsandboxed job writes files, pushes and opens a pull request under the owner's name with no review. The owner does the same by hand today, on the owner's own machine and account.

4. **Credentials.** A job may name an `env_file`. The tick reads it and puts its values in the environment of an unsandboxed command. The tick never logs a value and never stores one in `jobs.yaml` or a state file, but it does handle the secret. The owner's chat approval covered the schema that contains `env_file`; it did not name this trigger, so this item asks for that answer.
5. **Data formats.** Two new files that other work reads: `~/.factory/jobs.yaml` (schema `jobs.schema.json`) and one state file for each job, `~/.factory/jobs/<id>.json`, which only that job's wrapper writes (schema `job-state.schema.json`).

## Options considered

1. **A jobs step in `factory tick`** (recommended). One launchd or systemd entry, one file of jobs, catch-up for a missed slot, a lock per job, a log per job. Cost: the launcher grows by about one module, two state files and a schema. No new CLI command: a job runs only from the tick, so the shared command list (module 18) does not change. A manual "run now" command would change that list, which is a stop trigger of its own, and it is not in this ADR.
2. **A separate project.** A second scheduler repo with its own entry. Cost: a second copy of the tick lock, the log folder, notification, `doctor --as-scheduler` and the list of repos, and a second entry to install and keep current. It would still need to call `factory add` to start a factory run.
3. **One plist for each job**, from the existing `schedule at` code. Cost: about 30 lines, but no single file, no catch-up (a missed wake-time slot stays lost), and each plist is loaded by hand.
4. **A `prompt` workflow run by a worker.** Rejected on the facts above: the sandbox blocks the first job. It would also need a new request type, a `schedules` key and a sink choice, which are more stop triggers for a worse fit.

## What every option must keep

- A job never holds the tick lock while it runs, so a long job does not stop the tick from resuming engines.
- A missed slot runs once, not once for each missed day.
- No secret in `jobs.yaml`. A job names an `env_file` that the tick parses as `KEY=VALUE` lines and never sources.
- The kit stays free of references to this repo's `docs/` and to any personal script (vision P6). How a job reports to the owner is decided in the issue spec, without naming a personal script in `factory/`.
- The worker sandbox is unchanged. A job is not a worker.

## Why

Option 1 follows P2 (the scheduler decides when, code not a model) and P4 (state is files, one file for the list). It fixes one part of #511: a job the tick had not yet started runs once when the tick next sees it, so a missed wake-time attempt is not lost for the day. It does not fix the other part. A job started right after wake, before the network is up, fails, is notified, and is not retried: a retry could repeat a partial write such as a half-pushed branch, and no readiness wait is specified. #511's `run.sh` and PATH fixes stay with #511. It keeps P1: a job runs in its own process group with a timeout, and a killed tick leaves a job either running under its own lock or cleanly not started. Option 2 duplicates what the launcher already does, against P6. Option 3 keeps #511's missed-slot gap. Option 4 does not run the first job.

## Consequences

If accepted: a `jobs` capability section goes into `openspec/specs/drivers/spec.md` (commands, files, catch-up, locks), `factory/schemas/jobs.schema.json` and `factory/schemas/job-state.schema.json` are added (the dataclasses mirror them), and a Decisions row is added for each of the five stop triggers. A job the owner writes is the owner's command: the factory does not review it, limit it or roll it back. To undo: delete `~/.factory/jobs.yaml` and the jobs step stops doing anything.

## Source

Owner answers in chat, 2027-01-01: the jobs step in the launcher (agreed), the schema shown in the session (agreed), scope change (agreed), recurring spend (agreed), unattended writes (agreed). Facts: module 9 "Network" and the worker prompt Scope section, `factory/launcher/factory_launcher/tick.py`, `schedule.py`, and #511.
