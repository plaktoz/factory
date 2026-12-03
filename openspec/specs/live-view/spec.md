---
module: 12
build_wave: "2"
---
# live-view Specification

## Purpose
You watch any running task through its live log and steer it with notes, which the engine delivers at the next checkpoint. Workers stay headless, so results stay repeatable.

## Requirements

### Requirement: A queued note is pending until `mark_delivered`, then appears in every later prompt
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A queued note is pending until `mark_delivered`, then appears in every
- **CRITERION:** A queued note is pending until `mark_delivered`, then appears in every later prompt. (test: factory/engine/tests/notes/test_notes.py::test_a_queued_note_is_pending_until_delivered_then_appears_in_every_later_prompt checks the pending and delivered store; factory/engine/tests/engine/test_engine.py::test_a_queued_note_restarts_the_worker_and_is_marked_delivered queues a note while a worker runs, and checks the restarted attempt's `ctx.notes` holds it and `build_prompt` renders it; that assertion fails with the engine's `notes=notes.delivered_notes(...)` replaced by `[]`, checked 2026-11-26. The engine test reads one restarted attempt; a rework note reaches a prompt through the feedback record, test_human_rework_and_reject.py::test_a_rework_answers_notes_reach_the_next_prompt_of_the_stage_it_goes_back_to)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/notes/test_notes.py::test_a_queued_note_is_pending_until_delivered_then_appears_in_every_later_prompt` passes
- **Test:** factory/engine/tests/notes/test_notes.py::test_a_queued_note_is_pending_until_delivered_then_appears_in_every_later_prompt

### Requirement: A note with `--deny` makes the scope check fail on a later edit in that path
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A note with `--deny` makes the scope check fail on a later edit in tha
- **CRITERION:** A note with `--deny` makes the scope check fail on a later edit in that path. (test: factory/engine/tests/notes/test_notes.py::test_a_note_with_deny_makes_the_scope_check_fail_on_a_later_edit (queues a note, reads its deny through pending_notes, and the real check_scope_diff_paths fails the path; the test does the composition, and the engine glue that does it per run is module 6B))
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/notes/test_notes.py::test_a_note_with_deny_makes_the_scope_check_fail_on_a_later_edit` passes
- **Test:** factory/engine/tests/notes/test_notes.py::test_a_note_with_deny_makes_the_scope_check_fail_on_a_later_edit

### Requirement: A note for a done task is refused with a clear message
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A note for a done task is refused with a clear message
- **CRITERION:** A note for a done task is refused with a clear message. (test: factory/engine/tests/notes/test_notes.py::test_a_note_for_a_finished_task_is_refused_with_a_clear_message)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/notes/test_notes.py::test_a_note_for_a_finished_task_is_refused_with_a_clear_message` passes
- **Test:** factory/engine/tests/notes/test_notes.py::test_a_note_for_a_finished_task_is_refused_with_a_clear_message

### Requirement: `worker.log` has a running worker's output before the attempt ends, in each adapter
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `worker.log` has a running worker's output before the attempt ends, in
- **CRITERION:** `worker.log` has a running worker's output before the attempt ends, in each adapter. (test: factory/engine/tests/workers/test_claude_adapter.py::test_worker_log_has_the_output_while_the_worker_is_still_running_and_masks_it, factory/engine/tests/workers/test_codex_adapter.py::test_worker_log_has_the_agent_text_while_the_worker_is_still_running, factory/engine/tests/workers/test_command_adapter.py::test_worker_log_has_a_cmd_tasks_output_while_it_is_still_running; Claude's stdout is one result line, so only its stderr shows live)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/workers/test_claude_adapter.py::test_worker_log_has_the_output_while_the_worker_is_still_running_and_masks_it` passes
- **Test:** factory/engine/tests/workers/test_claude_adapter.py::test_worker_log_has_the_output_while_the_worker_is_still_running_and_masks_it

