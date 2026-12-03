---
scope: repo
repo: factory
topic: where-a-repo-lists-its-check-script
status: proposed
supersedes: []
---

# Where a repo lists its check script and test config, so a track cannot edit them

## Decision

A track in a feature run must not be able to change the check script and test config that judge it. The deny list already
blocks `openspec/**` and `docs/adr/**`. The gate must also read a repo's own check script and test config from the base
branch, not from the track's worktree. The open question is where a repo lists those files. The recommendation is
option A: a `checks:` list under the workflow's `policy`, next to `deny_paths`. If the owner accepts it, the gate reads each
listed file from the base branch, and a track that edits one fails the scope-diff gate.

## Context

- Checked 2026-12-03 in `factory/engine/factory_engine/gitops.py`: `check_scope_diff` reads the worktree's changed files
  and never the base branch's copy of a file.
- Checked the same day: `check_scope_diff_paths(["openspec/specs/x.md", "scripts/records.py"], scope=["**"],
  deny=["openspec/**", "docs/adr/**"])` returns only the spec. So the deny list stops a track editing a spec even with a
  wide scope. It does not name a repo's own check script, because that name differs per repo.
- The loader refuses two parallel tasks with overlapping scopes unless `shared_files` names the file
  (`workflow.py` `_scope_problems`, tested in `tests/workflow/test_workflow.py`).
- The proposal (`docs/proposals/feature-openspec.md`, section 6, E5) says the repo's check script and test config go in
  `deny`, and that the gate runs the base branch's copy. It does not say where a repo lists them.

## Options considered

A. **A `checks:` list under the workflow's `policy` (recommended).** The workflow names its checks beside `deny_paths`:
   `policy: {checks: ["scripts/docs-check/**", "tests/gate_config.yaml"]}`. For: one place in the file a reviewer already reads,
   and no new file. Against: a workflow change, so every target repo's workflow carries the list. It is a shared contract
   under `AGENTS.md`, so it needs this ADR.

B. **A field in each repo's `factory.yaml`.** For: the repo owns its own list, and workflows stay the same in every repo.
   Against: a second place to read for the rule, and `factory.yaml` is loaded by the kit, so the engine reads one more key.

C. **A per-repo file under `.factory/config/checks.yaml`.** For: a file per concern, with no change to the workflow shape.
   Against: a new file type to document and validate, and it is easy to forget when a repo is set up.

D. **Keep the deny list only, and do not read the base copy.** For: no new code or config. Against: a track can edit its
   repo's check script in its own worktree and the gate reads the edit. This leaves E5 open, which is the risk the proposal
   names.

## Why

The gate is the only guard against a track that edits the checks which judge it, so the list must live where the gate
reads it. Option A keeps the list in the workflow file that already holds `deny_paths`, so the same reviewer reads both.
Option D is the cheapest, and it leaves the risk the proposal calls out.

## Consequences

- If A is accepted: a workflow may name its checks under `policy`. The schema for `policy` gains `checks`, and the gate reads
  each listed file with `git show <base>:<path>`. A test shows that an edit to a listed file fails the scope-diff gate. This
  ADR does not build that; the next task does.
- If B or C is accepted: the same gate change, but it reads the list from the named file instead.
- Not built by this ADR: the base-branch read itself, and the schema change.

## Source

Written on 2026-12-03 by the session that built E5's deny list (PR #307) and recorded the gap (PR #308). The question is
the one in `docs/proposals/feature-openspec.md`, section 6, E5, and the decision it waits on is the owner's.
