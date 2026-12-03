---
scope: repo
repo: factory
topic: repo-structure-in-factory-config
status: proposed
supersedes: []
---

# A repo describes its apps once in factory.yaml, and runbooks read their paths from it

## Decision

Not decided. This holds two open questions from the owner's answers on the decision page "Runbooks (E9): the four open choices" (2026-12-03):

1. **D4, the paths each runbook may edit.** The owner was not sure about guessing folder names (`src/**`, `web/**` and so on) and proposed one factory config file in the repo that describes the repo's structure, set up once, with entries such as `backend-app-1 = java|python`. The owner asked how to handle a project that may hold both languages.
2. **Tagging (a note on D2).** The owner accepted a `description` field for each runbook, and asked for a proposal to also use tags, to target the right runbook better.

Recommended, if the owner accepts it:

- The repo's existing config file, `.factory/config/factory.yaml`, gains an `apps` key. Each app has a name, a `path`, its `languages`, a `role` (`contract`, `backend` or `frontend`), and optional `tags`. `factory init` writes it once, from what it finds, and the owner edits it.
- A runbook's default scope comes from the apps whose role matches it. A shipped runbook names no folder. A runbook may still name its own `scope`, which wins.
- An app that holds two languages lists both. Its languages come from the app entry, not from guessing at file types, and its path is what the track may edit.
- `tags` on an app and on a runbook are a second hint for the `plan` skill, beside `description`. No engine code matches on them.

```yaml
# .factory/config/factory.yaml
apps:
  - name: api
    path: services/api
    role: backend
    languages: [java]
    tags: [payments, rest]
  - name: web
    path: web
    role: frontend
    languages: [typescript]
  - name: shared-contract
    path: api
    role: contract
    languages: []
  - name: worker            # one app, two languages: a Python service with a Go helper
    path: services/worker
    role: backend
    languages: [python, go]
```

## Context

Checked on 2026-12-03 on `main` at `1320333`.

- **A repo config file already exists.** `loadcfg.load_config` reads `.factory/config/factory.yaml` and validates it against `factory/schemas/factory-config.schema.json`. Its top-level keys are `base_branch`, `cleanup_check`, `concurrency`, `harness`, `infra_wait_hours`, `mcp`, `notify`, `practices`, `repo_key`, `retention`, `routing`, `serialize_overlapping_runs` and `tracker`. None describes the repo's structure. So the owner's one file is this file, with a new key, and not a second file.
- **Parallel tracks cannot overlap.** The loader refuses two tasks that can run together and write overlapping scopes. A test on 2026-12-03 with two tasks both set to `**` failed with "backend and frontend can run together and write overlapping scopes '**' and '**'". So two apps whose paths overlap cannot be two parallel tracks, and the load check would say so.
- **Languages are found by file type.** Each shipped language profile matches files by extension anywhere, such as `**/*.py` and `**/*.tsx`, and detects a language from a manifest at the repo root (`_exists_any` looks only at the root's own files). A guessed folder list cannot tell a Node API from a React app, because both are TypeScript.
- **`root` is already decided for a profile.** Row `2026-12-02-detect-languages-in-subfolders` in module 17A lets a language profile name a `root` folder, so detection and steps run inside it. It is decided and not built. An app's `path` is the same idea, held in one place for every language of the app.
- **Tags do not exist.** No runbook, task or workflow has a tags field. The `plan` skill does not exist yet, so nothing reads either field.

## Options considered

### D4, the default paths

1. **An `apps` key in factory.yaml, written once by `factory init` (recommended).** For: no guess, because the owner states the layout once; one app may hold several languages; the load check proves two apps do not overlap; it extends a file and a schema that already exist. Against: a new key in a shared contract (the repo config schema); `factory init` needs a way to propose entries, and a wrong proposal must be fixed by hand; a repo with no `apps` key needs a fallback.
2. **Common folder names in each shipped runbook, overridden per repo.** For: works with no setup on a conventional layout. Against: the owner rejected the guess (`src/**`, `web/**`); a wrong guess makes the scope check block real work.
3. **No default: each repo writes a runbook file per track.** For: no guess. Against: three files to write per repo, and the layout is stated in three places, not one.

### How a project with two languages is handled

1. **The app lists both languages (recommended).** The track for that app gets both languages' practice packs and both test steps, scoped to the app's `path`. For: matches the owner's one-app-one-entry idea; no rule decides which language "owns" the app. Against: one track runs two test steps, so its gate takes longer.
2. **One app per language, with paths that do not overlap.** For: each track has one language. Against: a single service with a Go helper inside it does not split by folder, and the overlap check would refuse two apps on one path.

### Tagging

1. **Tags on apps and runbooks, as hints for `plan` only (recommended).** For: cheap; it gives the plan skill a second, short signal beside the sentence; no engine code guesses from it (vision P2). Against: two hints that can disagree; nothing checks a tag is accurate.
2. **Tags that the engine matches to pick a runbook.** For: predictable. Against: a matcher in code is the guess the engine avoids, and a scenario with no tag falls through.
3. **No tags, description only.** For: one field. Against: the owner asked for better targeting.

## Why

The owner wants a one-time setup instead of a guess. The repo already has one config file with a schema, so a new key keeps the layout in one place, and the existing overlap check proves it is usable. An app entry with a list of languages answers the two-language question without a rule that picks one.

## Consequences

If accepted:
- `factory-config.schema.json` gains `apps`, and module 3 describes it. It is optional, so a repo without it still loads; a request that names a runbook with no matching app and no `scope` of its own is refused with a clear error.
- Module 5's runbook text loses "default scopes are an open question", and runbooks read their scope from `apps`.
- `factory init` proposes `apps` entries from the manifests it finds; the owner confirms.
- An app's `path` and the profile `root` (module 17A) need one rule between them, so a stack in a subfolder is described once.
- The `plan` skill reads `tags` with `description`.

Not built by this ADR. The build is a task after the owner decides: the schema key, `factory init`, the runbook loader's scope rule, and their tests.

## Source

Written on 2026-12-03 by a session, from the owner's answers on the decision page `.scratch/runbook-format.json`: decision `D4` (NOT SURE, with the proposal and question quoted above) and the note on decision `D2`. D1, D2 and D3 were accepted and are rows in module 5's `Decisions` table under `2026-12-03-runbook-format`.
