---
module: 13
build_wave: "3"
---
# delivery Specification

## Purpose
A run delivers through its sink. Code runs open a pull request, and the merge policy decides deterministically whether it can be auto-merged or needs a human. Every run ends with a run summary.

## Requirements

### Requirement: The summary contains request, stages, evidence, decisions, notes, usage and merge result, all from state
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The summary contains request, stages, evidence, decisions, notes, usag
- **CRITERION:** The summary contains request, stages, evidence, decisions, notes, usage and merge result, all from state. (test: factory/engine/tests/delivery/test_delivery.py::test_the_summary_has_request_stages_evidence_decisions_notes_usage_and_merge_result_from_state)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/delivery/test_delivery.py::test_the_summary_has_request_stages_evidence_decisions_notes_usage_and_merge_result_from_state` passes
- **Test:** factory/engine/tests/delivery/test_delivery.py::test_the_summary_has_request_stages_evidence_decisions_notes_usage_and_merge_result_from_state

### Requirement: A small chore with an explicit type and green CI gives `auto: true`; the same change typed by the triage LLM g
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A small chore with an explicit type and green CI gives `auto: true`; t
- **CRITERION:** A small chore with an explicit type and green CI gives `auto: true`; the same change typed by the triage LLM gives `auto: false`. (test: factory/engine/tests/delivery/test_delivery.py::test_a_small_explicit_chore_with_green_ci_is_auto_and_the_same_change_typed_by_llm_is_not)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/delivery/test_delivery.py::test_a_small_explicit_chore_with_green_ci_is_auto_and_the_same_change_typed_by_llm_is_not` passes
- **Test:** factory/engine/tests/delivery/test_delivery.py::test_a_small_explicit_chore_with_green_ci_is_auto_and_the_same_change_typed_by_llm_is_not

### Requirement: Any protected path, dependency change, used note, architecture decision or skipped gate gives `auto: false` wi
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Any protected path, dependency change, used note, architecture decisio
- **CRITERION:** Any protected path, dependency change, used note, architecture decision or skipped gate gives `auto: false` with that rule named. (test: factory/engine/tests/delivery/test_delivery.py::test_any_protected_path_dependency_change_used_note_architecture_decision_or_skipped_gate_gives_auto_false_with_that_rule_named)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/delivery/test_delivery.py::test_any_protected_path_dependency_change_used_note_architecture_decision_or_skipped_gate_gives_auto_false_with_that_rule_named` passes
- **Test:** factory/engine/tests/delivery/test_delivery.py::test_any_protected_path_dependency_change_used_note_architecture_decision_or_skipped_gate_gives_auto_false_with_that_rule_named

### Requirement: Auto-merge uses GitHub's auto-merge, so branch protection still applies
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Auto-merge uses GitHub's auto-merge, so branch protection still applie
- **CRITERION:** Auto-merge uses GitHub's auto-merge, so branch protection still applies. (not ticked: needs a real repo. test_delivery.py::test_auto_merge_is_requested_through_githubs_auto_merge_flag checks only the request the factory sends (`gh pr merge --squash --auto`, gh.py). GitHub enforces branch protection, which `FakePullRequests` does not model, so the line can pass only on a real repo that has auto-merge allowed and `main` protected by a required check, which are owner settings)
- **WHEN** the module is built
- **THEN** this criterion is met
- **Test:** none, because needs a real repo. test_delivery.py::test_auto_merge_is_requested_through_githubs_auto_merge_flag checks only the request the factory sends (`gh pr merge --squash --auto`, gh.py). GitHub enforces branch protection, which `FakePullRequests` does not model, so the line can pass only on a real repo that has auto-merge allowed and `main` protected by a required check, which are owner settings

### Requirement: With `auto.workflows: []`, a small chore with an explicit type and green CI gives `auto: false` with the reaso
The module SHALL meet the criterion named in the scenario below.

#### Scenario: With `auto.workflows: []`, a small chore with an explicit type and gre
- **CRITERION:** With `auto.workflows: []`, a small chore with an explicit type and green CI gives `auto: false` with the reason "chore is not in the auto workflows". (test: factory/engine/tests/delivery/test_delivery.py::test_with_no_auto_workflows_a_small_chore_is_not_auto_with_the_reason_named)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/delivery/test_delivery.py::test_with_no_auto_workflows_a_small_chore_is_not_auto_with_the_reason_named` passes
- **Test:** factory/engine/tests/delivery/test_delivery.py::test_with_no_auto_workflows_a_small_chore_is_not_auto_with_the_reason_named

