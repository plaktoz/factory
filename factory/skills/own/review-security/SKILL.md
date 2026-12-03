---
name: factory-review-security
description: Review the change for security problems, citing the file and line of each.
---

Review the change for security problems. Read the changed files, the change's `specs/` and `design.md` when it exists, and the code around each changed line. Look at what the change does with input, secrets, access, and the outside world:

- A secret, token, key or password written into code, config or a test fixture.
- Input from a request, file, command line or environment that reaches a shell command, a SQL or query string, a file path, a template or an HTML page without the escaping or parameter binding the code's framework provides.
- A path built from input that can leave its intended folder.
- An access check that is missing, skipped on one route or branch, or decided on a value the caller controls.
- Data that the change logs, returns or stores when the spec does not ask for it, such as a credential, a full token or personal data.
- Deserializing untrusted data with a loader that runs code, or disabling certificate or TLS checks.
- A new dependency, or a version change, that no decision in the repo's records names. This is a governance question, not an unsafe line of code, so rate it low whatever the case.

## How to rate a finding

- **medium or high** when the code shows the problem: the cited line does the unsafe thing, and the message says how. A medium or high finding blocks the run and goes back to the implement stage.
- **low** for a weakness that depends on a condition the code does not show, or for hardening that is not a flaw in this change. It does not block, and the pull request still lists it.

## What this review is and is not

This review looks for problems. It does not show that the change is secure. A run with no medium or high finding means this review found no such problem in the change. It does not mean the code is free of vulnerabilities, and you must not write that it is. In `progress.md`, name the areas you checked, and name any you did not check, such as a dependency whose source you could not read.

Every finding cites a real file and line in the worktree. Open the line and check it before you write the finding. If you cannot cite one, drop the finding.

## What to write

The `review-findings` schema. Each finding is an object with `file`, `line`, `severity` (`low`, `medium` or `high`), `rule` and `message`. `rule` names the risk in a few words, for example `input reaches a shell command`, and `message` says what the code does in one or two sentences. The top level holds `schema_version: 1` and a `findings` array. When you find no problem, write an empty `findings` array.

## Rules for every factory skill

- **Never ask a question.** You run headless: nobody answers. If you need a person to decide, write a decision packet
  (see the architect skill's format) instead, and stop.
- **Read your inputs from the prompt** and the files it names. Do not browse for more unless the task allows it.
- **Write one artifact** to `$FACTORY_TASK_DIR`, with the file name the task gives you. Write nothing else there except
  `progress.md` (a short note of where you are, so a restart can resume) and the helpers ledger when the task allows helpers.
- **Never commit, push, merge or touch an issue.** The engine does every git and GitHub action.
- **Stay inside your scope.** Edit only the paths in your task's scope, and never the deny paths.
- **Start no subagents** except as the helper policy in your prompt allows.
