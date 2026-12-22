Goal: fix the six ready items of 2026-12-21 (#450, #451, #455, #456, #457, #462) in parallel lanes, under one adversarial review.

Dependency graph (checked 2026-12-22 on `origin/main` after batch #454 merged as `d7467b7`): the six lanes share no file and none waits on another, so all six start at once from `origin/main`; the last box joins them.

```
A #450 ─┐
B #451 ─┤
C #455 ─┼─> merge, suites, review, deliver
D #456 ─┤
E #457 ─┤
F #462 ─┘
```

- [x] Lane A, #450: split winston-wolf requirements 2 to 4 so each states one behaviour under 500 characters, with the edge cases as scenarios; `openspec validate --specs --strict` passes. Adding it to CI is not in this round (`.github/` is the owner's). Files: `openspec/specs/winston-wolf/spec.md`. subagent. Waits on: nothing. (commit cbead25) (command: openspec 2.4.1 `validate --specs --strict` printed 22 passed 1 failed before, 23 passed 0 failed after; test_run.py OK)
- [x] Lane B, #451: key a decision-page answer by its day as well as its card id in `_add_owner`, so two sessions' `D1` answers on one branch are both kept; a test with two sessions on two days. Files: `scripts/task-record.py`, `scripts/test_task_record.py`. subagent. Waits on: nothing (batch #454 merged). (commit 7bdcb2e) (test: test_page_answers_from_two_sessions_on_one_branch_are_both_kept; 1 failed before, 58 passed after) (command: over the 27 sessions in docs/retro/, owner answers are 79 per session and combined, against 75 and 50 before)
- [x] Lane C, #455: fill each `helpers-ledger` gate's args from the task's `helpers:` block before the stage gates run, and say in the spec where the policy comes from; a test that loads `bug-fix.yaml` and passes with one ledger entry. Files: `factory/engine/factory_engine/engine.py`, `factory/engine/tests/workers/test_prompt_and_ledger.py`, `openspec/specs/worker-adapters/spec.md`. subagent. Waits on: nothing. (commit b1f485b) (test: test_the_ledger_gate_fails_a_ledger_over_the_tasks_helper_maximum, test_the_ledger_gate_passes_a_ledger_within_the_tasks_helper_maximum; both fail with main's engine.py, both pass with the fix) (test: engine fast suite 1814 passed). Also lists the two tests in `factory/engine/tests/integration_tests.txt`, which the tier guard requires.
- [x] Lane D, #456: drop `factory run <run-id>` after `factory add` in the chat skill (add already starts the engine), and add a feature row. Files: `.claude/skills/factory/SKILL.md`. subagent. Waits on: nothing. (commit ae72d99) (command: in a throwaway home `factory add` returned started_pid 7662, then `factory run` exited 5 with state.locked)
- [x] Lane E, #457: replace `pipx install factory-cli` with the editable install of `factory/launcher` that `docs/tutorial.md` uses, and drop the env-file claims that `config init` does not make true, in the walkthrough and the kit spec. Files: `docs/operator-walkthrough.md`, `openspec/specs/kit-and-configuration/spec.md`. subagent. Waits on: nothing (batch #454 merged). (commit 6cd6bbb) (command: `config init` in a throwaway home wrote only config.yaml, mode 644; the `uv pip install -e factory/launcher` line ran in a scratch venv)
- [x] Lane F, #462 (found while planning): `scripts/open-work.py` treats an issue body with all four spec fields (`### Goal` or `**Goal.**`, and the other three) as a spec that waits on the owner's approval, as #459 is. Files: `scripts/open-work.py`, `scripts/test_open_work.py`. subagent. Waits on: nothing. (commit b0430cf) (test: test_a_body_with_the_four_spec_headings_from_the_issue_form_needs_a_decision, test_a_body_with_the_four_spec_fields_as_bold_leads_needs_a_decision; 2 failed before, 22 passed after) (command: the real #459 body classifies as decision)
- [ ] Merge the lanes, run the engine suite and the scripts tests, one adversarial review, deliver. inline: it joins the lanes. Waits on: all six lanes.

Left out: #458, #452 and #443 wait on the owner's decision (#459 was closed by #463) (`decision-sweep`); #371 waits on 14 daily runs; #359 is `kiv`; the integration-route plan's live probe waits on two flagged items; `docs/tasks.md` items 3, 18, 23, 33, 42, 59 and 62 wait on a live run, the owner or phase 2.
