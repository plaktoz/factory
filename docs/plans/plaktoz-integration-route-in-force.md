Goal: put the integration-branch route in force (issue #364, option A `strict-off`).

- [ ] `owner_merge.py` gets `--head` and `--item`. Files: `scripts/docs-check/owner_merge.py`, `test_owner_merge.py`. inline: a few lines and their tests. Waits on: nothing.
- [ ] The CI `owner-merge` step runs `main`'s copy with `--item` for an `integration-*` base, and the workflow also runs on `edited`. Files: `.github/workflows/docs-checks.yml`. inline: one step, and it depends on the flags above. Waits on: the first box.
- [ ] `issue_close.py` reads every base and keeps an `integration-*` row once its merge commit is in `origin/main`. Files: `scripts/docs-check/issue_close.py`, `test_issue_close.py`. inline: one filter and its tests. Waits on: nothing.
- [ ] `records.py` check 4 sees a pull request that reached `main` through a batch. Files: `scripts/docs-check/records.py`, new `test_records_merged.py`. inline: one flag and one test. Waits on: nothing.
- [ ] Pinning tests: `review.py` and `task-record.py` see only the item's own change. Files: `.claude/skills/adversarial-review/test_review.py`, `scripts/test_task_record.py`. inline: two small tests. Waits on: nothing.
- [ ] Docs and records: the process spec ("Integration branch", rows D2 and D1, a new row for `strict-off`), `AGENTS.md` steps 6 to 8, `scripts/docs-check/README.md`. inline: shared files, edited once. Waits on: the code boxes.
- [ ] Live probe on `integration-probe-<date>`: two flagged items merge by auto-merge, a direct push is refused, and the branch is deleted. inline: needs this pull request on `main`. Waits on: the owner merging this pull request.
