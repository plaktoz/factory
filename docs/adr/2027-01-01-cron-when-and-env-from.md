---
scope: repo
repo: factory
topic: cron-when-and-env-from
status: proposed
supersedes: []
---

# Cron syntax for `when`, and where a job gets its environment

## Decision

Pending. Recommended: **add `when.cron` with `croniter` pinned `>=6.2,<8` (option 1)**, and **one shared `env_file` (environment option 1)**, with an explicit `zsh -c 'source ~/.config/env.sh && ...'` command (option 3) for an owner who wants no copy. The owner chose the `croniter` dependency in chat on 2027-01-01. The owner has not chosen between the environment options below.

## Context

The first job, `kb-daily`, runs in `~/.factory/jobs.yaml` with `when: {at: "08:00"}` and an `env_file`. Two things hurt:

- `at` and `days` cannot say "07:30 on weekdays except the first of the month" or "every 15 minutes between 09:00 and 17:00". The owner wants cron syntax.
- launchd never runs `.zshrc`, so a job sees only `PATH` and `FACTORY_HOME`. Each job needs its credentials in an `env_file`. The owner's shell builds the same keys at startup from `~/.config/env.sh`, so each `env_file` is a second copy that goes stale when a key is rotated. The owner does not want many env files.

Two stop triggers apply (`AGENTS.md`):

1. **A new dependency.** `croniter` is not in the launcher's environment. It is MIT licensed and needs `python-dateutil`. Its latest version, 8.0.1, needs Python 3.11, but `factory/launcher/pyproject.toml` declares `>=3.10`, so the pin is `>=6.2,<8` (7.0.0 needs 3.9).
2. **A data format.** `jobs.schema.json` gains `when.cron`. The owner's own `~/.factory/jobs.yaml` reads it. Environment option 2 would add a second key, `env_from`; options 1 and 3 add none.

Facts checked on 2027-01-01:

- A clean `zsh -c 'source ~/.config/env.sh'` sets `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL`, `TAVILY_API_KEY` and `SERPER_API_KEY`, prints nothing, and a `claude -p "say ok"` run from it returned `ok`. So the file works without `.zshrc`.
- `~/.config/env.sh` is not a `KEY=VALUE` file. It sources `~/.config/secrets.env` and `~/.config/keys.sh`, and it calls `useprofile`, which copies the chosen profile's `global_ANTHROPIC_AUTH_TOKEN` into `ANTHROPIC_AUTH_TOKEN`. `secrets.env` holds the profile values without `export` (`global_ANTHROPIC_AUTH_TOKEN=...`) and exports only the shared keys (`SERPER_API_KEY`, `TAVILY_API_KEY`). **A parser that never sources cannot rebuild `ANTHROPIC_AUTH_TOKEN`: `env_from` on either file would give a job the shared keys and the `global_` and `sg_` names, not the variable `claude` reads.** The owner's switching of profiles happens in shell code, which is the thing a parser must not run.
- The owner named `~/.env.sh`. That path does not exist. The file is `~/.config/env.sh`.

## Options considered

### `when`

1. **`when.cron` with `croniter>=6.2,<8`** (recommended, and the owner's choice). `_latest_slot` walks back to the latest matching minute, so `last_slot`, `late_minutes` and catch-up stay as they are. Cost: one dependency, and a range pin that may need a bump when the launcher moves to 3.11.
2. **A hand-written 5-field parser**, about 60 lines, no dependency. Cost: the launcher owns the edge cases (day-of-month with day-of-week, ranges, steps, DST). Not chosen by the owner.
3. **Leave `at` and `days`.** Cost: the owner's schedules stay limited to one time a day.

### A job's environment

1. **One shared `env_file` for the machine** (recommended). `~/.factory/jobs.env` holds only the variables jobs need (`ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL`, `TAVILY_API_KEY`, `SERPER_API_KEY`), and every job names it. No code and no new key. Cost: it is a second copy of those four values, so a rotation needs two edits. A one-line script the owner keeps can regenerate it from the shell.
2. **`env_from`: a job names a file of plain `KEY=VALUE` lines the owner already keeps.** It reuses the `env_file` parser. Cost: a new key in a data format, and in this owner's setup it does not work, for the reason in Facts: the file that holds the values is not the one that names them.
3. **Run the command through `zsh -c 'source ~/.config/env.sh && ...'`** (an explicit source, with no `.zshrc`). No code, no copy, and profile switching works, because the shell code runs. Checked: a clean `zsh -c` that sources `env.sh` gave the four keys, printed nothing, and `claude -p "say ok"` returned `ok`. Cost: the job's `command` starts a shell, so the `jobs.yaml` line is longer, and `env.sh` runs unattended (it sources `keys.sh`, which could prompt or slow down if it is edited later).

## What every option must keep

- No secret in `jobs.yaml`. A file is named, and its values are never stored, logged or written to a state file.
- `env_file` is parsed and never sourced. Environment option 3 does not use `env_file`: the owner writes the `source` in the job's own `command`, as an explicit and visible choice.
- The kit stays free of references to this repo's `docs/` (vision P6).
- A job never holds the tick lock while it runs.

## Why

Option 1 for `when` keeps the slot rule that the tick already tests, and moves only the question "which minute is the latest match". A maintained library is the smaller risk than a hand-written parser for the day-of-month and day-of-week rule, and the owner chose it. A shared `env_file` costs nothing in code and is what the tick already supports. The explicit source removes the copy, but it runs shell code unattended, so it is the owner's call.

## Consequences

If accepted: `factory/launcher/pyproject.toml` gains `croniter>=6.2,<8`. `jobs.schema.json` gains `when.cron` and `env_from`. `jobs.py` gains a `Cron` type. `openspec/specs/drivers/spec.md` gains the new shape and two `Decisions` rows (dependency, data format). Any environment choice but option 2 needs no change in `factory/`. `docs/guide.html` shows both. The issue spec is the GitHub issue that this ADR names in its `Source`.

## Source

Owner answers in chat, 2027-01-01: cron syntax for `when` (asked); the `croniter` dependency over a hand-written parser (chosen); a backup of `jobs.yaml` (asked, handled outside the factory in a private git repo, not part of this ADR); one environment file in place of many (asked, with `~/.env.sh` named). Facts: `factory/launcher/pyproject.toml` declares `requires-python >=3.10`; PyPI lists croniter 7.0.0 at `>=3.9`, 8.0.0 and 8.0.1 at `>=3.11`, MIT licensed, one dependency (`python-dateutil`); `~/.env.sh` does not exist and `~/.config/env.sh` does; a clean `zsh -c` that sources it gives the four keys; `env.sh` sets `ANTHROPIC_AUTH_TOKEN` through `useprofile` and not as a line; `factory/launcher/factory_launcher/jobs.py` `_latest_slot` and `decide`; `openspec/specs/drivers/spec.md` "Scheduled jobs".
