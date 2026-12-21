---
module: 15
build_wave: "3"
---
# dashboard Specification

## Purpose
One local Python server, started with `factory dashboard`, serves the dashboard page: a plain HTML page in phase 1a, the prebuilt React bundle in phase 1b (owner decision, 2026-11-15). It reads every run's files in the factory home directly and refreshes every 5 seconds. Its writes go through the same engine functions the CLI uses.

## Requirements

### Requirement: Runs from two repos with different kit versions show on one page
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Runs from two repos with different kit versions show on one page
- **CRITERION:** Runs from two repos with different kit versions show on one page. (test: factory/launcher/tests/server/test_api_state.py::test_runs_from_two_repos_on_different_kits_show_on_one_page)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/server/test_api_state.py::test_runs_from_two_repos_on_different_kits_show_on_one_page` passes
- **Test:** factory/launcher/tests/server/test_api_state.py::test_runs_from_two_repos_on_different_kits_show_on_one_page

### Requirement: A new run appears within one refresh with no API call; an archived run disappears
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A new run appears within one refresh with no API call; an archived run
- **CRITERION:** A new run appears within one refresh with no API call; an archived run disappears. (test: factory/launcher/tests/server/test_page_ui.py::test_a_new_run_appears_on_the_next_refresh_and_an_archived_run_disappears)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/server/test_page_ui.py::test_a_new_run_appears_on_the_next_refresh_and_an_archived_run_disappears` passes
- **Test:** factory/launcher/tests/server/test_page_ui.py::test_a_new_run_appears_on_the_next_refresh_and_an_archived_run_disappears

### Requirement: With 500 runs, a refresh re-reads only the run files that changed
The module SHALL meet the criterion named in the scenario below.

#### Scenario: With 500 runs, a refresh re-reads only the run files that changed
- **CRITERION:** With 500 runs, a refresh re-reads only the run files that changed. (test: factory/launcher/tests/server/test_api_state.py::test_with_500_runs_a_refresh_rereads_only_changed_files)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/server/test_api_state.py::test_with_500_runs_a_refresh_rereads_only_changed_files` passes
- **Test:** factory/launcher/tests/server/test_api_state.py::test_with_500_runs_a_refresh_rereads_only_changed_files

### Requirement: A run whose repo was deleted shows as repo missing and can still be opened
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A run whose repo was deleted shows as repo missing and can still be op
- **CRITERION:** A run whose repo was deleted shows as repo missing and can still be opened. (test: factory/launcher/tests/server/test_api_state.py::test_a_run_whose_repo_was_deleted_shows_as_repo_missing_and_opens)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/server/test_api_state.py::test_a_run_whose_repo_was_deleted_shows_as_repo_missing_and_opens` passes
- **Test:** factory/launcher/tests/server/test_api_state.py::test_a_run_whose_repo_was_deleted_shows_as_repo_missing_and_opens

### Requirement: Run detail shows repo, worktree, task worktrees, branch and source paths, each copyable
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Run detail shows repo, worktree, task worktrees, branch and source pat
- **CRITERION:** Run detail shows repo, worktree, task worktrees, branch and source paths, each copyable. (test: factory/launcher/tests/server/test_page_ui.py::test_run_detail_copy_buttons_copy_each_path)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/server/test_page_ui.py::test_run_detail_copy_buttons_copy_each_path` passes
- **Test:** factory/launcher/tests/server/test_page_ui.py::test_run_detail_copy_buttons_copy_each_path

### Requirement: Needs you lists every attention item across repos, with Open page and Copy path for decisions
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Needs you lists every attention item across repos, with Open page and 
- **CRITERION:** Needs you lists every attention item across repos, with Open page and Copy path for decisions. (test: factory/launcher/tests/server/test_page_ui.py::test_needs_you_lists_every_item_with_open_page_and_copy_path)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/server/test_page_ui.py::test_needs_you_lists_every_item_with_open_page_and_copy_path` passes
- **Test:** factory/launcher/tests/server/test_page_ui.py::test_needs_you_lists_every_item_with_open_page_and_copy_path

### Requirement: (1b) Submit on a decision page records the answer through the launcher and the run resumes. In 1a the page sho
The module SHALL meet the criterion named in the scenario below.