### Requirement: The rules are checked when the pull request opens, so its body has the verdict, and the issue author is asked
The module SHALL meet the criterion named in the scenario below.

#### Scenario: The rules are checked when the pull request opens, so its body has the
- **CRITERION:** The rules are checked when the pull request opens, so its body has the verdict, and the issue author is asked to review (unless that author is the account that opens the pull request; see the criterion below); they are checked again once, at the first green read, and that verdict is posted as a comment; only then can GitHub be asked to merge; a merge refused by branch protection leaves the run waiting for a person. (test: factory/engine/tests/engine/test_merge_review.py::test_the_pull_request_body_carries_the_merge_verdict_from_the_moment_it_opens, ::test_the_person_who_raised_the_request_is_asked_to_review_when_it_opens, ::test_a_request_from_the_cli_asks_nobody_and_still_waits_for_review, ::test_green_ci_runs_the_merge_check_again_once_and_records_it, ::test_green_ci_with_every_rule_passing_asks_github_to_merge, ::test_a_merge_refused_by_branch_protection_leaves_the_run_waiting_for_a_person, ::test_the_verdict_at_green_is_posted_on_the_pull_request_as_a_comment; factory/engine/tests/tracker/test_gh.py::test_comment_posts_the_body_on_the_pull_request; factory/launcher/tests/test_tick.py::test_the_first_green_ci_starts_an_engine_so_it_can_check_the_merge_rules_again, ::test_green_ci_already_checked_starts_no_engine. Against FakePullRequests only; no real GitHub run)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_merge_review.py::test_the_pull_request_body_carries_the_merge_verdict_from_the_moment_it_opens` passes
- **Test:** factory/engine/tests/engine/test_merge_review.py::test_the_pull_request_body_carries_the_merge_verdict_from_the_moment_it_opens

### Requirement: `merge.json` is checked against `factory/schemas/merge.schema.json`: a file `evaluate_merge` wrote (auto and n
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `merge.json` is checked against `factory/schemas/merge.schema.json`: a
- **CRITERION:** `merge.json` is checked against `factory/schemas/merge.schema.json`: a file `evaluate_merge` wrote (auto and not auto) validates, and a file with no `rules`, a `passed` that is not a boolean, a rule with no `detail`, or no `auto`, `reason` or `ci` fails. (test: factory/engine/tests/delivery/test_delivery.py::test_the_merge_json_the_engine_writes_validates_against_its_schema, ::test_a_malformed_merge_json_fails_validation; issue #88)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/delivery/test_delivery.py::test_the_merge_json_the_engine_writes_validates_against_its_schema` passes
- **Test:** factory/engine/tests/delivery/test_delivery.py::test_the_merge_json_the_engine_writes_validates_against_its_schema

### Requirement: A read-only run with an in-repo doc sink creates its branch only at delivery and opens a PR
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A read-only run with an in-repo doc sink creates its branch only at de
- **CRITERION:** A read-only run with an in-repo doc sink creates its branch only at delivery and opens a PR. (test: factory/engine/tests/delivery/test_delivery.py::test_a_read_only_run_with_an_in_repo_doc_sink_creates_its_branch_only_at_delivery_and_opens_a_pr)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/delivery/test_delivery.py::test_a_read_only_run_with_an_in_repo_doc_sink_creates_its_branch_only_at_delivery_and_opens_a_pr` passes
- **Test:** factory/engine/tests/delivery/test_delivery.py::test_a_read_only_run_with_an_in_repo_doc_sink_creates_its_branch_only_at_delivery_and_opens_a_pr

### Requirement: When the issue author is also the account that opens the pull request, nobody is asked to review; any other au
The module SHALL meet the criterion named in the scenario below.

#### Scenario: When the issue author is also the account that opens the pull request,
- **CRITERION:** When the issue author is also the account that opens the pull request, nobody is asked to review; any other author is asked. (test: factory/engine/tests/delivery/test_delivery.py::test_no_review_is_requested_when_the_issue_author_opens_the_pull_request, factory/engine/tests/tracker/test_gh.py::test_current_user_reads_the_login_gh_is_signed_in_as, ::test_current_user_is_refused_when_gh_gives_no_login. Against FakePullRequests only)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/delivery/test_delivery.py::test_no_review_is_requested_when_the_issue_author_opens_the_pull_request` passes
- **Test:** factory/engine/tests/delivery/test_delivery.py::test_no_review_is_requested_when_the_issue_author_opens_the_pull_request

