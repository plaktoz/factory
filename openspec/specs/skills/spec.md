---
module: 10
build_wave: "1"
---
# skills Specification

## Purpose
Each stage resolves to one skill in a fixed order: a local override in `.factory/config/overrides/`, then the locked upstream skill, then the factory's own fallback in `factory/skills/own/`.

## Requirements

### Requirement: A Java-only task gets only the Java pack; a task touching Java and TypeScript gets both
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A Java-only task gets only the Java pack; a task touching Java and Typ
- **CRITERION:** A Java-only task gets only the Java pack; a task touching Java and TypeScript gets both. (test: factory/engine/tests/engine/test_practice_packs.py::test_a_java_only_task_gets_only_the_java_pack, ::test_a_task_that_changed_java_and_typescript_gets_both_packs; with `practices=[]` put back in engine.py both fail)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_practice_packs.py::test_a_java_only_task_gets_only_the_java_pack` passes
- **Test:** factory/engine/tests/engine/test_practice_packs.py::test_a_java_only_task_gets_only_the_java_pack

### Requirement: A review task gets a pack's `review.md`, chosen by the task's skill name and not the stage id; any other task
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A review task gets a pack's `review.md`, chosen by the task's skill na
- **CRITERION:** A review task gets a pack's `review.md`, chosen by the task's skill name and not the stage id; any other task gets `SKILL.md`. (test: factory/engine/tests/engine/test_practice_packs.py::test_a_review_task_gets_review_md_by_its_skill_name_not_its_stage_id, ::test_a_fix_task_in_a_repo_with_a_review_file_gets_the_core_rules, factory/engine/tests/skills/test_skills.py::test_review_stages_get_the_review_file_and_others_the_core_rules; with `stage.id` put back in engine.py the first fails)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/engine/test_practice_packs.py::test_a_review_task_gets_review_md_by_its_skill_name_not_its_stage_id` passes
- **Test:** factory/engine/tests/engine/test_practice_packs.py::test_a_review_task_gets_review_md_by_its_skill_name_not_its_stage_id

### Requirement: A team override in `.factory/config/overrides/practices/` is used in place of, or merged with, the shipped pac
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A team override in `.factory/config/overrides/practices/` is used in p
- **CRITERION:** A team override in `.factory/config/overrides/practices/` is used in place of, or merged with, the shipped pack. (test: factory/engine/tests/skills/test_skills.py::test_a_team_override_replaces_the_shipped_pack, ::test_a_team_override_can_be_merged_over_the_shipped_pack)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/skills/test_skills.py::test_a_team_override_replaces_the_shipped_pack` passes
- **Test:** factory/engine/tests/skills/test_skills.py::test_a_team_override_replaces_the_shipped_pack

### Requirement: A pack over `max_lines` is reported by `factory doctor`
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A pack over `max_lines` is reported by `factory doctor`
- **CRITERION:** A pack over `max_lines` is reported by `factory doctor`. (test: factory/engine/tests/skills/test_skills.py::test_a_pack_over_max_lines_is_reported_and_the_limit_is_configurable, factory/engine/tests/kit/test_kit.py::test_the_driver_adds_module_10s_lock_and_pack_checks)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/skills/test_skills.py::test_a_pack_over_max_lines_is_reported_and_the_limit_is_configurable` passes
- **Test:** factory/engine/tests/skills/test_skills.py::test_a_pack_over_max_lines_is_reported_and_the_limit_is_configurable