### Requirement: `tail_log` returns the last lines without reading the whole file into memory
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `tail_log` returns the last lines without reading the whole file into 
- **CRITERION:** `tail_log` returns the last lines without reading the whole file into memory. (test: factory/engine/tests/notes/test_notes.py::test_tail_log_returns_the_last_lines_without_reading_the_whole_file)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/notes/test_notes.py::test_tail_log_returns_the_last_lines_without_reading_the_whole_file` passes
- **Test:** factory/engine/tests/notes/test_notes.py::test_tail_log_returns_the_last_lines_without_reading_the_whole_file

## Design

# 12. Module: live view and steering

Part of the [phase 1 design](../roadmap-phase-1/spec.md#module-map). Build wave: 2. Contracts and acceptance criteria are in this file; shared types are in [section 18](../shared-contracts/spec.md). Terms such as run, stage, task, attempt and rework are defined in the [glossary](../roadmap-phase-1/spec.md#2-glossary).

You watch any running task through its live log and steer it with notes, which the engine delivers at the next checkpoint. Workers stay headless, so results stay repeatable.

1. The adapter writes the worker's output to `tasks/<id>/worker.log` while the task runs, about once a second, one complete line at a time. The dashboard shows the last 200 lines for each running task. A Claude task shows each message, tool call and tool result as it arrives ([module 9](../worker-adapters/spec.md), Live log). A tool call that prints nothing adds no line until it ends.
2. You send a note with `factory note <run>/<task> "text"` or the Add note box. The engine appends it to `notes.jsonl` as queued.
3. At the next checkpoint, the engine stops the worker and starts a new attempt. The new prompt carries `progress.md`, every delivered note and the scope reminder. Each restart counts toward `max_restarts`.
4. For a hard rule, add a deny path: `factory note <run>/<task> --deny "auth/**" "text"`. The scope check then fails any edit there, whether or not the worker follows the note.

- A restart ends any helper sessions, so helpers are started again from the ledger.
- A note restarts the worker with `progress.md`, the same path as crash recovery. Resuming the harness's own session with the note appended is not used in phase 1; an adapter can add it later without changing how notes are stored or delivered.
- Before a restart that delivers a note, the engine formats the task's files and makes a final WIP commit, so the restart loses no work.
- Notes are kept with the task artifacts for audit. `notes.jsonl` is append-only: a `queued` line holds `id`, `text`, `deny`, `by` and `ts`, and a later `delivered` line with the same `id` holds the attempt. Marking a delivered note again changes nothing.
- A run where notes were used is never auto-merged ([module 13](../delivery/spec.md)).
- A note waits for the next checkpoint, so set `checkpoint_every_minutes` short for risky tasks. Takeover on demand (pause, attach, hand back) is planned for later and needs no change to checkpoints.

**Module contract: 12 Live view and steering**

- **Depends on:** 6A: `task_dir`, `read_task`, `append_event`.
- **Writes:** `notes.jsonl`; events `note_queued`, `note_delivered`. A note's deny paths are stored with the note and applied to the task by 6B, so 7's scope check reads them from the task state. The restart itself is done by 6B.
- **CLI it backs:** `note`; the log tail for the dashboard.

```python
# notes.py
def queue_note(run_dir: Path, task_id: str, text: str, *, deny: list[str] | None = None,
               by: str) -> NoteRef                     # refuses a finished task: notes.task_finished
def pending_notes(run_dir: Path, task_id: str) -> list[Note]
def mark_delivered(run_dir: Path, task_id: str, note_ids: list[int], *, attempt: int) -> None
def delivered_notes(run_dir: Path, task_id: str) -> list[str]     # for the prompt, oldest first
def tail_log(path: Path, lines: int = 200) -> str
```

- **Run and test:** `pytest factory/engine/tests/notes`; `factory note <run>/<task> "text" --json`.
- **Errors:** a note for a finished task is refused. When the restart cap is reached, the note stays queued and 6B raises an attention item. A log parser failure keeps the raw output.

Acceptance criteria:
