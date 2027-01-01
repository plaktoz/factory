Goal: finish the #574 bug-class plan on this branch, with steps 1, 2, 5, 6 and 7 done and reviewed, and steps 3 and 4 and the rest of step 5 open.

- [x] P1 (#574, steps 1, 2, 5, 6, 7): test guard in scripts/test-guard-ci.py, #568 one-card check, #565 batch exit, print lint, #359 warning. Files: scripts/test-guard-ci.py, scripts/close-batch.py, scripts/test_close_batch.py, .github/workflows/docs-checks.yml, factory/engine/tests/shared/test_no_debug_prints.py, .claude/skills/decision-page/scripts/check.mjs, .claude/skills/adversarial-review/review.py. inline. (commits 7c3aede, 18ef4d0, 047078e and earlier on this branch) (test: scripts 621 passed; engine unit 927 passed)
- [ ] P2 (#574, step 3): #548 record identity needs an owner ADR decision (docs/adr/2027-01-01-crash-state-marker.md, proposed). Files: docs/adr/. Waits on: the owner.
- [ ] P3 (#574, step 4): captured-output fixtures for the five named cases. Files: factory/engine/tests/fixtures/. subagent. Not started.
- [ ] P4 (#574, step 5): sandbox profile steps checked under srt against #249 and #251. Files: factory/engine/tests/toolchains/. inline. Not started.
- [ ] P5 (#574): push this branch and open the pull request. Waits on: the owner.
- [ ] P6 (#518): decide option (a) or (b). Waits on: the owner.
- [ ] P7 (#486): live probe. Waits on: owner approval of token spend.