### Requirement: Resolution order is override, then locked, then own
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Resolution order is override, then locked, then own
- **CRITERION:** Resolution order is override, then locked, then own. (test: factory/engine/tests/skills/test_skills.py::test_resolution_order_is_override_then_locked_then_own)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/skills/test_skills.py::test_resolution_order_is_override_then_locked_then_own` passes
- **Test:** factory/engine/tests/skills/test_skills.py::test_resolution_order_is_override_then_locked_then_own

### Requirement: A skill not in the allowlist is never fetched; denied entries are never installed
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A skill not in the allowlist is never fetched; denied entries are neve
- **CRITERION:** A skill not in the allowlist is never fetched; denied entries are never installed. (test: factory/engine/tests/skills/test_skills.py::test_a_denied_locked_skill_is_not_used, ::test_only_allowed_skills_are_fetched_and_denied_ones_are_never_installed)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/skills/test_skills.py::test_a_denied_locked_skill_is_not_used` passes
- **Test:** factory/engine/tests/skills/test_skills.py::test_a_denied_locked_skill_is_not_used

### Requirement: Shims appear in a new worktree and never show in `git status`
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Shims appear in a new worktree and never show in `git status`
- **CRITERION:** Shims appear in a new worktree and never show in `git status`. (test: factory/engine/tests/skills/test_skills.py::test_shims_appear_in_a_new_worktree_and_never_show_in_git_status, ::test_shims_in_a_second_worktree_are_also_hidden)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/skills/test_skills.py::test_shims_appear_in_a_new_worktree_and_never_show_in_git_status` passes
- **Test:** factory/engine/tests/skills/test_skills.py::test_shims_appear_in_a_new_worktree_and_never_show_in_git_status

### Requirement: A changed upstream ref is reported by `verify_lock`
The module SHALL meet the criterion named in the scenario below.

#### Scenario: A changed upstream ref is reported by `verify_lock`
- **CRITERION:** A changed upstream ref is reported by `verify_lock`. (test: factory/engine/tests/skills/test_skills.py::test_a_changed_upstream_ref_is_reported_by_verify_lock)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/skills/test_skills.py::test_a_changed_upstream_ref_is_reported_by_verify_lock` passes
- **Test:** factory/engine/tests/skills/test_skills.py::test_a_changed_upstream_ref_is_reported_by_verify_lock

### Requirement: With an empty `skills.lock`, every stage of every built-in workflow resolves to an `own` skill
The module SHALL meet the criterion named in the scenario below.

#### Scenario: With an empty `skills.lock`, every stage of every built-in workflow re
- **CRITERION:** With an empty `skills.lock`, every stage of every built-in workflow resolves to an `own` skill. (test: factory/engine/tests/skills/test_skills.py::test_with_an_empty_lock_every_stage_resolves_to_an_own_skill; its stage list is hand-written and covers every skill name the shipped workflows use: classify, fix, implement, propose, reproduce, review-spec, review-standards, root-cause)
- **WHEN** the module is built and its tests run
- **THEN** `factory/engine/tests/skills/test_skills.py::test_with_an_empty_lock_every_stage_resolves_to_an_own_skill` passes
- **Test:** factory/engine/tests/skills/test_skills.py::test_with_an_empty_lock_every_stage_resolves_to_an_own_skill

### Requirement: Each own skill asks no question: run against `FakeWorkerAdapter` fixtures, it writes an artifact that passes i
The module SHALL meet the criterion named in the scenario below.