### Requirement: ADR and report names contain the run id, never a counter
The module SHALL meet the criterion named in the scenario below.

#### Scenario: ADR and report names contain the run id, never a counter
- **CRITERION:** ADR and report names contain the run id, never a counter. (test: factory/engine/tests/delivery/test_delivery.py::test_adr_and_report_names_contain_the_run_id_never_a_counter, ::test_the_research_report_name_is_the_run_id)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/delivery/test_delivery.py::test_adr_and_report_names_contain_the_run_id_never_a_counter` passes
- **Test:** factory/engine/tests/delivery/test_delivery.py::test_adr_and_report_names_contain_the_run_id_never_a_counter

### Requirement: An ADR starts with YAML front matter (`scope`, `repo`, `topic`, `status`, `supersedes`); `status` is `accepted
The module SHALL meet the criterion named in the scenario below.

#### Scenario: An ADR starts with YAML front matter (`scope`, `repo`, `topic`, `statu
- **CRITERION:** An ADR starts with YAML front matter (`scope`, `repo`, `topic`, `status`, `supersedes`); `status` is `accepted` and `supersedes` is empty. (test: factory/engine/tests/delivery/test_delivery.py::test_an_adr_starts_with_front_matter_naming_its_scope_status_and_supersedes)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/delivery/test_delivery.py::test_an_adr_starts_with_front_matter_naming_its_scope_status_and_supersedes` passes
- **Test:** factory/engine/tests/delivery/test_delivery.py::test_an_adr_starts_with_front_matter_naming_its_scope_status_and_supersedes

## Design

# 13. Module: delivery

Part of the [phase 1 design](../roadmap-phase-1/spec.md#module-map). Build wave: 3. Contracts and acceptance criteria are in this file; shared types are in [section 18](../shared-contracts/spec.md). Terms such as run, stage, task, attempt and rework are defined in the [glossary](../roadmap-phase-1/spec.md#2-glossary).

A run delivers through its sink. Code runs open a pull request, and the merge policy decides deterministically whether it can be auto-merged or needs a human. Every run ends with a run summary.

**Two kinds of merge**

- **Task branches into the run branch, at each join:** always automatic. A conflict routes the run back ([module 8](../gates-and-rework/spec.md)) and is never resolved silently.
- **The run branch into the base branch, through the pull request:** decided by `merge-policy.yaml`.

```yaml
# .factory/config/merge-policy.yaml
default: human                      # every PR needs a human unless all auto rules pass
auto:
  workflows: [chore]       # phase 1: only small chores
  type_source: [explicit, label, front_matter]   # never a type guessed by the triage LLM
  require:
    gates: all_passed               # none skipped
    ci: green                       # GitHub checks on the PR
    max_files: 10
    max_lines: 300
never_auto_if:
  paths: ["**/migrations/**", "auth/**", "infra/**", ".github/**", "factory/**", ".factory/config/**"]
  dependency_manifests_changed: true
  architecture_decision: true
  review_findings_at_or_above: medium
  notes_used: true                  # a human steered the run
  rework_loops_used_at_least: 2
