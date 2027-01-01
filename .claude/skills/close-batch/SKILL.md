---
name: close-batch
description: Close out a merged integration batch. Closes each GitHub issue that the batch's item comments say they finish, since a merge into an integration branch closes nothing. Use after the owner merges a batch pull request into main, when the collector still lists finished issues as ready, or when plan-round step 1 runs.
---

An item that merges into an `integration-*` branch writes `Refs #n`, and GitHub closes an issue only for a merge into the default branch. So when the owner merges the batch, nothing closes its issues. This skill does that, as the process spec says ("Closing out a merged batch"). The logic is `scripts/close-batch.py`; its tests are `scripts/test_close_batch.py`.

## Steps

1. **Fetch.** Run `git fetch -q --prune origin`. Done when it exits 0.
2. **Dry run.** Run `python3 -I scripts/close-batch.py --dry-run`. It lists each `integration-*` branch, says whether it is a merged batch, and prints what it would close and what it refuses. Read the output. Done when you can say, for each `close #n` line, why that issue is finished.
   - A branch that is not a merged batch is left alone. A batch is merged only when a merged pull request into `main` has the branch's tip as its head commit.
   - An item that closes nothing is named with the reason: not merged into the branch, merge commit not in `origin/main`, or late (it merged after the batch). A late item goes back to `main` as an open item, and you list it under what waits on the owner.
   - Only the owner's account counts. A `Refs` sentence and "Finishes no issue" close nothing. A `kiv` issue is never closed.
   - Exit 2 means `gh` or git failed, so nothing was decided: fix the cause and rerun. Never read a failure as "not merged".
3. **Close.** Run the same command without `--dry-run`. Each issue is closed with a comment that names the batch, the item and the branch. A rerun closes nothing new, because every issue is already closed.
4. **Write the task record lines.** For each closed issue, one line for the pull request's `## Task record`: "closed by hand at the close-out of batch #<n>". Paste each item's own `## Task record` into `docs/tasks.md` through a pull request of its own, as `AGENTS.md` (Delivering, step 8) says. Do not edit `docs/tasks.md` on another branch.
5. **Clean up the branch.** `gh pr list --base <branch>` lists the open pull requests based on it. For each: `gh pr merge <n> --disable-auto`, then `gh pr edit <n> --base main`, and name it under what waits on the owner. With none left, delete the branch (`git push origin --delete <branch>`); the `integration-*` rule allows it. Done when the branch is gone or each open pull request is named.

## Rules

- The script decides what closes. Do not close an issue by hand that the dry run did not list, and do not add one to the comment to make it close.
- The owner is the account `gh` is logged in as, the same rule `scripts/open-work.py` uses for decision-sweep markers. Sessions and the owner share one account (`AGENTS.md`), so a second person who runs this script makes their own comments count. Run it only from the owner's login.
- A comment is the record: the owner's account writes it when the item merges, so it is as true as the session that wrote it. Do not edit a batch comment to change what closes.