#### Scenario: Each own skill asks no question: run against `FakeWorkerAdapter` fixtu
- **CRITERION:** Each own skill asks no question: run against `FakeWorkerAdapter` fixtures, it writes an artifact that passes its schema or a decision packet. (not ticked: tests/workers/test_own_skills_against_fake.py proves wiring only (its docstring says so). The fake writes a scripted artifact (its `architect` entry is a `packet` for `packet.json`) instead of the skill's own output, so no test shows a skill writes a valid artifact or packet from its prompt; each scripted artifact is only checked against its schema)
- **WHEN** the module is built
- **THEN** this criterion is met
- **Test:** none, because tests/workers/test_own_skills_against_fake.py proves wiring only (its docstring says so). The fake writes a scripted artifact (its `architect` entry is a `packet` for `packet.json`) instead of the skill's own output, so no test shows a skill writes a valid artifact or packet from its prompt; each scripted artifact is only checked against its schema

### Requirement: `plan` gives every scenario and every REMOVED requirement of the change one unticked task line that names it,
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `plan` gives every scenario and every REMOVED requirement of the chang
- **CRITERION:** `plan` gives every scenario and every REMOVED requirement of the change one unticked task line that names it, and gives no section to a runbook with no scenario. (not ticked: no test runs the skill on a change; the test checks only the suffix tokens in the skill text)
- **WHEN** the module is built
- **THEN** this criterion is met
- **Test:** none, because no test runs the skill on a change; the test checks only the suffix tokens in the skill text

### Requirement: `doubt` blocks only on a finding that cites a file and line the code proves, and rates a suspicion low
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `doubt` blocks only on a finding that cites a file and line the code p
- **CRITERION:** `doubt` blocks only on a finding that cites a file and line the code proves, and rates a suspicion low. (not ticked: the skill text states the rule; no test checks the output)
- **WHEN** the module is built
- **THEN** this criterion is met
- **Test:** none, because the skill text states the rule; no test checks the output

### Requirement: `review-security` writes an empty `findings` array when it finds no problem, and its text never says the code
The module SHALL meet the criterion named in the scenario below.

#### Scenario: `review-security` writes an empty `findings` array when it finds no pr
- **CRITERION:** `review-security` writes an empty `findings` array when it finds no problem, and its text never says the code is secure. (not ticked: the skill text states the rule; no test checks the output)
- **WHEN** the module is built
- **THEN** this criterion is met
- **Test:** none, because the skill text states the rule; no test checks the output

## Design

# 10. Module: skills

Part of the [phase 1 design](../roadmap-phase-1/spec.md#module-map). Build wave: 1. Contracts and acceptance criteria are in this file; shared types are in [section 18](../shared-contracts/spec.md). Terms such as run, stage, task, attempt and rework are defined in the [glossary](../roadmap-phase-1/spec.md#2-glossary).

Each stage resolves to one skill in a fixed order: a local override in `.factory/config/overrides/`, then the locked upstream skill, then the factory's own fallback in `factory/skills/own/`.

```yaml
# factory/stages.map.yaml   (additions go in .factory/config/overrides/stages.map.yaml)
classify:          {skill: own:classify}
reproduce:         {skill: own:reproduce}
root-cause:        {skill: own:root-cause}
propose:           {skill: own:propose}
architect:         {skill: own:architect}
implement:         {skill: own:implement}
fix:               {skill: own:fix}
review-standards:  {skill: own:review-standards}
review-spec:       {skill: own:review-spec}
scope:             {skill: own:scope}
gather:            {skill: own:gather}
synthesize:        {skill: own:synthesize}
critique:          {skill: own:critique}
```

The feature workflow names three more own skills by skill name, not through a stage in `stages.map.yaml`: `plan` (named by the `plan` stage; writes `tasks.md` for the owner to approve, one section per runbook), `doubt` (named by a task in the `review` stage; it blocks only on a finding the code proves) and `review-security` (named by the task in the required `security` stage). `plan` reads each runbook's `description` from `factory/runbooks/` or its override, which module 5 has not built yet (E9). Each resolves to `own` with an empty lock, and each writes `tasks.md` or the `review-findings` schema. A `doubt` or `review-security` finding must cite a file and line, and a suspicion the code does not prove is low severity. The three skills are written. Still not built: the `review-spec` change and the practice-pack scoping (row `2026-12-03-feature-workflow-on-openspec`), and `plan` writing a `## Purpose` into a new capability's delta (row `2026-12-03-archived-spec-purpose` D4), which needs the `plan` scope to include the change's `specs/` as well as `tasks.md`. Checked by factory/engine/tests/skills/test_skills.py::test_a_feature_skill_resolves_by_its_name_to_an_own_skill, ::test_a_findings_skill_names_every_required_review_findings_field (each field in backticks) and ::test_the_plan_skill_names_every_suffix_the_plan_format_uses.

The factory ships its own skill for every stage. Upstream skills such as `diagnosing-bugs`, `tdd`, `code-review`, `grill-me` and `research` are reference material for writing them, not dependencies: the installed versions are interactive (they ask a person questions, start their own subagents or write into the repo), so a gate cannot rely on their output.

**The implement skill says the worker cannot run commands.** The implement worker has no shell (`bash=[]`), so it cannot run the tests or the build. The skill says so, and says that the verify stage runs them after the worker finishes.

**The headless rule.** An own skill never asks a person a question. Where a human is needed, the skill writes a decision packet and the engine raises the human stop. A skill reads its inputs from the prompt, writes one artifact to `$FACTORY_TASK_DIR` that matches the task's output schema, and starts no subagents except as the helper policy allows.

```yaml
# factory/skills.lock   (ships empty; used only by plugins and overrides that name an upstream skill)
sources: {}
allow: {}
deny: {}
# example entry:
#   sources: {example: {repo: owner/skills, ref: <pinned-commit>}}
#   allow:   {example: [skill-name]}
```

- An upstream skill enters only through `skills.lock` with a pinned ref and an allowlist, for a plugin or a local override. Check each license yourself; this is not legal advice.
- The parts that decide pass or fail (verify, ledger check, scope check, critique, the architecture packet schema) are the factory's own, so upstream changes never move a gate.
- Each source is installed by one method only, so no skill exists twice.

**Programming practice packs**

Good practices for each language live in small skill folders, given to a worker only when its task touches that language. They cost context only when they matter.

```text
factory/skills/own/practices/
  java/
    SKILL.md         short core rules: design, errors, naming intent
    testing.md       read only when tests are in scope
    review.md        the checklist for review tasks (chosen by the task's skill name)
    spring.md        read only when Spring is detected
  typescript/  python/  go/  csharp/
.factory/config/overrides/practices/java/   the team's own rules, merged over the shipped ones
```

How they stay small:

1. **Tools first.** Any rule a formatter or linter can check lives in the linter configuration (17A), not in prose. Packs hold only what tools cannot check, such as design, error handling and testing approach.
2. **Chosen by code.** 17A's `detect` and the task's scope decide which packs apply. A task scoped to `services/api/**` in a Java repo gets the Java pack; a frontend-only task never sees it.
3. **Pointers, not text.** The prompt lists each pack's path and one-line description. The worker opens `SKILL.md`, and the topic files it points to, only when needed, the same progressive loading skills already use in Claude Code.
4. **A size limit.** Each `SKILL.md` has a line limit (`practices.max_lines`, default 150), and `factory doctor` reports packs over it.
5. **Fit to the task.** A review task gets `review.md`; fix and implement tasks get the core rules. The task's skill name decides (`review-standards`, `review-spec`, `critique`), not the stage id: the feature workflow's stage is `review`, which is no skill name.

**Wiring: built (2026-11-26).** `Engine._practices` builds a skill task's `practices` list when the engine builds the task's context. The languages are the ones 17A's verify wiring finds (`toolchains.language_tasks`: a detected profile whose `files` globs match the run branch's diff against its base), so there is one detector. A command task gets no pack, and a run that has changed no detected language gets none. The diff is read when the task starts, so the first implement attempt, which starts before any file has changed, gets no pack; a task in a later stage does (test_a_python_only_task_gets_the_python_pack_and_no_other). Only `python` ships a pack so far; a language with no pack gets none and no error. A skill names no MCP server: a task's `mcp` comes from its stage's entry in the repo config, not from its skill ([module 9](../worker-adapters/spec.md), MCP servers; #426).

```python
# skills.py (addition)
def practice_packs(languages: list[str], skill: str, repo: Path, cfg: Config) -> list[SkillRef]
```


**Module contract: 10 Skills**

- **Depends on:** 3: `load_config`.
- **Writes:** fetched skills in a machine cache, and shims inside each worktree as `factory-<skill>` folders, hidden by patterns in the repo's shared `.git/info/exclude`.
- **CLI it backs:** `upgrade` (shims), `doctor` (lock check).

```python
# skills.py
def resolve_skill(name: str, repo: Path, cfg: Config) -> SkillRef
    """override -> locked upstream -> own fallback. FactoryError("skills.unknown") if none."""
def install_locked(repo: Path, cfg: Config) -> LockReport        # fetch pinned refs, apply allow and deny
def verify_lock(repo: Path) -> list[Problem]                     # refs present, hashes match
# shims.py
def generate_shims(worktree: Path, harnesses: list[str], skills: list[SkillRef]) -> list[Path]
    """.claude/skills/factory-* links (phase 2 adds .agents/skills for Codex); ensures the exclude patterns exist once per repo."""

@dataclass
class SkillRef: name: str; source: Literal["override", "locked", "own"]; path: Path; args: dict
```

- **Run and test:** `pytest factory/engine/tests/skills` against a local fixture repo standing in for upstream.
- **Errors:** a missing locked skill or an invalid override falls back to `own` with a warning event. With no fallback, it fails fast at workflow load.

Acceptance criteria:



## Decisions

A row changes only through a new `proposed` ADR in `docs/adr/`. To read a folded ADR in full, see `docs/adr/README.md`; the Id cell is the file name without `.md`.

| Rule | Why | Not chosen | Id |
| --- | --- | --- | --- |
| The factory writes its own headless skill for every stage. Upstream skills are reference only. | The upstream skills are interactive: `grill-me` interviews a human, `code-review` asks for a fixed point and starts its own subagents, `research` starts a background agent. Skills decide pass or fail inputs, which the spec says the factory owns. Own skills are predictable, their outputs match the schemas, and there are no license questions. | Wrap upstream skills in a thin prompt layer (behavior shifts with upstream and is hard to gate on). Own skills for gated stages and upstream for creative ones (two behaviors to debug). | 2026-11-14-factory-writes-its-own-stage-skills (D9) |
| The implement skill tells the worker it cannot run commands, and that the verify stage runs the tests. | The worker has no shell (`bash=[]`), so the old instruction to run the tests could not be followed. The ADR file is empty; this row is built from commit `ac3c9f5` and `docs/tasks-archive.md`. | `let-worker-run-tests` (give the worker a way to run tests): not built, and it needs its own ADR. | 2026-11-21-tell-the-worker-not-to-run-the-tests (owner decision D3, `fix-the-words`, 2026-11-21) |
| New skills `plan`, `doubt` and `review-security`. `review-spec` checks the deltas, scenario coverage and a dependency change with no named decision. A track gets only the practice packs its scope matches. **Not built.** | The `plan` worker writes `tasks.md` from the spec, and the doubt agent asks whether each scenario's claim is false, where the other reviewers ask whether the code is good. Only a doubt proven by a cited file and line blocks. | A doubt agent that blocks on suspicion, which would use the review loop on its first round. A security scanner in the shipped file, which is a stack choice. | 2026-12-03-feature-workflow-on-openspec |
| The `plan` skill writes a real `## Purpose` into each new capability's spec delta, from the change's `proposal.md` (its Why), so that `openspec archive` does not leave the placeholder `TBD - created by archiving change`. The skill refuses to write that placeholder. **Built:** `factory/skills/own/plan/SKILL.md` section "Purpose for a new capability"; the plan stage scope in `factory/workflows/feature.yaml` covers `openspec/changes/*/specs/*/spec.md`. Check: archive a new capability with a Purpose, then `openspec validate --all --strict` passes (1 passed, no `TBD`), on OpenSpec 2.2.0. | On OpenSpec 2.2.0, archiving a new capability writes that placeholder, and `openspec validate --all --strict` then fails on the archived spec. The plan skill already reads the proposal, so the purpose costs little there. | The archive stage re-validates and stops the run until a person writes the purpose. | 2026-12-03-archived-spec-purpose D4 plan-writes-purpose |