```

- **`merge.json`** is `{"auto": bool, "reason": str, "ci": str, "rules": [{"rule": str, "passed": bool, "detail": str}]}`, written atomically to the run folder and checked by `factory/schemas/merge.schema.json`. The schema is written by hand, because `evaluate_merge` builds the file from a dict and `schemagen` generates only from dataclasses; a test validates a file the engine really wrote, so the schema and `evaluate_merge` cannot drift apart without a failure.
- **When the rules are checked** (owner decision, 2026-11-21). The engine checks every rule twice and writes `merge.json`, with each rule's result and the CI state it saw:
  1. **At open.** Before the pull request opens, with CI `pending`. The verdict is in the pull request body's Merge line from the start, such as "Human review: chore is not in the auto workflows; CI is pending". The engine asks for a review at the same time.
  2. **At the first green read.** When `tick` sees the pull request's checks green, it starts the engine, which checks the rules again with CI `green`. Only this check can say auto. The engine posts its verdict as a comment on the pull request, such as "Merge check with CI green: Human review: chore is not in the auto workflows"; the body keeps the verdict it opened with. It runs once per pull request: a later green read changes nothing.
- **Auto:** `gh pr merge --auto --squash --delete-branch`. GitHub branch protection and required checks still apply, and the factory never bypasses them. A merge that branch protection refuses is logged as `merge_blocked`, and the run keeps waiting for a person.
- **Human:** the engine asks the person working on the request to review: the issue author of a GitHub request. A CLI or markdown request has no GitHub login, so nobody is asked; nobody is asked either when that person is also the account opening the pull request (see "Who is asked to review"). Either way the engine raises a merge-review attention item. The run waits as `awaiting_approval` at its merge review and watches the pull request until it is merged (run done) or closed (run aborted).
- A pull request in a repo with no checks never turns green, so it never auto-merges: the verdict at open is the only one, and a person merges it.
- Phase 1 start: small chores whose type was set explicitly auto-merge when every rule passes, and every other workflow needs human review. Add more workflows to `auto` once their history in `history.jsonl` shows they can be trusted.
- **A repo where the owner approves every task** sets `auto.workflows: []` in its own `merge-policy.yaml`. Every pull request then needs human review, chores included. The pilot repo starts this way.

```mermaid
flowchart TD
  open["Pull request opens"] --> first["Check the rules with CI pending<br/>verdict in the body, review requested"]
  first --> wait["Run waits at its merge review"]
  wait --> ci{"tick reads the checks"}
  ci -- "pending, or green already checked" --> wait
  ci -- "first green" --> again["Check the rules again with CI green"]
  again --> rules{"every require rule passes<br/>and no never_auto_if rule?"}
  rules -- no --> wait
  rules -- yes --> auto["gh pr merge --auto --squash<br/>branch protection still applies"]
  auto -- "refused" --> blocked["merge_blocked event<br/>run keeps waiting for a person"]
```

- **`auto.require.gates: all_passed`** reads the latest result of each gate in each stage (`gate_passed`, `gate_failed` and a task's `task_gate_failed`, keyed by stage and gate, #475). Within a stage, each task's latest run of a gate counts (the event's `task_id`), and the gate failed when any of them failed, so one task's pass does not hide another's failure (test: `factory/engine/tests/delivery/test_delivery.py::test_one_tasks_pass_does_not_hide_another_tasks_failure_of_the_same_gate`). It fails when a stage was skipped, when no gate result is recorded, or when any latest result failed, and its detail names each one as `<stage>: <gate>`. A plugin stage with `blocking: false` whose gate failed ends `done`, with the failed gate in its events, and the next stage starts (module 5); that failure still fails this rule, so the run is never auto-merged, even when a later stage passes a gate of the same name (test: `factory/engine/tests/delivery/test_delivery.py::test_a_failed_gate_in_one_stage_is_not_hidden_by_a_pass_of_the_same_gate_in_another_stage`). A check that failed and was reworked to green passes it (test: `factory/engine/tests/engine/test_plugin_tasks.py::test_a_check_that_failed_and_was_reworked_to_green_does_not_fail_the_gates_rule`), and so does one that passes after `factory retry` of a blocked run in the same stage visit, because a check that passes logs `gate_passed` for its stage and task (module 6B's event table) (test: `::test_a_check_that_passes_after_a_retry_of_a_blocked_run_does_not_fail_the_gates_rule`). A `task_gate_failed` with no stage, written before checks counted, is ignored. A stage's results come from its latest visit: its `stage_started` drops its earlier results, so a check that a reworked `tasks_from: languages` stage no longer runs does not fail the rule (test: `factory/engine/tests/delivery/test_delivery.py::test_a_check_that_a_reworked_stage_no_longer_runs_does_not_fail_the_gates_rule`). The summary's Evidence line counts the same results and names each failed one.
- **Review findings.** The rule `review_findings_at_or_above` reads each review stage's findings with `factory/schemas/review-findings.schema.json`. A finding at or above the threshold blocks auto-merge. A review task with no findings file, or a file that fails the schema, also blocks it. The run summary reports the same findings and their count.
- **CI red on the pull request:** treated as a gate failure. The run is routed back to fix with the failing check output as feedback, up to the fix stage's loop maximum.

**Sinks**

| Sink | Used by | Result |
| --- | --- | --- |
| `pull_request` | bug-fix, feature, new-app, chore | Pull request with `summary.md` as its body; `Closes #42` for GitHub requests |
| `doc` | research | `report.md` written to a configured path, such as `docs/research/<run id>.md` through a pull request, or a folder outside the repo |
| `comment` | small answers | Posted on the source issue; markdown requests get it in the file |

