Goal: build the five approved round 2 specs (#423 to #427) in parallel lanes and land them under one adversarial review.

- [ ] R2-1 (#427): plugin tasks run through the engine with `plugin_dir`, a failed hook is an event, `hook_timeout_minutes` is read, the summary names an unreadable `plugin-hashes.json`. Files: `engine.py`, `plugin_runner.py`, `plugins.py`, `summary.py`, their tests, `workflows-and-plugins` and `worker-adapters` specs. subagent. Waits on: nothing.
- [ ] R2-2 (#423): `factory gc` prints orphans, intake moves processed Markdown requests, `factory doctor` checks the OpenSpec pin, the port-holder test. Files: `housekeeping.py`, `intake.py`, `cli.py`, `kit.py`, their tests, `housekeeping`, `intake-and-triage`, `kit-and-configuration` and `dashboard` specs. subagent. Waits on: nothing.
- [ ] R2-4 (#425): winston-wolf's missing-ref exit code, worktree-code test, and failed fetch in the message. Files: `.claude/skills/winston-wolf/`, `winston-wolf` spec. subagent. Waits on: nothing.
- [ ] R2-3 (#424): every stop kind writes a valid decision file; a crash before `blocked_answer_applied` converges. Files: `engine.py`, `decisions.py`, their tests, `human-stops` spec. subagent. Waits on: R2-1 (shares `engine.py`).
- [ ] R2-5 (#426): workers get the MCP servers their stage's skills name. Files: `engine.py`, `gates.py`, `skills.py`, adapters, their tests, `worker-adapters` spec. subagent. Waits on: R2-3 (shares `engine.py`).
- [ ] Merge the lanes, run the engine and scripts suites, one adversarial review, deliver. inline: it joins the lanes. Waits on: all five.
