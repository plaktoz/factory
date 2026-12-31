---
module: 4
build_wave: "2"
---
# intake-and-triage Specification

## Purpose
Every source is converted into the same `request.json` at pick-up, before the run is created, because the run's name needs the title. A triage stage then picks the workflow by rules, using an LLM only when the rules fail.

## Requirements

### Requirement: An inbox folder with three markdown files gives one run; a loose file gives one run; `add --files` gives one r
The module SHALL meet the criterion named in the scenario below.

#### Scenario: An inbox folder with three markdown files gives one run; a loose file 
- **CRITERION:** An inbox folder with three markdown files gives one run; a loose file gives one run; `add --files` gives one run. (test: factory/engine/tests/intake/test_intake.py::test_inbox_folder_of_three_files_gives_one_run, ::test_loose_markdown_file_gives_one_run, ::test_add_with_files_gives_one_run)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/intake/test_intake.py::test_inbox_folder_of_three_files_gives_one_run` passes
- **Test:** factory/engine/tests/intake/test_intake.py::test_inbox_folder_of_three_files_gives_one_run

### Requirement: A folder still receiving files is not picked up until 10 seconds without new files
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A folder still receiving files is not picked up until 10 seconds witho
- **CRITERION:** A folder still receiving files is not picked up until 10 seconds without new files. (test: factory/engine/tests/intake/test_intake.py::test_folder_still_receiving_files_waits_for_ten_quiet_seconds)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/intake/test_intake.py::test_folder_still_receiving_files_waits_for_ten_quiet_seconds` passes
- **Test:** factory/engine/tests/intake/test_intake.py::test_folder_still_receiving_files_waits_for_ten_quiet_seconds

### Requirement: The same source ref and body hash never creates a second run
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The same source ref and body hash never creates a second run
- **CRITERION:** The same source ref and body hash never creates a second run. (test: factory/engine/tests/intake/test_intake.py::test_same_source_ref_and_body_never_creates_a_second_run, ::test_a_duplicate_found_in_the_archive_is_skipped, ::test_the_same_ref_with_a_changed_body_never_starts_a_second_run_through_intake; a changed body on an active run logs `request_changed` and starts no run (test: ::test_a_changed_body_logs_request_changed_once))
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/intake/test_intake.py::test_same_source_ref_and_body_never_creates_a_second_run` passes
- **Test:** factory/engine/tests/intake/test_intake.py::test_same_source_ref_and_body_never_creates_a_second_run

### Requirement: A request with no title gets `factory:invalid` and a comment (GitHub) or `factory_error` (markdown), and no ru
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A request with no title gets `factory:invalid` and a comment (GitHub) 
- **CRITERION:** A request with no title gets `factory:invalid` and a comment (GitHub) or `factory_error` (markdown), and no run. (test: factory/engine/tests/intake/test_intake.py::test_github_request_without_title_is_labelled_and_creates_no_run, ::test_markdown_request_without_title_gets_factory_error_and_no_run)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/intake/test_intake.py::test_github_request_without_title_is_labelled_and_creates_no_run` passes
- **Test:** factory/engine/tests/intake/test_intake.py::test_github_request_without_title_is_labelled_and_creates_no_run