**The run summary**

Every run writes `summary.md` from a template, filled by code from state and artifacts. It is the pull request body, the final issue comment and the record kept in the archive.

```markdown
# new-color-q1w2e: Login fails on expired token
Request: payments-api#42 · Workflow: bug-fix · Result: done · PR #118

## What changed
services/api/auth.py, services/api/tests/test_auth.py (2 files, +48 -6)

## Stages
reproduce done · root-cause done · propose approved by you · fix done (1 rework from verify) · verify done · review done

## Evidence
Tests 214 passed, 0 failed · Scope check passed · Review findings: 0 blocking, 2 low

## Usage
claude-opus-5-5: 6 attempts, 412,880 tokens, 38 min

## Merge
Human review: bug-fix is not in the auto workflows
```

The `Result` in the header is the run's status when the file is written. The summary written as a run delivers (the pull request body) says `awaiting review`, because the run is about to wait for a person and `run.json` still says `running` until the pull request exists. The final comment and the archive copy say `done`. In `## Usage`, attempts of command tasks (a `cmd`, script or python task) have no model and no tokens, so they get one line, `commands, no model: <n> attempts, no tokens to count`, and not a row named `unknown`. A worker attempt whose model could not be read is still `unknown` (module 14). When a plugin that names the run's workflow was off, the summary ends with a `## Plugins off` section, one line for each, `- <plugin>: <reason>`, read from the `plugin_off` events the engine records as the run delivers (module 5 Safety (b), #427). A run with no plugin off has no such section.

**Module contract: 13 Delivery**

- **Depends on:**
  - 3: `load_config` (merge policy, sinks)
  - 6A: `read_run`, `append_event`, `history_append`
  - 7: `push`, `create_delivery_branch`, `PullRequests`, `TrackerAdapter`
  - 14: `summarize`
- **Writes:** `summary.md`, `merge.json`, the ADR and report files in the worktree; events `pr_opened`, `merge_evaluated` (with the CI state it saw), `merge_blocked`, `merged`, `sink_written`. It returns the pull request's state; 6B routes on red CI through 8, and the merge-review attention item is raised by 6B through 11.
- **CLI it backs:** none directly; used by 6B and by `tick` to watch open pull requests.

```python
# summary.py
def render_summary(run_dir: Path, usage: UsageReport, base: str | None = None, *, delivering: bool = False) -> Path   # base: the repo's base branch, for the file list before a PR names its own; delivering: the run is about to wait for review, so a running run reads "awaiting review"
# delivery.py
def write_adr(run_dir: Path, worktree: Path) -> Path | None        # docs/adr/<date>-<run id>.md
def open_pr(run_dir: Path, cfg: Config, prs: PullRequests) -> PrRef
def evaluate_merge(run_dir: Path, cfg: Config, *, changed: list[str], ci: str) -> MergeDecision
    """Every rule with its result; auto only when all pass. Writes merge.json."""
def merge_or_request_review(pr: PrRef, decision: MergeDecision, prs: PullRequests,
                            reviewers: list[str]) -> None
def changed_since_base(run: Run, cfg: Config) -> list[str]       # the files the run branch changes, for the rules
def reviewers_for(run: Run, *, pr_author: str | None = None) -> list[str]   # the GitHub issue author, or nobody; nobody when pr_author (the account that opens the pull request) is that author
def green_check_done(run_dir: Path) -> bool                       # the rules were already checked with CI green
def watch_pr(run_dir: Path, prs: PullRequests) -> PrState         # open | merged | closed, ci, checks output
def write_sink(run_dir: Path, cfg: Config, *, tracker: TrackerAdapter, prs: PullRequests) -> SinkResult

@dataclass
class MergeDecision: auto: bool; rules: list[RuleResult]; reason: str
```

- **Who is asked to review:** the person who raised the request, when it has a GitHub login. When that person is also the account opening the pull request (`PullRequests.current_user`), nobody is asked, because GitHub drops a review request to a pull request's own author; the merge review still stops the run for a person.
- **Run and test:** `pytest factory/engine/tests/delivery` with `FakePullRequests` and policy fixtures.
- **Errors:** `current_user` fails like any other `gh` call: expired auth needs a human, and a network error is transient. The engine does not guess a login: the error is raised, and no review is requested. What a later tick does with a pull request that is open but not yet recorded in `run.json` is not specified here. A failed PR creation is transient. Red CI is returned for rework. A merge blocked by branch protection needs a human. A closed PR aborts the run.

Acceptance criteria:



## Decisions and notes
None

## Decisions

A row changes only through a new `proposed` ADR in `docs/adr/`. To read a folded ADR in full, see `docs/adr/README.md`; the Id cell is the file name without `.md`.

| Rule | Why | Not chosen | Id |
| --- | --- | --- | --- |
| The engine checks the merge rules at open (CI pending) and again at the first green read. Only the green check can allow auto-merge. The person who raised the request is asked to review, if the request has a GitHub login; a CLI or markdown request has none, so nobody is asked. | A review is asked for at once, with the reason shown. The re-check at green is the only point where auto-merge can say yes. | `green-only` (no verdict or review request in a repo with no checks); `human-only-1a` (no auto-merge in phase 1a). | `2026-11-21-auto-merge-is-checked-at-open-and-at-green` (owner decision 2026-11-21, D1) |
| The merge rule reads each review stage's findings. A finding at or above `medium`, a missing findings file, or a file that fails the schema blocks auto-merge. | The spec gives a threshold and the schema is accepted. A blanket block contradicts both. | `keep-blanket-block` (fix only the wording); `record-only` (leave code and text). | `2026-11-21-merge-rule-reads-review-findings` (owner decision 2026-11-21, C9) |
| The person who raised the request is not asked to review when that person is also the account that opens the pull request (`reviewers_for(run, pr_author=...)` returns nobody). The merge review still stops the run for a person. | GitHub silently drops a review request to a pull request's own author, so asking gives no signal. The existing merge review is the check. | A second reviewer named in the config (a new config key, a contract change, a named person per repo). | `2026-11-24-reviewer-request-skips-the-pr-author` (owner decision 2026-11-24, D2, `ask-nobody-when-author-opens`) |
| The merge record `merge.json` keeps its shape: `auto`, `reason`, `ci` and a list of `rules`, each with `rule`, `passed` and `detail`. A new field is an addition. Changing or removing one is a format change with a migration. Owner decision, 2026-11-26. | The shape matches `merge.schema.json`, a real run wrote one on 2026-11-22, and four runs on the owner's machine already hold one. | Review the shape first (a reading, no change). Cut the record to the verdict (loses the per-rule evidence a person reads when a merge is held). | `2026-11-26-the-merge-record-keeps-its-shape` (D2 keep-shape, decision page "Open items waiting on you") |
| The engine may propose a wider `auto.workflows`, and the owner applies it. After 10 consecutive clean runs of one workflow in one repo, with the type set explicitly (read from `history.jsonl` and `merge.json`), the next decision page carries one card with the command that widens the policy. Any rework, revert or failed check in that workflow narrows the proposal count back to zero. The engine never edits `merge-policy.yaml` itself. Owner decision, 2026-11-29. The proposal is not built. | Section 1 of the vision says the factory does not write its own policy, and a grant a record supports can be undone by the owner. The merge policy already widens one workflow at a time by hand (`2026-11-21-auto-merge-is-checked-at-open-and-at-green`); this makes the record visible without taking the decision away. The count of 10 is a starting value, not measured. | The engine edits the policy after N clean runs (fewest questions, but nothing checks the factory's own grant). Keep it manual with no counting (the owner must remember to look, which costs attention, P3). | 2026-11-29-engine-proposes-owner-applies-autonomy (vision open question 1, owner answer in session) |
| `openspec archive` runs in the run's branch, as a command task, so the pull request carries code, tasks and the archived specs. **Not built.** | Without it `main` would hold the code but not the specs it was built against. In the branch, rejecting the pull request leaves `main` unchanged. A worker cannot run commands, so the engine runs it. | Archive after the merge, which leaves `main` ahead of its specs until someone runs it. | 2026-12-03-feature-workflow-on-openspec |
