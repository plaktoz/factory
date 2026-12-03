# roadmap-phase-1 Specification

## Purpose
The phase 1 module map, glossary, build waves and phase split. This is reference material, so each requirement names what the file holds, and its content is kept verbatim in the Design section.

## Requirements

### Requirement: The content is kept in this spec
The spec SHALL hold the reference content of `docs/design/phase-1.md`, unchanged, under the Design section below.

#### Scenario: The content is present
- **WHEN** the spec is read
- **THEN** every section of `docs/design/phase-1.md` appears under Design
- **Test:** none, because this is reference material with no behavior to test

## Design


Nov 14, 2026 · @gohleemarble

Phase 1 spec for a reusable software factory, organized by module. Each module states what it owns, its files, its rules, and which parts run without an LLM.

This file is the overview: the route to the vision, decisions made, the glossary and the module map. Every module has its own file under `modules/`, and the cross-cutting sections are under `shared/`. Items moved out of phase 1 are in [phase-2.md](phase-2.md).

## 1. Overview

The factory is a reusable kit that turns a request into reviewed work through a deterministic Python engine. LLM workers do only the bounded tasks a workflow assigns them.

**Vision and principles**

They are in [`docs/vision.md`](../vision.md), which describes the end state and names no phase. This file is the route: what phase 1 builds. Its constraints, so a reader here has them:

- Phase 1 runs Claude on macOS and Linux; a repo may also choose Codex (owner decision 2026-11-24), whose remaining proofs are in [phase-2.md](phase-2.md) P2-1. Windows follows in phase 2.
- Minimal intrusion: a repo gets the `factory/` kit, the factory skills and a `.factory/` folder. An update replaces `factory/` and the skill shims only.
- Plugin-style workflows: stages adapt to the kind of work (bug fix, feature, new app, chore, research), and tasks inside a stage run in parallel.
- A workflow must pass with helpers off before native helpers are switched on ([module 9](modules/09-worker-adapters-and-governed-helpers.md)).

### Module map

| # | Module | Owns | Uses an LLM |
| --- | --- | --- | --- |
| 3 | [Kit and configuration](modules/03-kit-and-configuration.md) | Layout, settings, worktree root, upgrades | No |
| 4 | [Intake and triage](modules/04-intake-and-triage.md) | `request.json` from CLI, markdown and GitHub; workflow choice | Only when rules cannot classify |
| 5 | [Workflows and plugins](modules/05-workflows-and-plugins.md) | Workflow YAML, stages, gates, plugins | No |
| 6 | [Engine core](modules/06-engine-core.md) | 6A state store (state files, locks, run scanner); 6B engine loop (scheduler, lifecycle, recovery) | No |
| 7 | [Git and GitHub operations](modules/07-git-and-github-operations.md) | Branches, worktrees, checkpoints, merges, pull requests, issue updates | No |
| 8 | [Gates, error handling and rework](modules/08-gates-error-handling-and-rework.md) | Retries, routing back, blocked runs | No |
| 9 | [Worker adapters and helpers](modules/09-worker-adapters-and-governed-helpers.md) | Launching Claude, helper rules, logs, usage | The workers are the LLM |
| 10 | [Skills](modules/10-skills.md) | Stage-to-skill mapping, lockfile, overrides | Skills are worker instructions |
| 11 | [Human stops](modules/11-human-stops.md) | Decision files, attention items, notifications, resume | No |
| 12 | [Live view and steering](modules/12-live-view-and-steering.md) | Log tail, notes | No |
| 13 | [Delivery](modules/13-delivery.md) | Pull request, merge policy, sinks, run summary | No |
| 14 | [Token tracking](modules/14-token-tracking.md) | Usage records and reports | No |
| 15 | [Dashboard](modules/15-dashboard.md) | Server, run scanner, plain page (1a), React UI (1b) | No |
| 16 | [Drivers](modules/16-drivers.md) | CLI, router skill | The router skill runs inside a chat |
| 17 | [Housekeeping](modules/17-housekeeping.md) | Cleanup, archive, retention | No |
| 17A | [Language toolchains, lint and format](modules/17a-language-toolchains.md) | Toolchain profiles per language, detection, format and lint steps | No |

### Phase split

Phase 1 is delivered in two steps, and each step has a done line. **Phase 1a is done** when every integration box in [section 20](shared/20-dependencies-and-plan.md) tagged 1a, or tagged for no phase, is ticked, live runs included (owner decision 2026-11-26). **Phase 1b is done** when the boxes in section 20 tagged 1b are ticked too (the research run, and a decision submitted on the dashboard page resumes the right run). Which open module criteria also gate 1b is not settled: module files mark them in different ways ("phase 1b", "(1b)", "1b behavior") and about a dozen open criteria carry no marker, so no command lists them (`criteria.py` lists every open criterion, not by phase). The wave order in [section 20](shared/20-dependencies-and-plan.md) is the same for both; the split decides what each wave leaves out first. Phase 1b is built in this order (owner decision 2026-11-24): the feature workflow, practice packs and MCP, plugins and hooks, then dashboard writes.