### Requirement: The run id is a hyphen slug plus 5 characters and never matches an existing branch or run folder
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The run id is a hyphen slug plus 5 characters and never matches an exi
- **CRITERION:** The run id is a hyphen slug plus 5 characters and never matches an existing branch or run folder. (test: factory/engine/tests/intake/test_intake.py::test_run_id_format_is_slug_then_five_characters, ::test_run_id_avoids_an_existing_branch, ::test_run_id_never_matches_an_existing_run_folder)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/intake/test_intake.py::test_run_id_format_is_slug_then_five_characters` passes
- **Test:** factory/engine/tests/intake/test_intake.py::test_run_id_format_is_slug_then_five_characters

### Requirement: A created run has request.json, run.json with its reserved paths, a run folder in the factory home and the `fa
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A created run has request.json, run.json with its reserved paths, a ru
- **CRITERION:** A created run has request.json, run.json with its reserved paths, a run folder in the factory home and the `factory:queued` label; its worktree, shims and branch appear only after triage. (test: factory/engine/tests/intake/test_intake.py::test_created_run_has_request_run_json_paths_and_the_queued_label, ::test_worktree_and_branch_are_not_created_until_triage, ::test_no_skill_shims_exist_before_triage_because_no_worktree_does)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/intake/test_intake.py::test_created_run_has_request_run_json_paths_and_the_queued_label` passes
- **Test:** factory/engine/tests/intake/test_intake.py::test_created_run_has_request_run_json_paths_and_the_queued_label

### Requirement: A request names its OpenSpec change and runbooks in its front matter; a plain name is accepted, a path or a ba
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A request names its OpenSpec change and runbooks in its front matter; 
- **CRITERION:** A request names its OpenSpec change and runbooks in its front matter; a plain name is accepted, a path or a bare string is refused, and a run written before the fields reads as one-shot. (test: factory/engine/tests/intake/test_intake.py::test_a_request_names_its_change_and_runbooks_from_its_front_matter, factory/engine/tests/intake/test_intake.py::test_a_change_id_must_be_a_plain_folder_name, factory/engine/tests/intake/test_intake.py::test_a_run_json_written_before_these_fields_still_reads)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/intake/test_intake.py::test_a_request_names_its_change_and_runbooks_from_its_front_matter` passes
- **Test:** factory/engine/tests/intake/test_intake.py::test_a_request_names_its_change_and_runbooks_from_its_front_matter

### Requirement: `triage_rules` follows the order explicit, label, front matter, keyword, and records `type_source`
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `triage_rules` follows the order explicit, label, front matter, keywor
- **CRITERION:** `triage_rules` follows the order explicit, label, front matter, keyword, and records `type_source`. (test: factory/engine/tests/intake/test_intake.py::test_explicit_type_wins_over_every_other_rule, ::test_a_type_label_wins_over_front_matter_and_keywords, ::test_front_matter_type_wins_over_keywords, ::test_keyword_rule_records_its_source_and_workflow)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/intake/test_intake.py::test_explicit_type_wins_over_every_other_rule` passes
- **Test:** factory/engine/tests/intake/test_intake.py::test_explicit_type_wins_over_every_other_rule

### Requirement: A `feature` request with an empty `runbooks` list resolves to workflow `feature-oneshot`, and one that names r
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A `feature` request with an empty `runbooks` list resolves to workflow
- **CRITERION:** A `feature` request with an empty `runbooks` list resolves to workflow `feature-oneshot`, and one that names runbooks resolves to `feature`. The type stays `feature`, and the type-resolved gate accepts the pair. A person's answer of `feature-oneshot` at a triage stop maps back to type `feature`. (test: factory/engine/tests/intake/test_intake.py::test_a_feature_request_that_names_no_runbook_resolves_to_the_one_shot_workflow, ::test_a_feature_request_that_names_runbooks_resolves_to_the_planned_workflow, ::test_the_other_types_are_unchanged_by_the_one_shot_rule, ::test_the_one_shot_workflow_loads_and_the_type_resolved_gate_accepts_it, ::test_workflow_for_names_the_one_shot_workflow_only_for_a_feature_with_no_runbook; factory/engine/tests/engine/test_engine.py::test_a_person_can_choose_the_one_shot_feature_workflow_at_a_triage_stop)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/intake/test_intake.py::test_a_feature_request_that_names_no_runbook_resolves_to_the_one_shot_workflow` passes
- **Test:** factory/engine/tests/intake/test_intake.py::test_a_feature_request_that_names_no_runbook_resolves_to_the_one_shot_workflow

## Design

# 4. Module: intake and triage

