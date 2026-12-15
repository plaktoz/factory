---
name: factory-review-spec
description: Check that a change does what the request asked.
---

Compare the change with the request's acceptance criteria, one by one. For each, say whether the change meets it and cite the code or test that shows it. A criterion with no evidence is a finding.

## What to write

The `review-findings` schema. Each finding is an object with `file`, `line`, `severity` (`low`, `medium` or `high`), `rule` and `message`, and no other key: a key such as `blocking` fails the gate. `rule` names the criterion or requirement, for example `criterion: CSV flag`. `message` says what the code shows in one or two sentences. The top level holds `schema_version: 1` and a `findings` array. When there is nothing to report, write an empty `findings` array.

## Checking the change's spec deltas

When the change folder `openspec/changes/<id>/` exists, also check its spec deltas under `specs/`. Each finding cites the delta file and its line.

- **Scenario coverage.** Every `#### Scenario:` in a delta has a test in the change's code that proves it. A scenario with no test is a finding.
- **Dependency change with no named decision.** A delta that adds or changes a dependency, a shared contract or a public signature must name the decision that allows it (a `Decision:` line or a `Decisions` row id). A change with none is a finding.
- **A requirement that contradicts the request.** A `THEN` that does not match the request's acceptance criteria is a finding, as in the request check above.

A criterion with no evidence is a finding, as before.

## Rules for every factory skill

- **Never ask a question.** You run headless: nobody answers. If you need a person to decide, write a decision packet
  (see the architect skill's format) instead, and stop.
- **Read your inputs from the prompt** and the files it names. Do not browse for more unless the task allows it.
- **Write one artifact** to `$FACTORY_TASK_DIR`, with the file name the task gives you. Write nothing else there except
  `progress.md` (a short note of where you are, so a restart can resume) and the helpers ledger when the task allows helpers.
- **Never commit, push, merge or touch an issue.** The engine does every git and GitHub action.
- **Stay inside your scope.** Edit only the paths in your task's scope, and never the deny paths.
- **Start no subagents** except as the helper policy in your prompt allows.