#### Scenario: (1b) Submit on a decision page records the answer through the launcher
- **CRITERION:** (1b) Submit on a decision page records the answer through the launcher and the run resumes. In 1a the page shows the command only. (test: `factory/launcher/tests/server/test_decision_submit.py` covers the page's Submit, the error code and the answer written by the real engine CLI; live check 2026-12-15 on run `dashboard-resume-check-tidy-the-readme-g-6mnln` (plaktoz/test-adapters, triage decision, packet `e1ce4dc2`): a POST with the session token to the reinstalled LaunchAgent server's `/api/runs/<id>/decide` with `D1=chore` returned `ok` and `started_pid`, the engine wrote `triage_answered` (workflow `chore`) and started the `implement` stage 3 seconds later, so the run resumed. The earlier 2026-12-14 attempt failed with `launcher.failed` (issue #328, fixed by PR #332). Left: the resumed run then blocked in `implement` because the agent's PATH has no `claude` (`claude: binary 'claude' not found`), a separate gap for the agent's environment)
- **WHEN** the module is built
- **THEN** this criterion is met
- **Test:** none, because tested in `factory/launcher/tests/server/test_decision_submit.py`: the served page's Submit posts the picks with the session token to `/api/runs/<id>/decide` (headless Chrome, fetch stubbed), a shown error code appears inline, the decision file is answered by the real engine CLI and an engine start is requested (the start is a recorder, the launcher is an in-process CLI call, not a subprocess); not tested: the run resuming on a real engine process, the subprocess launcher, and a Submit against a running server, which needs module 16 end to end

### Requirement: The page refreshes every 5 seconds without a manual click; Show JSON displays the document in use
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The page refreshes every 5 seconds without a manual click; Show JSON d
- **CRITERION:** The page refreshes every 5 seconds without a manual click; Show JSON displays the document in use. (test: factory/launcher/tests/server/test_page_ui.py::test_the_page_polls_the_state_every_five_seconds_without_a_click, ::test_show_json_displays_the_document_in_use)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/server/test_page_ui.py::test_the_page_polls_the_state_every_five_seconds_without_a_click` passes
- **Test:** factory/launcher/tests/server/test_page_ui.py::test_the_page_polls_the_state_every_five_seconds_without_a_click

### Requirement: Run detail shows token totals by observed model, repo and day, and says so when none are recorded
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Run detail shows token totals by observed model, repo and day, and say
- **CRITERION:** Run detail shows token totals by observed model, repo and day, and says so when none are recorded. (test: factory/launcher/tests/server/test_pages_and_writes.py::test_run_detail_returns_token_totals_by_model_repo_and_day, ::test_a_run_with_no_attempts_has_empty_usage_groups, ::test_the_page_renders_each_usage_group_and_the_empty_state; the page's rendering was also driven once in a headless browser against a real server, not as a repeatable UI test)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/server/test_pages_and_writes.py::test_run_detail_returns_token_totals_by_model_repo_and_day` passes
- **Test:** factory/launcher/tests/server/test_pages_and_writes.py::test_run_detail_returns_token_totals_by_model_repo_and_day

### Requirement: A request with no token, a wrong token, a foreign `Host` or a foreign `Origin` is refused with HTTP 403 and ch
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A request with no token, a wrong token, a foreign `Host` or a foreign 
- **CRITERION:** A request with no token, a wrong token, a foreign `Host` or a foreign `Origin` is refused with HTTP 403 and changes nothing. (test: factory/launcher/tests/server/test_security.py::test_no_token_wrong_token_foreign_host_or_foreign_origin_is_403_and_changes_nothing)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/server/test_security.py::test_no_token_wrong_token_foreign_host_or_foreign_origin_is_403_and_changes_nothing` passes
- **Test:** factory/launcher/tests/server/test_security.py::test_no_token_wrong_token_foreign_host_or_foreign_origin_is_403_and_changes_nothing

### Requirement: A restart keeps the session token, and `--rotate-token` or an untrusted file ends old links
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A restart keeps the session token
- **CRITERION:** A dashboard restarted with a readable 0600 `dashboard.json` accepts the token the earlier start printed; after `factory dashboard --rotate-token`, or when the file's mode is wider than 0600 or it holds no `token`, the old token gets HTTP 403. (test: factory/launcher/tests/server/test_token_kept.py::test_a_second_start_keeps_the_token_and_the_old_link_still_works)
- **WHEN** the dashboard is started twice against the same `$FACTORY_HOME`
- **THEN** `factory/launcher/tests/server/test_token_kept.py` passes: a request with the first start's token gets 200 on the second start, and 403 after a rotate (`test_a_rotate_ends_the_old_token`), with a file wider than 0600 (`test_a_file_wider_than_0600_is_not_trusted_and_its_token_is_replaced`) or with no usable token (`test_a_file_with_no_usable_token_is_replaced`)
- **Test:** factory/launcher/tests/server/test_token_kept.py::test_a_second_start_keeps_the_token_and_the_old_link_still_works

### Requirement: `factory dashboard status` reports the server, and removes a stale `dashboard.json`; `doctor` warns about one
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `factory dashboard status` reports the server, and removes a stale `dashboard.json`
- **CRITERION:** `factory dashboard status` reports "running" with the pid and port when the pid in `dashboard.json` is alive and its port accepts a connection; otherwise it exits 1 with `dashboard.not_running`, removes the file, and says so. `factory doctor` warns about a `dashboard.json` that names no running dashboard, and does not remove it. (test: factory/launcher/tests/test_dashboard_status.py::test_status_says_not_running_and_removes_a_file_whose_pid_is_dead)
- **WHEN** `factory dashboard status` runs, or `factory doctor` runs with a stale file
- **THEN** the status and the doctor check match the rule above. Known limit: `status` checks that the pid is alive and the port accepts a connection, so a pid reused by another program that also listens on that port reads as "running"; the check does not ask the server for its token or its name
- **Test:** factory/launcher/tests/test_dashboard_status.py (eight tests, including a live pid whose port does not answer, a file with no pid after a clean stop, and the doctor warning that leaves the file in place)

### Requirement: `factory dashboard install` and `remove` keep the server running on macOS; Linux is not in scope
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `factory dashboard install` writes a LaunchAgent that keeps the server running
- **CRITERION:** `factory dashboard install` writes `~/Library/LaunchAgents/com.factory.dashboard.plist` with `RunAtLoad` and `KeepAlive`, whose `ProgramArguments` are the `factory` command (or this interpreter with `-m factory_launcher` when `factory` is not on PATH) followed by `dashboard --port <n>`, with no `--detach`, so the foreground server runs on the configured port, and loads it with `launchctl`; `factory dashboard remove` unloads and deletes it. The agent gets its login from a small launch script that loads `~/.config/env.sh` before the server starts (decision `2026-12-15-dashboard-agent-login`); `install` writes it to `<factory home>/bin/dashboard-launch`, and it exports every name the file sets, then starts the server; a missing env file is reported on stderr and the server still starts. (test: factory/launcher/tests/test_dashboard_launchagent.py::test_the_agent_starts_through_a_launch_script_that_loads_the_env_file; checked live 2026-12-15: the agent's server process held all three `ANTHROPIC_*` variables, and a resumed run's `implement` attempt ended `ok` where it had failed with `Not logged in`). Linux is not in scope in phase 1: the command says so and exits 2. (test: factory/launcher/tests/test_dashboard_launchagent.py::test_the_plist_runs_the_foreground_server_with_run_at_load_and_keep_alive)
- **WHEN** the module is built and its tests run
- **THEN** the plist has `RunAtLoad` and `KeepAlive` and runs the foreground server; `remove` deletes it and stops the server. When the agent is not loaded, `bootout` fails and is ignored: `install` still writes the new file and `remove` still deletes the file, so neither stops on a missing agent. A `bootstrap` that fails after the file is written leaves the file in place and exits `config.invalid` with launchctl's message, so a rerun of `install` loads it again. A live `launchctl` load is not tested, so the restart-under-launchd check is not ticked (see the not-ticked line below)
- **Test:** factory/launcher/tests/test_dashboard_launchagent.py (nine tests with a recording launchctl runner: the plist, install and reinstall order, remove, Linux refused, and the CLI shape). Not run: a real LaunchAgent load and a kill-then-restart under launchd, which needs the owner's machine state

#### Scenario: a taken port under the agent
- **CRITERION:** When another program holds the port, the agent's server exits with `dashboard.port_in_use` (the agent runs it in the foreground, so launchd sees the exit and applies its own back-off), and `factory doctor` names the port and the program holding it. (test: factory/launcher/tests/test_dashboard_status.py::test_doctor_names_the_program_that_holds_the_dashboard_port, commit ec8b55d; the server's exit is tested by `test_the_server_refuses_a_second_start_on_a_taken_port`; issue #250 edge case)
- **WHEN** the port is taken and the agent starts
- **THEN** the server exits with `dashboard.port_in_use`, and doctor names the holder
- **Test:** factory/launcher/tests/test_dashboard_status.py::test_doctor_names_the_program_that_holds_the_dashboard_port

#### Scenario: a killed dashboard is restarted by launchd
- **CRITERION:** After `factory dashboard install`, killing the server makes launchd start it again, and it answers within 10 seconds. (checked live 2026-12-14: `factory dashboard install`, then `kill -9` of the server; launchd started a new pid and port 8765 answered HTTP 200 after 5 s; not covered by the tests; issue #250 acceptance, step 3)
- **WHEN** the agent is loaded on macOS and the server is killed
- **THEN** a new pid answers on the port within 10 seconds
- **Test:** none, because it needs a real LaunchAgent load on the owner's machine

### Requirement: Scheduler health shows the last tick from `tick.json`, and warns after `stale_after_ticks` intervals without o
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Scheduler health shows the last tick from `tick.json`, and warns after
- **CRITERION:** Scheduler health shows the last tick from `tick.json`, and warns after `stale_after_ticks` intervals without one. (test: factory/launcher/tests/server/test_api_state.py::test_scheduler_health_shows_the_last_tick_and_warns_when_it_is_stale)
- **WHEN** the module is built and its tests run
- **THEN** `factory/launcher/tests/server/test_api_state.py::test_scheduler_health_shows_the_last_tick_and_warns_when_it_is_stale` passes
- **Test:** factory/launcher/tests/server/test_api_state.py::test_scheduler_health_shows_the_last_tick_and_warns_when_it_is_stale

## Design

# 15. Module: dashboard

Part of the [phase 1 design](../roadmap-phase-1/spec.md#module-map). Build wave: 3. Contracts and acceptance criteria are in this file; shared types are in [section 18](../shared-contracts/spec.md). Terms such as run, stage, task, attempt and rework are defined in the [glossary](../roadmap-phase-1/spec.md#2-glossary).

One local Python server, started with `factory dashboard`, serves the dashboard page: a plain HTML page in phase 1a, the prebuilt React bundle in phase 1b (owner decision, 2026-11-15). It reads every run's files in the factory home directly and refreshes every 5 seconds. Its writes go through the same engine functions the CLI uses.

**How the dashboard finds runs**

All run state is in the factory home, so the dashboard needs no registration and no call from the engine. It watches one folder: `$FACTORY_HOME/runs/<repo key>/<run id>/`.

1. Every 5 seconds the server lists the `run.json` files under `runs/`. It remembers each file's modification time and size, and re-reads with 6A `read_run` only files that changed, so a refresh stays cheap with hundreds of runs. It does not call `RunScanner.scan()`: that parses every `run.json` through `list_runs` on each call, and one unreadable file fails the whole scan. A file that cannot be read shows as an unreadable row.
2. A new run folder appears on the next refresh, and a folder archived by housekeeping disappears. There is nothing to register or clean up.
3. Each run shows its repo key and the paths from `run.json` (repo, worktree, task worktrees, branch, source), each with a Copy button. The server never reads repos or worktrees.
4. A run whose repo is gone shows as "repo missing": still readable, but it can't be resumed, and housekeeping archives it.
5. Scheduler health comes from `tick.json` in the factory home.

An OS file watcher could replace polling later, but polling stays the default because it behaves the same on every OS.

**Views**

- **Overview:** counters (running, Needs you, blocked, conflict warnings, done today) and runs grouped by repo.
- **Needs you:** every attention item across repos, oldest first. A decision item has Open page and Copy path buttons; a blocked run has its action buttons.
- **Run detail:** the stage strip with rework loops, tasks with status and attempts, log tail, notes, failure panel, decisions, usage, merge result and conflict signals.
- **Decision page:** the generated HTML file, served as is ([module 11](../human-stops/spec.md)).
- **Usage:** token totals by observed model, repo and day.
- **Show JSON:** the exact document the page is rendering.

**API**

| Method and path | Does |
| --- | --- |
| `GET /api/state.json` | Every run in the factory home, with attention items, conflict signals and the last tick |
| `GET /api/runs/<id>` | One run: request, run, paths, tasks, decisions, merge result, summary |
| `GET /api/runs/<id>/tasks/<task>/log` | Last 200 lines of `worker.log` |
| `GET /runs/<id>/decisions/<stage>.<n>.html` | The decision page, with a content security policy header |
| `POST /api/runs/<id>/decide` | Records an answer with its packet hash through the launcher, which starts an engine if none holds the lock |
| `POST /api/runs/<id>/note` | Queues a note |
| `POST /api/runs/<id>/retry`, `goto`, `skip`, `abort` | Blocked-run actions |

**Rules**

- The server binds to localhost and rejects any request whose `Host` is not the configured dashboard address, and any `POST` whose `Origin` is not the dashboard itself, so a web page in your browser cannot send commands to it.
- **Session token.** At start the server uses a random token (kept from the last start when it is trusted, below; otherwise new), stores it with its pid and port in `$FACTORY_HOME/dashboard.json` (mode 0600; workers run as the same user, so the factory-home deny-read rule in [module 9](../worker-adapters/spec.md) is what keeps them out, and the residual risk there applies), and `factory dashboard` prints and opens `http://127.0.0.1:8765/?token=...`. The page keeps the token in memory and sends it on every API call; the server refuses any `/api` or decision-page request without it. **The token is kept across restarts** (owner decision `2026-12-03-dashboard-keeps-its-token`): at start the server reuses the token already in `dashboard.json` and makes a new one only when the file has none or cannot be read, so a link posted on an issue keeps working after a restart. A file that is not valid JSON, has no `token` string, or whose mode is wider than 0600 is not trusted: the server makes a new token, rewrites the file at 0600, and prints that old links no longer work. A token that may have been read by another user is never reused. `factory dashboard --rotate-token` makes a new token and writes it to the file, which ends every old link. A stop (`Running.close`) keeps the token in `dashboard.json` and drops the pid and port, so nothing reads the file as a live server. Built: `serve.start` and `serve.kept_token` (tests: `tests/server/test_token_kept.py`, `tests/test_dashboard_token_flags.py`).
- A decision page served by the dashboard gets the token injected when it is served, never saved in the file on disk. Opened from disk, the page still shows the command and cannot submit.
- It has no user accounts. Do not expose it beyond your machine without an authenticating proxy.
- It reads only these files under `$FACTORY_HOME/runs/`: `request.json`, `run.json`, `task.json`, `events.jsonl`, `usage.jsonl`, `decisions/*.yaml`, `decisions/*.html`, `merge.json`, `summary.md` and `worker.log`. JSON and YAML are validated against their schemas and rejected if invalid. Every reader of `events.jsonl`, the dashboard included, skips or ignores `run_snapshot` events; only the rebuild in module 6 reads them.
- It never reads repos or worktrees.
- A run is stale when `lock_status` reports stale, the same rule the tick uses. A heartbeat older than 2 minutes on a live lock shows as "not responding", for display only.
- Finished runs older than `show_finished_days` (default 7) are hidden from the overview until housekeeping archives them.
- In phase 1 the server and all repos are on one machine.
- The browser tab title shows the Needs you count, and an optional browser notification fires when it rises while the page is open.

The wireframe below shows the overview layout. Visual design comes later.

*Overview layout (wireframe, text form)*

| Repo | Task | Stage | Status | Updated |
| --- | --- | --- | --- | --- |
| payments-api | Expired token login bug | fix | running | now |
| payments-api | Refund endpoint | architecture | awaiting approval | 3 min |
| web-portal | SSO options research | gather | running | now |
| infra-tools | Patch report | build | stale | 95 min |

Counters above the table: Running, Needs you, Blocked, Conflict warnings, Done today. Buttons: Show JSON. The page reads the same JSON that Show JSON displays (`GET /api/state.json`); runs are found by `RunScanner` under `$FACTORY_HOME/runs/`.

**Module contract: 15 Dashboard**

- **Depends on:**
  - 6A: `factory_home`, `find_run`, `read_run`, `read_events`, `lock_status` (not `RunScanner`; see step 1 above)
  - 11: the decision page files
  - 12: `tail_log`
  - 14: `summarize`
  - 16: the launcher, called as `factory <command> --json` for every write
- **Writes:** nothing; every change goes through the launcher.
- **CLI it backs:** `dashboard [--port 8765] [--detach] [--rotate-token]`, `dashboard status`, and `dashboard install | remove` (macOS only). `status` exits 0 when running and 1 with `dashboard.not_running` otherwise; `install` and `remove` exit 0, and 2 on Linux.

The server is part of the machine launcher, not a repo's kit. It reads files directly, accepting schema major versions N and N-1, so repos on older kits still show. For writes it calls the launcher, so each repo's own engine version applies the change, and it returns the CLI's JSON result to the page.

| Endpoint | Calls | Returns |
| --- | --- | --- |
| `GET /api/state.json` | The server's run index: a listing of `run.json` files, then `read_run` for changed runs (not `RunScanner.scan`, see "How the dashboard finds runs") | All runs, attention items, signals, last tick |
| `GET /api/runs/<id>` | `find_run`, `read_run`, decision files, `merge.json`, `summary.md` | One run, with its paths |
| `GET /api/runs/<id>/tasks/<task>/log` | `tail_log` | Text |
| `GET /runs/<id>/decisions/<stage>.<n>.html` | The file | The page, with a content security policy header |
| `POST /api/runs/<id>/decide` | `factory decide <id> --packet ... --json` | CLI JSON |
| `POST /api/runs/<id>/note` | `factory note <id>/<task> ... --json` | CLI JSON |
| `POST /api/runs/<id>/retry` (`goto`, `skip`, `abort`) | `factory retry <id> --json` and so on | CLI JSON |

- **Run and test:** API tests `pytest factory/launcher/tests/server` against fixture run folders; UI tests against the same fixtures, run as `factory/launcher/tests/server/test_page_ui.py`: headless Chrome loads the real `factory/dashboard/index.html` with a stub `fetch` and clipboard (no Playwright, so no new dependency), and the tests skip when Chrome is absent; `factory dashboard --port 8765`.
- **Errors:** a missing or invalid file shows as an unreadable row. Bad API input gets HTTP 400 with the reason. A port already in use fails fast. A failed CLI call returns its JSON error to the page. A state request that does not answer within 10 seconds is given up: the warning shows "Cannot reach the dashboard (no answer within 10 s, or the connection failed)", and the rows already on screen stay (owner decision, 2026-11-24). The page does not blank the rows.

Acceptance criteria:



## Decisions

A row changes only through a new `proposed` ADR in `docs/adr/`. To read a folded ADR in full, see `docs/adr/README.md`; the Id cell is the file name without `.md`.

| Rule | Why | Not chosen | Id |
| --- | --- | --- | --- |
| Dashboard writes need a per-session token, a `Host` check and an `Origin` check. | The owner's reason is not recorded. | No other option is recorded. | `2026-11-14-dashboard-writes-need-token-host-and-origin` (D5) |
| The dashboard keeps its session token across restarts, in `dashboard.json` (mode 0600), and makes a new one only on `factory dashboard --rotate-token` or when the file has none. | A link posted on an issue went dead on 2026-11-29 when nothing was listening on port 8765 (issue #250). The dashboard listens only on this machine and keeps state in local files, so a 0600 token file has the same trust as the rest of the install. | `one-time-code` (no long-lived secret, but a link alone does not open a run, and it needs the most new code); `print-the-url` (smallest change, but every posted link goes stale on restart). | `2026-12-03-dashboard-keeps-its-token` (D1 persisted-token, owner decision 2026-12-03) |
| Phase 1a ships the plain HTML page with a usage view. The React bundle moves to phase 1b. | The pilot is read-only and the engine path matters more. React can follow in 1b without redoing the server. | `build-react-now` (no React source exists); `plain-page-for-good` (drop React from the spec). | `2026-11-15-dashboard-plain-page-in-phase-1a` (D2, owner decision 2026-11-15) |