Part of the [phase 1 design](../roadmap-phase-1/spec.md#module-map). Build wave: 2. Contracts and acceptance criteria are in this file; shared types are in [section 18](../shared-contracts/spec.md). Terms such as run, stage, task, attempt and rework are defined in the [glossary](../roadmap-phase-1/spec.md#2-glossary).

Every source is converted into the same `request.json` at pick-up, before the run is created, because the run's name needs the title. A triage stage then picks the workflow by rules, using an LLM only when the rules fail.

| Source | How it arrives | How it is picked up |
| --- | --- | --- |
| CLI | `factory add "title" --type bug --body file.md` | Immediately |
| Markdown | A file dropped in `.factory/inbox/` | `factory sync` or `factory watch` |
| GitHub issue | An open issue with the `factory` label (at most 200 are read per sync; when `gh` returns 200, `sync` writes `sync_limit_reached` to the intake log, see below and module 7, Read GitHub requests) | `factory sync` or `factory watch`, via `gh issue list` |

```json
{
  "schema_version": 1,
  "request_id": "gh-42",
  "source": {"type": "github", "ref": "owner/payments-api#42", "title": "Login fails on expired token",
             "body": "Steps to reproduce...", "labels": ["bug"], "author": "alice", "files": []},
  "body_sha": "c91e07",
  "repo": "payments-api",
  "title": "Login fails on expired token",
  "type": null,
  "type_source": null,
  "priority": "high",
  "acceptance": ["Expired token returns 401 with a refresh hint"],
  "change": null,
  "runbooks": []
}
```

`change` and `runbooks` (E3, `feature-openspec.md` section 6) are read from the front matter the same way. `change` is a plain folder name under `openspec/changes/`, and `runbooks` is a list of runbook names. A request that names no runbook is one-shot. A malformed value is refused with `intake.invalid`.

A markdown request uses front matter for the same fields:

```markdown
---
title: Login fails on expired token
type: bug
priority: high
acceptance:
  - Expired token returns 401 with a refresh hint
---
Steps to reproduce...
```

Every run starts with the shared `_triage` stage from `factory/workflows/_triage.yaml`. `run.json` has `workflow: null` until triage resolves one; the engine then appends the chosen workflow's stages. The run folder exists from pick-up, but the run worktree and branch are created only when triage ends, because the workflow's `policy.write` decides between a branch and a detached worktree. The `classify` task runs in its task folder with no repo access.

```yaml
# factory/workflows/_triage.yaml
stages:
  - id: triage
    tasks:
      - {id: rules, cmd: [factory, triage], out: triage.json}             # code only
      - {id: classify, skill: classify, needs: [rules], when: {artifact: triage.json, confidence_below: 0.8},
         out: triage.json}                                              # LLM fallback
    gate: [{check: type-resolved}]
    approval: when-low-confidence
```

**Rules**

- Workflow choice. The rules set a type, and `workflow_for` (`triage.py`) turns it into a workflow. A `feature` request with an empty `runbooks` list gets `feature-oneshot`, the one-shot file with no `plan` stage (section 10A item 11 of `feature-openspec.md`). A `feature` request that names runbooks gets `feature`. The type in `triage.json` stays `feature` either way, and the type-resolved gate accepts the pair. Any other type gets its `TYPE_WORKFLOW` workflow.
- Triage order: explicit type, then label, then front matter, then keyword rules. Only if all fail does an LLM task propose a type with a confidence score. A low score becomes a human stop with the candidate workflows as options. The `classify` task writes `triage.json` in its own work folder, and when it ran the gate reads that file instead of the rules' one (#509), so a confident answer picks the workflow with no person asked. The model's judgement is the type, which must be a string: the engine derives the workflow with `workflow_for`, keeps only `type` and `confidence` from the answer (a key it adds is dropped, not refused), records `type_source: llm` whatever the model wrote (so `auto.type_source` never reads a rule's provenance for it), and checks the result against `triage.schema.json` (`triage.trusted_classify_answer`). It takes the answer only with a confidence of at least 0.8 (`triage.CLASSIFY_CONFIDENCE`; `_triage.yaml`'s `confidence_below` only decides whether classify runs) and a request type whose workflow loads. Any other answer leaves the rules' unresolved file, and a person picks the workflow (tests: `factory/engine/tests/engine/test_architecture_stop.py::test_classify_cannot_claim_a_rule_typed_source_so_its_run_is_never_auto_merged_as_one`, `::test_the_engine_derives_the_workflow_from_classifys_type`, `::test_a_classify_answer_that_is_unsure_or_malformed_stops_for_a_person`). The candidates are the request types whose workflow loads, best keyword match first, at most four (`triage_candidates` in `triage.py`); the engine supplies the load check, and blocks the run when fewer than two load.
- Before a `cmd` task starts, the engine copies the run's `request.json` into that task's `work/` folder. `factory triage` reads `$FACTORY_TASK_DIR/request.json` and writes `$FACTORY_TASK_DIR/triage.json`, so it needs no access to the factory home.
- The `architecture` label is not a type. It is read by `asks_architecture` (`triage.py`) with the same match as the type labels (`strip().lower()`), and it stops a `feature` run for the owner's architecture choice before anything builds (module 5, row `2026-12-23-feature-runs-may-stop-for-architecture`, #476). A GitHub issue's labels, a markdown request's `labels:` front matter and `factory add --files` all put it in `request.source.labels` (test: factory/engine/tests/intake/test_intake.py::test_the_architecture_label_reaches_the_runs_request_from_each_source).
- Duplicates are caught by source ref plus body hash, so the same issue never starts two runs. The check covers active runs, archived runs and `history.jsonl`. When a run ends, the engine removes the `factory` label from its GitHub issue, so a finished issue is not picked up again.
- If a GitHub issue body changes while its run is active, the engine logs `request_changed` and raises an attention item. It does not restart the run by itself.
- Status goes back to the source at each change: GitHub labels `factory:queued`, `factory:running`, `factory:needs-human`, `factory:blocked`, `factory:done`, `factory:failed` plus a comment at the start, at each human stop and at the end; markdown front matter `factory_status` and `factory_run`; for the CLI, printed output and `factory status`.

**Markdown submissions.** Several files submitted together form one run:

- A folder in the inbox, such as `.factory/inbox/new-color/`, is one submission. Its files are combined into one `request.json`, with the `title` taken from the first file's front matter or heading.
- A single loose file is one submission.
- From the CLI, `factory add --files a.md b.md` is one submission.
- `factory watch` picks up a folder only after it has had no new files for 10 seconds, so a half-copied folder is not split.
- Dedupe uses the folder path plus a hash of all its files.

**Built behavior** (wave 2, where the rules above left a choice):

- An invalid request gets the `factory:invalid` label (added to module 7's status labels) and a comment, or `factory_error` in the front matter. It is marked once; a later sync does not repeat it. The reason is also written to `$FACTORY_HOME/intake/<repo key>/events.jsonl` as `request_invalid`, because no run exists to hold the event. `request_duplicate` goes to the same log. So does `sync_limit_reached` (data: `limit`, `returned`, `message`): when the GitHub source returns 200 issues, `sync` writes it once per sync, because `gh` stopped at the limit and the issues beyond it are not read. `factory sync` and the tick both call `sync`, so both write it. The line is not an error and the sync goes on.
- The body hash ignores the factory's own `factory_status`, `factory_run` and `factory_error` keys, so writing status into a markdown file never makes it look changed.
- The duplicate check reads active runs and, for archived runs, the `request.json` inside each zip in `archive/<repo key>/`. `history.jsonl` holds no source ref, so it cannot answer the question.
- A changed body on an active run is logged as `request_changed` once per new hash. The attention item is raised only when no engine holds the run lock; otherwise the engine owns the write.
- `run.json` carries a `paths` block (`run_dir`, `repo`, `worktree`), added to the shared `Run` type. The branch is `null` until triage ends.
- Keyword rules decide only when exactly one type matches; several matches or none leave `type: null` for the `classify` task.

**Module contract: 4 Intake and triage**

- **Depends on:**
  - 3: `load_config`, `validate`
  - 6A: `factory_home`, `repo_key`, `new_run_id`, `init_run`, `find_by_source`, `append_event`
  - 7: `TrackerAdapter`, `snapshot_kit`
- **Writes:** `request.json` and the initial run folder in the factory home, with its `paths` block; events `run_created`, `request_invalid`, `request_duplicate`, `request_changed`, and `sync_limit_reached` (intake log only).
- **CLI it backs:** `add`, `sync`, and the internal `triage`.

```python
# intake.py
def read_sources(repo: Path, cfg: Config, tracker: TrackerAdapter,
                 kinds: tuple[str, ...] = ("github", "markdown")) -> list[Source]
def normalize(source: Source, cfg: Config) -> Request         # FactoryError("intake.invalid") with reason
def create_run(repo: Path, cfg: Config, request: Request, tracker: TrackerAdapter) -> RunRef
    """dedupe (runs, archive; `history.jsonl` holds no source ref) -> run id -> kit snapshot (7) -> state in the factory home (6A), with the worktree path reserved
    but not created (6B creates it when triage ends) -> status back to source."""
def sync(repo: Path, cfg: Config, tracker: TrackerAdapter) -> SyncReport   # created, invalid, duplicates, changed, unmoved
def add(repo: Path, cfg: Config, title: str, *, type: str | None = None,
        body: str | None = None, files: list[Path] | None = None) -> RunRef
# triage.py
def triage_rules(request: Request, cfg: Config) -> TriageResult
    """type, workflow, confidence, type_source: explicit | label | front_matter | keyword. The rules never return `llm`:
    the classify task writes `type_source: llm`, which the merge policy never auto-merges (module 13)."""
def triage_candidates(request: Request, loads: Callable[[str], bool]) -> list[tuple[str, str, str]]
    """(workflow id, name, reason) for a triage stop: only workflows `loads` accepts, best match first, at most 4."""
def workflow_for(rtype: str, request: Request) -> str       # feature with no runbook -> feature-oneshot (Q19, Q28)
def type_for_workflow(workflow: str) -> str | None          # the type a workflow id belongs to; both feature files map to feature
def check_type_resolved(spec: GateSpec, ctx: GateContext) -> GateResult      # used by 8
```

- **Run and test:** `pytest factory/engine/tests/intake` with `FakeTracker` and a temp git repo; `factory sync --json`.
- **Errors:** an invalid request creates no run and its source gets the reason; `gh` errors use transient retry; a duplicate is skipped; an edit mid-run logs `request_changed`. A crash after the run folder is written and before the source is marked leaves a run and an unmarked source: the next `sync` finds the run as a duplicate, marks the source `factory:queued`, logs `request_duplicate`, and creates no second run.

Acceptance criteria:



## Decisions

A row changes only through a new `proposed` ADR in `docs/adr/`. To read a folded ADR in full, see `docs/adr/README.md`; the Id cell is the file name without `.md`.

| Rule | Why | Not chosen | Id |
| --- | --- | --- | --- |
| Before a `cmd` task starts, the engine copies `request.json` into that task's `work/` folder. `factory triage` reads and writes there through `$FACTORY_TASK_DIR`. | The sandbox rules stay as module 9 and D7 state them. The command needs no factory home, run lookup or git repo. | Allow the run's request in the sandbox. Pass the request on stdin. | 2026-11-17-factory-triage-reads-its-request-from-the-task-folder |
| A request may name `change` (a plain folder name under `openspec/changes/`) and `runbooks` (a list of runbook names). A request that names no runbook is one-shot. **Built:** the two fields (E3). | The engine needs to know which spec folder to read and which tracks to build, and naming the runbooks is how the owner asks for a plan. A plain name keeps the value from walking out of `openspec/changes/`. | Read the change id from the request body, which any text can fill. A bare string for `runbooks`, which would read a typo as one runbook. | 2026-12-03-feature-workflow-on-openspec |
