# docs-check

Checks the spec. Run from the repo root. Each script was shown to catch a planted fault.

| Script | Checks | Run |
| --- | --- | --- |
| `links.py` | Every relative link and anchor in `docs/` and `AGENTS.md` resolves | `python3 -I scripts/docs-check/links.py .` |
| `mermaid.mjs` | Every Mermaid block parses | `MERMAID_NODE_MODULES=<folder with mermaid and jsdom> node scripts/docs-check/mermaid.mjs $(grep -l '```mermaid' openspec/specs/*.md openspec/specs/*/*.md)` |
| `spec-contracts/` | The engine's dataclasses and schemas match the spec (field names and order; every YAML and JSON example validates). See its README | `cd factory/engine && uv run --group dev pytest ../../scripts/docs-check/spec-contracts` |
| `contracts.py` | Each name in a module's "Depends on" is defined by the upstream module | `python3 -I scripts/docs-check/contracts.py .` |
| `records.py` | Decision pages (`docs/decision-pages/*.json`, if any) match their records; `docs/adr/` holds only proposed ADRs, each with front matter and a body, and no spec links to an ADR that is not proposed; `docs/tasks.md` does not call a merged PR open or blocked (the old check 3, a recent `main` sha in `tasks.md`, was retired because every merge made it stale); `docs/reviews/` does not exist and `docs/tasks.md` does not name it | `python3 -I scripts/docs-check/records.py .` |
| `records.py`, checks 7 and 8 | The Log in `docs/tasks.md` has at most 12 entries (older ones go to `docs/tasks-archive.md`); each line of `docs/decisions.md` has a date, a slug and an `Undo:` | (same command) |
| `records.py`, check 9 | A pull request merged since 2026-11-22 does not name an open issue in its title, so a finished ticket is closed. Needs `gh`; it reads only the pull requests merged since 2026-11-22 and updated since the oldest open issue was opened (none when no issue is open), so a title edited after the merge is read too, and is skipped with a note saying why when `gh` cannot answer, a page has an unexpected shape or reading takes over 120s; in GitHub Actions a skip is a problem. Its logic is `issue_close.py`, tested by `test_issue_close.py` | `python3 -I scripts/docs-check/records.py .` (the logic's tests: `python3 -m pytest scripts/docs-check/test_issue_close.py`) |
| `records.py`, check 10 | A `Decisions` row in `openspec/specs/` or `openspec/specs/process/spec.md` has a real Why and Not chosen. "Not recorded in the ADR", "No other reason is recorded", `TBD` and an empty cell fail; "None recorded: <what the source says>" passes. Its logic is `decision_rows.py`, tested by `test_decision_rows.py` | `python3 -I scripts/docs-check/records.py .` (the logic's tests: `python3 -m pytest scripts/docs-check/test_decision_rows.py`) |
| `owner_merge.py` | A pull request that changes a path only the owner merges (the list is in the script) waits for the owner. A session runs it before it turns on auto-merge; `docs-checks` reruns the base branch's copy while auto-merge is on, as a signal. Exits 1 on such a path, 2 when git cannot list the paths. Tested by `test_owner_merge.py` | `python3 -I scripts/docs-check/owner_merge.py --base origin/main` (tests: `python3 -m pytest scripts/docs-check/test_owner_merge.py`) |
| `../code-share.py` | Share of commits that touch `factory/` (target above 60%), ADRs per day, and choices logged in `docs/decisions.md`. A report, not a check: it always exits 0 | `python3 -I scripts/code-share.py [days]` |
| `criteria.py` | Per-module count of ticked and open acceptance criteria; pass a module number to list the open ones | `python3 -I scripts/docs-check/criteria.py . [module]` |

Known result: `contracts.py` reports `11 | depends on 3.dashboard_url`. That is a config key in parentheses in module 11's list, not a function, so it is not a gap.

