---
scope: repo
repo: factory
topic: detect-languages-in-subfolders
status: proposed
supersedes: []
---

# Should a language profile be able to say that its stack lives in a subfolder?

## Decision

Question for the owner: how should the engine find a language when the repo keeps its manifest in a subfolder, such as `web/package.json` and `backend/pyproject.toml`? The owner answered "Not sure" on 2026-12-02 and asked: "what if the repo consists of multiple repo with different language?" This ADR answers that question and waits for the owner's choice.

Recommended option: **option 1, a `root` folder on each language profile.** It costs one line for a repo that needs it, and it guesses nothing.

## Context

Checked on 2026-12-02 on `main` at `f8f6dea`, by running the engine's own detection on three repo layouts.

- **Detection looks only at the repo root.** `toolchains._exists_any` checks `worktree / name` and lists only the root's own files (`toolchains.py:81-87`). Every profile command runs with `cwd` set to the worktree (`toolchains.py:186`).
- **Layout A**, `pyproject.toml` and `package.json` at the root: python and typescript are detected, and `verify` builds `test-python` and `test-typescript`.
- **Layout B**, `backend/pyproject.toml` and `web/package.json`: nothing is detected, `verify` builds no test task, and the run blocks with `gate.no_test_results`. The changed files `backend/app/x.py` and `web/src/App.tsx` are reported as covered by no profile.
- **Layout C**, backend only with `pyproject.toml` at the root: python is detected.
- **A repo override cannot fix layout B.** `.factory/config/languages/<name>.yaml` replaces a shipped profile, but its `detect.any_file` is still checked at the root, and its commands still run at the root.
- **The engine has no multi-repo concept.** A request has one `repo` (`request.schema.json`), and a run has one worktree. A search of `config.py`, `loadcfg.py`, `intake.py`, `engine.py` and `gitops.py` for `repos`, `submodule` and `monorepo` found nothing.
- **A git submodule is empty in a task worktree.** In a scratch repo, a fresh `git worktree add` left a submodule's folder with 0 entries, so no `package.json` was there.

## Options considered

1. **A `root` folder on each language profile (recommended).** A repo's profile says `root: web`. Detection looks for the manifest in `web/`, a changed file is matched under it, and each command runs there. For: explicit, nothing is guessed, a repo with root manifests changes nothing, and two profiles of one language can each name a root. Against: it changes module 17A and the profile format, and every profile command must honor the root.
2. **Detect one folder down automatically.** Detection also checks each top-level folder for a manifest. For: no setup for the common layout. Against: it guesses, because `node_modules/` or `docs/examples/` can hold a manifest. It cannot tell two stacks of one language apart. It changes module 17A as well.
3. **Document a workaround and change nothing.** The proposal tells a repo to add a root manifest, such as npm workspaces, or to wrap each language's commands in a helper program that changes folder. For: no engine change. Against: the common full-stack layout needs extra files, and a command runs with no shell, so each override is a helper program.

## Why

Option 1 keeps the engine's rule that code decides and nothing is guessed (vision P2). Option 2 can misread a stray manifest, and option 3 leaves the usual layout broken.

This answers the owner's question for one of its three readings. A monorepo with several folders is option 1. Several separate repos that change together are not covered: each is its own target with its own run, and a run that edits two repos is a new concept. A repo that holds submodules is not supported, because a task's worktree leaves a submodule empty.

## Consequences

- If option 1 is accepted, module 17A gets a `root` key in the profile, `detect`, `files` matching and every step run under it, with tests for layout B. No code is written by this ADR.
- A profile with no `root` behaves as today: it detects at the repo root and runs there. A repo whose manifests are at the root changes nothing.
- The feature proposal's section 4B.8 and its rule "A monorepo with both stacks needs no extra file" change to say that a monorepo with subfolder manifests needs a `root` in each profile.
- A multi-repo run is not decided here. It needs its own proposal, started from a real pair of repos.
- Supersedes: none.

## Source

Written on 2026-12-02 by a session, from the decision page "Feature workflow on OpenSpec: the five open items", decision D3, answered "Not sure" by the owner. The detection results come from running `toolchains.detect`, `language_tasks` and `uncovered_files` on three scratch layouts. The page is `.scratch/feature-openspec-open.json`, and it is removed when D3 is answered.
