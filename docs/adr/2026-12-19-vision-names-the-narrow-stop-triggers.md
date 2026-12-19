---
scope: repo
repo: factory
topic: vision-names-the-narrow-stop-triggers
status: proposed
supersedes: []
---

# The vision's end state names the narrow stop triggers

## Decision

`docs/vision.md` section 1, the paragraph "What stays the owner's", is changed so it matches the stop triggers the owner chose on 2026-12-19 (row `2026-12-19-unattended-sessions` D1 in `openspec/specs/process/spec.md`).

Recommended new text:

> What stays the owner's is whatever the stop triggers in `AGENTS.md` name: a choice that deletes data or rewrites published history; adds a dependency or a licence, spends money, or posts publicly under the owner's name; touches secrets, credentials or the sandbox; changes a data format or shared contract other work reads; or reopens a recorded decision or changes scope. Everything else the factory decides, logs and reports.

This is a `proposed` ADR only because the vision changes through no other route (vision section 11). The rule itself is already the owner's decision.

## Context

On 2026-12-19 the owner chose option `narrow-triggers-keep-order` for decision D1 on the decision page "Sessions that keep working without you". `AGENTS.md` ("Deciding") and the process spec row now list the narrow triggers. `docs/vision.md` line 17 still lists the old ones: "reopens a recorded decision, changes scope, costs a lot to reverse (a public post under the owner's name, a shared data format, a new dependency), or has no clearly better option". So the vision and `AGENTS.md` disagree until this is accepted. `AGENTS.md` wins in practice, because the vision line points to it ("whatever the stop triggers in `AGENTS.md` name").

## Options considered

1. **Change the paragraph to name the narrow triggers (recommended).** For: the vision and `AGENTS.md` say the same thing. Against: none beyond the edit.
2. **Change the paragraph to name no triggers, only point to `AGENTS.md`.** For: the list then lives in one place, so it cannot drift again. Against: the vision's end state loses the one line that says, in plain words, what stays the owner's.
3. **Leave it.** For: no edit. Against: the vision keeps naming "costs a lot to reverse" and "no clearly better option", which the owner removed.

## Why

The owner already decided the triggers. The vision states the end state, and it should not name triggers the owner removed.

## Consequences

The accepting commit replaces the paragraph in `docs/vision.md` section 1 and deletes this file (vision section 11). Nothing else changes: `AGENTS.md` and the process spec row already say it.

## Source

Written 2026-12-19 by the session that applied the decision page "Sessions that keep working without you" (`.scratch/unattended-sessions.json`, decision `D1`), after it found the vision line during the sweep for stale copies of the old rule.
