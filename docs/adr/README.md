# Proposed decisions

This folder holds only `proposed` ADRs: questions waiting for the owner. An accepted ADR is folded into a `Decisions` table in the spec it belongs to, and its file is deleted in the same commit. The rule is in [`AGENTS.md`](../../AGENTS.md) and [`process.md`](../../openspec/specs/process/spec.md).

## Reading a folded ADR

The full text of a folded ADR is in git, in the commit that deleted it. To read one:

```sh
git show "$(git log --full-history --diff-filter=D --format=%H -1 -- docs/adr/<id>.md)^:docs/adr/<id>.md"
```

`<id>` is the file name without `.md`. The first fold, of the ADRs from 2026-11-14 to 2026-11-22, is the commit whose message starts "Fold accepted ADRs into the specs".

## Folded decisions and where they went

| Spec | Rows |
| --- | --- |
| `openspec/specs/kit-and-configuration/spec.md` | kit and configuration rules |
| `openspec/specs/intake-and-triage/spec.md` | triage reads its request from the task folder |
| `openspec/specs/workflows-and-plugins/spec.md` | workflow, report schema and plugin rules |
| `openspec/specs/engine-core/spec.md` | run lock, crash recovery, run state |
| `openspec/specs/git-and-github/spec.md` | checkpoint commits, branches, worktree comparison |
| `openspec/specs/gates-and-rework/spec.md` | gate and error rules |
| `openspec/specs/worker-adapters/spec.md` | worker isolation and sandbox |
| `openspec/specs/skills/spec.md` | skill rules |
| `openspec/specs/human-stops/spec.md` | approvals on rework |
| `openspec/specs/delivery/spec.md` | auto-merge and review rules |
| `openspec/specs/token-tracking/spec.md` | token and usage rules |
| `openspec/specs/dashboard/spec.md` | dashboard rules |
| `openspec/specs/drivers/spec.md` | CLI and engine selection |
| `openspec/specs/housekeeping/spec.md` | gc and cleanup rules |
| `openspec/specs/shared-contracts/spec.md` | shared types and command lists |
| `openspec/specs/dependencies/spec.md` | scope and pilot timing |
| `openspec/specs/roadmap-phase-2/spec.md` | Codex moves to phase 2 |
| `openspec/specs/kit-and-configuration/spec.md`, `04-intake-and-triage.md`, `05-workflows-and-plugins.md`, `06-engine-core.md`, `08-gates-error-handling-and-rework.md`, `10-skills.md`, `11-human-stops.md`, `13-delivery.md` and `openspec/specs/shared-contracts/spec.md` | the feature workflow on OpenSpec (`2026-12-03-feature-workflow-on-openspec`) |
| `openspec/specs/process/spec.md` | how this repo is built |
| `openspec/specs/language-toolchains/spec.md` | the `root` key and its test wrapper |

Each row keeps the ADR's id, so the table can be searched for an id.
