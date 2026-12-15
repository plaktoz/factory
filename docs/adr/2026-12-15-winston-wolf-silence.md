---
scope: repo
repo: factory
topic: winston-wolf-silence
status: proposed
supersedes: []
---
# The owner is told when the daily check does not run

## Decision

If the daily check (winston-wolf) never runs, how does the owner find out? Recommended: `factory doctor` prints the age of the last green run and warns when it is older than 2 days (`check-at-doctor`). If the owner accepts it, a `Decisions` row in `openspec/specs/winston-wolf/spec.md` says so, and doctor reads `~/.factory/winston-wolf/last-ok`.

## Context

- A green run says nothing and a failing run sends one Telegram message, so silence means either "green" or "did not run".
- On 2026-12-15 at 21:29 `launchctl print gui/$(id -u)/com.factory.winston-wolf` showed `runs = 0` and `last exit code = (never exited)` before a manual `launchctl kickstart`. The one green run, on `5e0d1a6`, was started by hand. The entry had been written at 11:49 the same day.
- `last-ok` holds `ok origin/main <sha> in <n>m` and its file time is the time of the last green run. `factory doctor` exists (`--as-scheduler`, `--json`).

## Options considered

- **`check-at-doctor` (recommended).** For: nothing new to keep alive; uses a file the check already writes. Against: silent until someone looks.
- **`second-morning-job`.** A second scheduled job at 08:30 messages if `last-ok` is older than a day. For: the owner is told without looking. Against: another job that can stop quietly; a message on every day the Mac was shut.
- **`message-on-green`.** A one-line message on every green run. For: the simplest way to notice a missing run. Against: reverses the rule that a green run says nothing; a daily message gets ignored.
- **`leave-silent`.** Nothing changes. For: no work. Against: the check can be dead for weeks without a sign, which was its state until 2026-12-15.

## Why

It adds a warning without a second thing that can fail quietly, and it keeps the rule that a green run says nothing.

## Consequences

Nothing is built. If accepted: a `Decisions` row in the winston-wolf spec, a doctor line that reads `last-ok`, and a test for it. If another option is chosen, the matching change is a second job, or a message line in `run.sh` and a changed `Decisions` row.

## Source

Written 2026-12-15 by the session that wrote `openspec/specs/winston-wolf/spec.md`, from `.scratch/winston-wolf-silence.json`, decision `D1`.
