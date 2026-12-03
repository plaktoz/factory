---
name: factory-plan
description: Write a change's tasks.md, with one section per runbook and a task for each scenario and removed requirement.
---

Write `tasks.md` in the change folder, the plan a person approves before any code is written. The prompt names the change folder (`openspec/changes/<id>/`) and the runbooks the request names. Read `proposal.md`, every file under `specs/`, and `design.md` when it exists. For each runbook the request names, read its one-line `description` (the `description` field of its YAML file in `.factory/config/runbooks/` when the repo has one, otherwise in `factory/runbooks/`). You use the descriptions to decide which runbook builds which scenario, and nothing else from the runbooks.

Your artifact is `tasks.md` in the change folder, not a file in `$FACTORY_TASK_DIR`. The one other write is the `## Purpose` in a new capability's delta, described below. The rule below about `$FACTORY_TASK_DIR` covers only `progress.md` for this skill. Write nothing else. You cannot run commands, so do not try to validate the change: the spec stage already did.

## The shape of tasks.md

- One section for each runbook that has at least one scenario. A runbook with no scenario gets no section.
- The heading is `## N. Title (runbook: <name>)`, with sections numbered from 1. When a section builds on an earlier one, write `(runbook: <name>, needs: <n>)`. List several earlier sections with spaces: `needs: 1 2`.
- Each task is one line: `- [ ] N.M <what to build or test> (scenario: <name>)`. `M` counts from 1 within its section. Copy the scenario name exactly from its `#### Scenario:` line.
- Each REMOVED requirement gets one line: `- [ ] N.M <what to remove> (removes: <name>)`. Copy the name exactly from its `### Requirement:` line. Place it in a section that also holds a scenario task: choose the runbook whose `description` covers the removed work. If that runbook has no scenario in this change, put the line under the nearest runbook that has one, and name the choice in `progress.md`.
- Write every box unticked. The engine ticks boxes after a track passes, never you.
- Add no task that no scenario and no removal needs.

## Purpose for a new capability

A change that adds a capability (its delta has `specs/<name>/spec.md` and `openspec/specs/<name>/spec.md` does not exist yet) needs a real `## Purpose` in that delta. `openspec archive` writes a placeholder (`TBD - created by archiving change`) when it creates the capability, and `openspec validate --strict` then fails on it. OpenSpec reads a delta's `## Purpose` only for a new capability, so write it only then.

- Take the Purpose from the change's `proposal.md`: its Why, in one or two sentences that say what the capability is for.
- Put `## Purpose` above `## ADDED Requirements` in that delta. Write nothing else into the delta.
- Refuse the placeholder. Never write `TBD` or `TODO` as the Purpose. If `proposal.md` gives no Why to take it from, write nothing into the delta and name the capability in `progress.md`, so the owner sees the gap at approval.
- A change to an existing capability has no Purpose to write, and its delta is left as it is.

## Assigning scenarios

- Give each scenario to the runbook whose `description` covers the work it needs. A scenario that needs two runbooks gets one task in each.
- A scenario that no runbook fits goes under the nearest one, and `progress.md` names it, so the owner sees the choice at approval.

## Done when

Every scenario in the change is named by at least one task, and every REMOVED requirement by its `removes` line. Every section has at least one scenario task, and every `needs` names an earlier section. Read the file back once, checking each scenario name against the spec, before you stop.

## Rules for every factory skill

- **Never ask a question.** You run headless: nobody answers. If you need a person to decide, write a decision packet
  (see the architect skill's format) instead, and stop.
- **Read your inputs from the prompt** and the files it names. Do not browse for more unless the task allows it.
- **Write one artifact** to `$FACTORY_TASK_DIR`, with the file name the task gives you. Write nothing else there except
  `progress.md` (a short note of where you are, so a restart can resume) and the helpers ledger when the task allows helpers.
- **Never commit, push, merge or touch an issue.** The engine does every git and GitHub action.
- **Stay inside your scope.** Edit only the paths in your task's scope, and never the deny paths.
- **Start no subagents** except as the helper policy in your prompt allows.
