# Proposal: a `close-batch` skill that closes out a merged integration batch

Status: built, 2027-01-01 (owner asked for it in chat on 2026-12-31). **One change from this text:** after nine adversarial reviews each found one more Markdown construct that could hide a line, the owner chose "close them by hand for now" (2027-01-01), so the script only lists and prints the command, and steps 5 and the `--dry-run` flag below no longer exist. The skill is `.claude/skills/close-batch/SKILL.md` and the script is `scripts/close-batch.py`; where this text and those differ, they win.

## The gap

The process spec ("Integration branch", "Closing out a merged batch") says the next session to find a merged batch closes each issue the batch's item comments finish, notes it in a task record, pastes the records into `docs/tasks.md` and deletes the branch. Nothing runs that rule:

- `records.py` check 9 (`issue_close.py`) reads only the **titles** of pull requests merged into `main`. An item merged into an integration branch writes `Refs` and names no issue in its title, so the check never sees it.
- `plan-round` step 9 closes a round's boxes, not a batch's comments.
- `decision-sweep` handles owner answers, not merges.

So the rule lives in prose. On 2026-12-31 a session closed ten issues of batch #526 by hand, and the collector had listed them as `ready` for a day. A second round would have planned them again.

## What the skill does

`close-batch` runs once per merged batch. It is a skill over a small script, `scripts/close-batch.py`, so the parsing is code (vision P2) and the skill only tells a session when to run it and what to do with the output.

1. **Find merged batches.** For each `integration-*` branch from `git ls-remote --heads origin 'integration-*'`, read `gh pr list --base main --head <branch> --state merged --json number,headRefOid`. A batch is merged only when that pull request's head commit equals the branch's tip (process spec, "One at a time"). A `gh` failure decides nothing and the script says so.
2. **Read the item comments** of the batch pull request, by the owner's account only.
3. **Parse each comment.** An item names its pull request and the issues it finishes. The script reads only the sentence that starts with `Finishes` and takes the issue numbers in it. A `Refs` sentence, `Finishes no issue` and "stays open" name nothing to close. The pattern is taken from the six batches of 2026-12-20 to 2026-12-31 (`Finishes #a, #b and #c`, `Finishes #n: <reason>`, `Finishes no issue`).
4. **Check each item.** The pull request the comment names must be merged into that integration branch, and its merge commit must be an ancestor of `origin/main`. A comment that fails either test closes nothing, and the script names it.
5. **Close what is left, with a comment.** Each issue still open is closed with a comment that names the batch, the item and its merge commit. An issue already closed is left alone, so a second run is a no-op (vision P1, idempotent).
6. **Print the task-record lines** that the session pastes into `docs/tasks.md`: each item's `## Task record` and the issues closed by hand. The script does not edit `docs/tasks.md`.
7. **Clean up the branch.** If no open pull request is based on the branch, delete it. Otherwise turn each one's auto-merge off, set its base to `main`, and list it under what waits on the owner (process spec).

`--dry-run` prints steps 1 to 6 and changes nothing. The skill runs `--dry-run` first and shows the list before it closes anything.

## What it refuses

- It closes nothing on a comment by any other account, on an item whose merge commit is not in `main`, or on a late item that merged after the batch did. The late item goes back to `main`, as the spec says.
- It does not close an issue that a `Refs` sentence names. The batch #529 comment lists seven issues under `Refs` and says "Finishes no issue"; a parser that took every number would have closed #486, #518, #520, #521 and #522, which still have build work.
- It never closes a `kiv` issue. The `kiv` label means the owner holds it (`AGENTS.md`).
- It does not merge, push to `main` or delete a branch that still has an open pull request.

## Where it is called from

- `plan-round` step 1 runs it (dry run, then for real) before it collects, so a round never plans an issue a merged batch already finished.
- The owner can run it by hand after a merge.

## Files

`scripts/close-batch.py` and `scripts/test_close_batch.py` (fed recorded `gh` JSON for the six batches above, including the #529 `Refs`-only comment), `.claude/skills/close-batch/SKILL.md`, a line in `plan-round` step 1, and the "Closing out a merged batch" bullet in `openspec/specs/process/spec.md` pointing at the script. No dependency, no schema and no change to a `Decisions` row, so it is not a stop trigger.

## Options not taken

- **Put the parsing in `plan-round` only.** The owner may merge a batch with no round running, and the close-out would wait until someone plans one.
- **A GitHub Action on the batch merge.** It runs without a session and without the comment-account check the spec asks for, and it adds CI that the owner reviews as a path.
- **Have each item say `Closes #n` and retarget.** GitHub closes issues only for a merge into the default branch, so an item in an integration branch cannot close anything. This is why the rule exists.
- **Keep the prose.** It has already failed once: the collector listed ten finished issues as `ready`.

## Open choices (each is reversible, so I took the default)

- A comment with a `Finishes` sentence that names a pull request instead of an issue (batch #422, "Item: https://github.com/.../pull/420") is read by the issue numbers in its `Finishes` sentence only.
- The script prints lines for the task record and leaves the paste to the session, as the spec says.
