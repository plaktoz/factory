---
scope: repo
repo: factory
topic: root-profile-test-step-wrapper
status: proposed
supersedes: []
---

# A `root` profile's test step runs through a `python3` wrapper, and the `root` row says so

## Decision

A language profile with a `root` folder runs its test step from that folder by wrapping the profile's own argv in a `python3 -c` program that changes into the folder and then execs the command. The `root` row in module 17A is extended to say this, and `factory doctor` checks `python3` for every `root` profile that has a test step.

This ADR is `proposed` because it changes the `Decisions` row in `openspec/specs/language-toolchains/spec.md` that gives the `root` key its rule: the current rule says "every step then work inside that folder" and does not name the wrapper. The rule itself (a `root` profile works inside its folder) does not change.

What the row would say after acceptance:
- Rule: a language profile may name a `root` folder. Detection, `files` matching and every step then work inside that folder. A test step runs through a `python3 -c` wrapper that changes into the folder, so `python3` must be on PATH. A profile with no `root` detects and runs at the repo root, as before.
- The Why, and Not chosen, cells stay as they are.

## Context

The `root` key was built on 2026-12-03 (PR #322). A `cmd` task carries no folder field (`TaskSpec` has none, and changing it is a section 18 shared contract), so a test step reaches its folder through the argv. The implementation is `_in_folder` in `factory/engine/factory_engine/toolchains.py`.

On 2026-12-04, with `python3` removed from PATH, a wrapped `root` test step run through the real `CommandAdapter` under `srt` exited 127, its log read `python3: command not found`, and `classify_exit` mapped it to `check_failed`. Before this change, `factory doctor` checked only the profile's own commands, so a `node` test step in a `root` profile did not name `python3`. PR #323 makes doctor check it (`doctor_checks`, test `test_doctor_names_python3_for_a_root_profile_whose_test_step_is_not_python`).

## Options considered

1. **Keep the row and document the wrapper in the spec body only (rejected).** The body already has the wrapper (module 17A, the `root` paragraph), so a reader of the row alone would not learn that `python3` is needed. The row is the rule a reader checks.
2. **Extend the row to name the wrapper and its `python3` requirement (recommended).** For: the row states the dependency a repo owner must meet, and `doctor` now checks it. Against: the row changes, so the owner must accept this ADR first.
3. **Add a `TaskSpec` folder field and drop the wrapper.** For: no `python3` dependency for a `root` test step. Against: it changes `TaskSpec`, a section 18 shared contract, which needs the owner's approval, and every adapter reads it.

## Consequences

- A repo with a `root` profile needs `python3` on PATH, even when its test tool is `node` or `mvn`. `factory doctor` reports it before a run.
- Option 3 stays open. Choosing it later means a new `proposed` ADR that supersedes this one, and a change to `TaskSpec`.
- On acceptance, the same commit folds this rule into the `Decisions` row of `openspec/specs/language-toolchains/spec.md`, and deletes this file. The row's id stays `2026-12-02-detect-languages-in-subfolders`.
- `docs/decisions.md` already logs `root-profile-test-step-runs-in-its-folder` as a reversible choice (its undo names `_in_folder`). It does not need to change on acceptance.
