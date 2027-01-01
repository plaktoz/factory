# plaktoz/jobs-step

Goal: each `factory tick` starts the commands in `~/.factory/jobs.yaml` that are due, one process per job, in its own folder (#530).

- [x] 1. Schemas `factory/schemas/jobs.schema.json` and `job-state.schema.json`. Files: those two. inline: the data shape every other box reads. Waits on: nothing. (commit 92f24f1)
- [x] 2. `factory_launcher/jobs.py`: load and check `jobs.yaml` into `Job`, the pure `decide(job, state, now)` slot rule, read and write the state file. Tests `tests/test_jobs.py` with `FakeClock`. Files: those two. subagent. Waits on: 1. (test: test_jobs.py, 25 tests; commit ee784e4)
- [x] 3. `factory_launcher/jobrun.py`: the wrapper that takes the job's lock, checks the slot again, runs the command with a timeout, writes state, notifies. Tests `tests/test_jobrun.py`. Files: those two, the marker lists. subagent (same as 2: it imports `jobs.py`). Waits on: 2. (test: test_jobrun.py; commit ee784e4; real tick run on a scratch home, 2027-01-01)
- [x] 4. Call the jobs pass first in `tick.tick`, add `jobs_started` to `TickReport`. Files: `tick.py`, `tests/test_tick.py`. inline: ten lines. Waits on: 2. (test: test_tick.py jobs tests; commit 42f5930)
- [x] 5. Spec: a jobs section and one criterion per #530 acceptance line in `openspec/specs/drivers/spec.md`. Files: that file. inline: records the built behaviour. Waits on: 2 to 4. (criteria.py: 27 ticked, 0 open)
- [x] 6. Suite, adversarial review, integration-branch pull request. inline. Waits on: 5. (launcher suite 359 passed; adversarial review below)
