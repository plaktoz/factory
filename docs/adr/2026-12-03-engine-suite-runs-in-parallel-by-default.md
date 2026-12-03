---
scope: repo
repo: factory
topic: engine-suite-runs-in-parallel-by-default
status: proposed
supersedes: [2026-11-21-run-the-engine-suite-with-pytest-xdist]
---

# The engine suite runs in parallel by default

## Decision

Whether `pytest` in `factory/engine` should run with `-n auto` by default. Recommended: yes, with a serial escape (`-p no:xdist` or `-n 0`). If the owner accepts, `[tool.pytest.ini_options]` gains `addopts = "-n auto"`, and the row in `docs/process.md` changes from "the default run stays serial" to "the default run is parallel".

## Context

Measured on 2026-12-03 on a 10-core machine, on `main` at `1320333` plus one docs commit.

- **Serial:** four full runs on one core took 1154 s, 1160 s, 1174 s and 1390 s (19 to 23 minutes) for 1442 to 1686 tests.
- **Parallel:** `-n auto` took 301.6 s (5 minutes 1 second) for 1697 passed, 3 skipped and 1 expected failure. Serial gave the same 3 skipped and 1 expected failure on the nearest tree (1686 passed), so no test hid behind parallelism.
- **The row this changes** says "The default run stays serial. Owner instruction, 2026-11-21", measured then at 388.6 s serial and 148.5 s with `-n 8`. The suite has since grown about 4 times in serial time.
- **Why serial was chosen** is not recorded in the row beyond "owner instruction". A parallel run needs each test to use its own temporary folders and ports. The 1697 tests passed in parallel, so none depends on a shared one today. A new test that does would fail only in parallel.

## Options considered

1. **Parallel by default, serial on request (recommended).** For: a session gets a full result in 5 minutes, not 20. Against: a test that shares state fails only in parallel and is harder to debug. Output order differs between runs.
2. **Keep serial, document `-n auto` (today).** For: no change; failures are reproducible by order. Against: sessions pay 20 minutes per full run, or forget the flag.
3. **A separate command (`scripts/test`) that adds `-n auto`.** For: pytest's own default stays serial. Against: one more thing to know, and an agent that types `pytest` still gets the slow run.

## Why

The measured cost of the serial default has grown to 20 minutes, and the parallel run gives the same result in 5. A shared-state test would have shown up as a failure in this run, and none did.

## Consequences

- `docs/process.md`: the xdist row is replaced, and the superseded id is named.
- `factory/engine/pyproject.toml`: `addopts`. One line.
- A test that needs serial order carries a marker and runs with `-n 0`. None exists today.
- Not built by this ADR: the change itself, which is a task after the owner decides.

## Source

Written on 2026-12-03 by a session, after the owner asked to streamline the goal work and finish faster. The timings are from `/tmp/e1-full.log`, `/tmp/e11-full.log`, `/tmp/e3-full.log`, `/tmp/spec-full.log` and `/tmp/xdist.log`, which are not kept in the repo.