| Area | Phase 1a (walking skeleton) | Phase 1b |
| --- | --- | --- |
| Harness | Claude, plus `CommandAdapter` and the fakes | Codex may be chosen (owner decision 2026-11-24): `harness: codex` builds the Codex adapter; its live proofs are open in P2-1 |
| Requests | CLI, markdown inbox and GitHub issues | - |
| Workflows | `_triage`, bug-fix, chore | feature, new-app, research |
| Gates, rework, human stops, notes, delivery, tokens, housekeeping | All | - |
| Merge policy | Chores auto-merge, the rest human review | More workflows added to `auto` from `history.jsonl` |
| Plugins | None | Plugins, hooks and `tasks_from` for plugins |
| MCP servers, practice packs | None | Both |
| Toolchains (17A) | Profile loader and the profiles the first target repos need. The spec names one: Python, because the pilot repo is Python ([phase 2](phase-2.md#p2-5-java-application-support), P2-5, "Why it moved": "the pilot repo is Python"; [P2-7](phase-2.md#p2-7-python-application-support) says the same); `plaktoz/test-adapters` is Python and Shell (checked 2026-11-26, GitHub's language list). Shell has no profile. A repo with no matching profile gets no test task, so a feature run there blocks on `gate.no_test_results` until it has a profile or the owner skips the gate ([module 5](modules/05-workflows-and-plugins.md), "A repo with no language profile"; [module 17A](modules/17a-language-toolchains.md), "Verify wiring"). Five profiles ship (`csharp`, `go`, `java`, `python`, `typescript` in `factory/languages/`) | The other shipped languages |
| Dashboard | A plain HTML page, read-only: overview, Needs you, run detail, usage, Show JSON. Answers go through `factory decide` and the other CLI commands | The React bundle replaces the plain page. Writes: Submit, notes, retry, goto, skip, abort |
| Operating systems | macOS and Linux | Windows is phase 2 |
| Pilot repo | One `factory`-labelled chore or bug-fix issue in `plaktoz/test-adapters`, human merge | Feature work, once the feature workflow lands |

*Diagram: Architecture: drivers, engine core, adapters, skills*

```mermaid
flowchart TB
  router["Router skill (chat)"] -->|calls only| cli["Engine CLI"]
  cli -->|only the engine starts tasks| core
  subgraph core["Engine core, no LLM calls"]
    direction LR
    wl["Workflow loader<br/>YAML and schemas"]
    sch["Scheduler<br/>tasks, caps, join"]
    gr["Gate runner<br/>cmd, schema, checks"]
    st["State<br/>stage, task status"]
  end
  wl --> trk["Tracker adapter<br/>file, GitHub issues"]
  sch --> wk["Worker adapters<br/>Claude; Codex by repo choice"]
  st --> sk["Skill resolution<br/>override, then locked upstream, then own"]
  wk --> wt["Task worktrees<br/>one per task, in parallel"]
```

*Diagram: Run lifecycle: request to merge, with the rework loop*

```mermaid
flowchart LR
  req["Request<br/>GitHub issue, markdown or CLI"] --> pick["Pick-up<br/>tick names the run and writes its state"]
  pick --> tri["Triage<br/>rules choose the workflow;<br/>worktree and branch created here"]
  tri --> stage["Each stage<br/>parallel tasks, gates, human stops"]
  stage --> gate{"Gates pass?"}
  gate -->|"no: rework with a feedback record"| stage
  gate -->|"yes, last stage"| del["Delivery<br/>pull request and merge policy"]
  del --> done["Merge and cleanup<br/>issue closed, clean worktree removed"]
```

Every request follows this path. A failed gate sends the run back to an earlier stage with a feedback record, and each such edge has a limit (`max` on its `on_fail` or `on_conflict`, for example `{goto: fix, max: 3}`). When the limit is used up, or a worker's retries run out, the run is **Blocked** and waits for a human ([module 6](modules/06-engine-core.md), "Statuses"; [module 8](modules/08-gates-error-handling-and-rework.md), errors). Two edges are different: a person's rework answer (`on_reject`) has no limit, because a person is in the loop each time, and an exhausted interruption limit (`max_interruptions`) fails that task, not the run. Human stops happen inside stages.

**Where a failure is specified.** A task that runs past its timeout (`timeout_minutes`, default 30, [module 5](modules/05-workflows-and-plugins.md)) is killed and recorded ([module 6](modules/06-engine-core.md), "Scheduler"), and a crash is recovered from the last checkpoint ("Lock and recovery"). A worker error starts a new attempt, up to `retries` for each task (default 2), and each error class (worker, infrastructure, gate, human) and its handling is in [module 8](modules/08-gates-error-handling-and-rework.md). A sandbox the OS refuses to start fails the attempt with `sandbox.unavailable`, and a settings file that is not JSON is refused before the worker starts ([module 9](modules/09-worker-adapters-and-governed-helpers.md), acceptance criteria and "Threat model and isolation"); a missing `srt` fails with `sandbox.srt_missing` ([section 18](shared/18-shared-contracts.md), "Error-code catalogue"). The tests replay these with a stub, and Linux is not yet verified. A configuration file that is not valid fails with `config.invalid`, naming the file and the form to write ([module 3](modules/03-kit-and-configuration.md)), and a request that is not usable fails with `intake.invalid`, marks the issue `factory:invalid` and creates no run ([module 4](modules/04-intake-and-triage.md)). Every code is in [section 18](shared/18-shared-contracts.md), "Error-code catalogue", including `git.auth_expired` for an expired GitHub login.

**Decisions made**

| Topic | Decision |
| --- | --- |
| Who owns the loop | Engine plus an interactive driver. Only the engine starts tasks; the router skill only calls the CLI. |
| Overlapping skills | One skill per stage, through `stages.map.yaml`. |
| Subagents | Engine plus native subagents, governed: declared, capped, logged and scope-checked. Claude Code has native subagents. |
| Skills | The factory writes its own headless skill for every stage. Upstream skills are reference only; they enter through `skills.lock` (empty by default) for plugins and overrides, with pinned refs and an allowlist. |
| Engine language | Python. |
| Dashboard | A plain HTML page in phase 1a; React, shipped as a prebuilt bundle, in phase 1b. The launcher serves either. It scans run files in the factory home and re-reads only those that changed. |
| State format | JSON for state, JSON Lines for logs, YAML for files people write. |
| Decision file | One YAML file per human stop, plus a generated HTML decision page that gives the CLI command. |
| Naming | One request is one run, named `<slug>-<5 chars>` with hyphens everywhere, such as `new-color-q1w2e`. |
| Markdown submissions | Several files submitted together form one run. |
| Read-only runs | Detached worktree; a branch only when delivering into the repo. |
| Worktree location | Configurable root, such as `/home/me/dev/worktree/<repo>/<run id>`. |
| Merge policy | Small chores auto-merge when every rule passes; everything else needs human review. |
| Live view | Live log plus notes delivered at checkpoints, by restarting the worker from `progress.md`. Resuming a harness session and takeover come after phase 1. |
| Notifications | Source channel plus the dashboard; chat webhook optional and off by default; answering by GitHub comment in phase 2. |
| Spend control | Budget caps are on hold (KIV). Token use is tracked per attempt instead. |
| Run state | One copy in the factory home, \~/.factory/runs/\<repo key>/\<run id>/, keyed by the repo's remote. Worktrees hold only a link file. |
| Lint and format | The engine formats once, after a task's worker has stopped, and gates on lint at each join. Repo hooks run on the join commit and before push; checkpoints skip them and never format, so files do not change under a running worker. |
| Plugins | Tasks can be skills, commands, scripts or Python functions; plugins are hash-locked when enabled. |
| MCP servers | Defined once per machine, allowed per stage in the repo config. |
| Run ownership | The engine holds an OS file lock for its whole life. A crash releases it, a sleeping machine does not. Heartbeats are for display only. |
| Kit per run | The kit and config are snapshotted from the base branch when a run is created, and the run uses only the snapshot. |
| Dashboard access | Localhost, Host and Origin checks, and a per-session token. |
| Worker isolation | Tool allowlist, scrubbed environment, no GitHub token, and Claude Code's own sandbox on for every worker: reads of secrets denied, writes allowed only to the worktree and `$FACTORY_TASK_DIR`. `doctor` runs a canary each time. The factory writes no sandbox wrapper of its own. Residual risk stated in [module 9](modules/09-worker-adapters-and-governed-helpers.md). |
| Operating systems | macOS and Linux in phase 1. Windows in phase 2. |
| Harnesses | Claude by default. A repo may choose Codex (`harness: codex`, owner decision 2026-11-24); its live proofs are open in [phase 2](phase-2.md) P2-1. The adapter contract stays harness-neutral, so Codex adds no workflow change. |
| Phases | Phase 1a is a walking skeleton; phase 1b adds the rest (see Phase split). |

### Shared sections

| # | Section | Holds |
| --- | --- | --- |
| 18 | [Shared contracts](shared/18-shared-contracts.md) | Package layout and ownership, shared types, conventions, CLI exit codes |
| 19 | [Error handling types](shared/19-error-handling-types.md) | The five handling types every module maps its failures onto |
| 20 | [Dependencies and plan](shared/20-dependencies-and-plan.md) | Dependency map, interface check, waves and integration tests |
| A | [Operator walkthrough](../operator-walkthrough.md) | From a clean machine to a merged fix |

## 2. Glossary

One word per idea, used the same way in the engine, the workflows, the CLI, the dashboard and this doc. The words job and card are retired.

| Term | Meaning | Do not call it |
| --- | --- | --- |
| Request | What you submit: CLI text, a GitHub issue, or one or more markdown files. Normalized into `request.json`. | ticket, card, task |
| Run | The execution of one request. One run has one worktree and, when it writes to the repo, one branch, both named `<slug>-<5 chars>`. | job, card |
| Workflow | The YAML definition of the stages for a kind of run, such as bug-fix or research. | pipeline |
| Stage | An ordered step of a workflow. It holds tasks, a join rule, gates and an optional approval. | phase, lane |
| Task | The unit of work inside a stage. Tasks in one stage can run in parallel. | job, step |
| Attempt | One worker session launched for a task. A retry or a restart makes a new attempt. | run |
| Retry | A new attempt of the same task after a worker error. | rework |
| Rework | Routing a run back to an earlier stage after a gate fails, with a feedback record. | retry |
| Feedback record | The failure details handed to the stage a run is routed back to. | error log |
| Blocked | A run status: retries or rework loops ran out and the run waits for a human. | failed (failed is final) |
| Worker | The headless LLM session that carries out an attempt, such as `claude -p`. | agent |
| Helper | A subagent a worker starts inside its own session, under the helper policy. | worker |
| Engine | The deterministic Python program that owns state, scheduling, gates and merges. It contains no LLM. | orchestrator |
| Adapter | Engine code for one worker (Claude, commands, fakes) or one tracker (file, GitHub). | driver |
| Driver | The way you operate the factory: the CLI or the router skill. | adapter |
| Skill | Instructions a worker follows for a stage, chosen through `stages.map.yaml`. | prompt |
| Plugin | A manifest that adds stages, tasks, gates or hooks to workflows without editing them. Its tasks can be skills, commands, scripts or Python functions. | extension |
| Gate | A deterministic check a stage must pass. | test (a test is one kind of gate) |
| Scorecard | An advisory result from the `revise-spec` skill: a 1 to 5 score per dimension and a recommendation (`ready`, `needs-changes`, `rework`). Not a gate or an approval. | review, approval |
| Human stop | Any point where the run waits for you: an approval, a decision, a blocked run, a merge review. | pause |
| Approval | A human stop with the options approve, rework and reject. | review (review is a stage) |
| Decision | Your answer at a human stop, recorded in `decisions/<stage>.<n>.yaml`, where n counts the visits to that stage. | `Decisions` row in the spec, written after approval (a `proposed` ADR while it waits) |
| Attention item | The dashboard entry for a human stop. Listed under Needs you. | alert |
| Checkpoint | A safe point with a WIP commit and `progress.md`. Restarts resume from here. | save |
| Note | A steering message you queue for a task, delivered at the next checkpoint. | comment |
| Heartbeat | A timestamp the engine refreshes every 10 seconds while it owns a run. It is for display; it never decides who owns a run. | ping |
| Stale | A run whose status is `running` but whose engine process is gone, so nobody holds its lock. | failed |
| Lock | The file naming the engine process that owns a run. The engine holds an OS file lock on it for as long as the process lives, so a crash releases it and a sleeping machine does not. | — |
| Usage record | One line in `usage.jsonl` per attempt: requested and observed model, tokens, start, end, repo, branch, worktree. | cost |
| Merge policy | The rules in `merge-policy.yaml` that decide auto-merge or human review. | approval |
| Sink | Where a run's result goes: pull request, document or issue comment. | output |
| Run summary | `summary.md`, the final document every run produces. | report (a research deliverable) |
| Worktree | A separate git working folder for a run or a task. | clone |
| Worktree root | The configured folder that holds worktrees, such as `/home/me/dev/worktree`. | workspace |
| Dashboard | The local web page that shows every run across repos. | console |
| Factory home | `$FACTORY_HOME`, default `~/.factory`: machine config and every run's state, worktrees, archives and logs. Runs sit under `runs/<repo key>/<run id>/`. | registry |
