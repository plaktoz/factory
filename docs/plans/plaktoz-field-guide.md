Goal: replace `docs/tutorial.md` with one interactive HTML guide, `docs/guide.html`, that covers operating the factory and reading its code, and is held to the code by a test (#459).

- [ ] Guide page: every tutorial command and output, plus the code walkthrough, simulator, triage playground, command router, tick table, file map and module map; its data in one JSON block. Files: `docs/guide.html`. inline: one file, written from this session's walkthrough. Waits on: nothing.
- [ ] Drift test: the guide's workflows, keywords, type map, tick table, command routes, function names and module paths match the code. Files: `scripts/test_guide_matches_code.py`. inline: it reads the page's JSON block. Waits on: the guide page.
- [ ] Repoint the docs: `docs/tutorial.md` becomes a stub that links to the guide, `docs/README.md` names the guide, and a `docs/decisions.md` line records the replacement. Files: `docs/tutorial.md`, `docs/README.md`, `docs/decisions.md`. inline: three small edits. Waits on: the guide page.
- [ ] Review and deliver: adversarial review, cost file, pull request, merge gate. inline: it joins the subtasks. Waits on: all of the above.
