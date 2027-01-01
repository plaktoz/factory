---
name: close-batch
description: Close out a merged integration batch. Lists the GitHub issues that the batch's item comments say they finish, and a session closes each one by hand, since a merge into an integration branch closes nothing. Use after the owner merges a batch pull request into main, when the collector still lists finished issues as ready, or when plan-round step 1 runs.
---

An item that merges into an `integration-*` branch writes `Refs #n`, and GitHub closes an issue only for a merge into the default branch. So when the owner merges the batch, nothing closes its issues. This skill finds them, as the process spec says ("Closing out a merged batch").

**The script only reads.** `scripts/close-batch.py` lists the issues and prints the command for each. It never closes, comments on or edits anything, and a session runs every close itself after reading the list (owner decision, 2027-01-01: "close them by hand"). A comment the script misreads can put a wrong line in the list, and nothing more. Two things check this in `scripts/test_close_batch.py`: the script's `gh` wrapper refuses any verb that is not a read, and a test feeds hostile comments through `run` and asserts that no write was requested. A source check that looked for other process calls was removed (process spec, row `2027-01-01-close-batch-choices` D2): Python has too many ways to start a process for a static check to be complete. Nothing in the script should start one beyond `gh` and `git` reads, and a reviewer should look for that in any change.

## Steps

1. **Fetch.** Run `git fetch -q --prune origin`. Done when it exits 0.
2. **List.** Run `python3 -I scripts/close-batch.py`. The commands it prints each name `--repo`, so a `GH_REPO` in your environment cannot point them at another repository. Run only the read commands now; run a close only after step 3 confirms its issue. It lists each top-level `integration-<date>` branch, says whether it is a merged batch, and prints one `close #n` line per issue with the exact close command. Done when you have read every line.
   - A branch that is not a merged batch is left alone. A batch is merged only when a merged pull request into `main` has the branch's tip as its head commit.
   - An item that closes nothing is named with the reason: not merged into the branch, merge commit not in `origin/main`, or late (it merged after the batch). A late item goes back to `main`, and you list it under what waits on the owner.
   - Only the owner's account counts. A `kiv` issue is listed as kept and is never a `close` line.
   - Exit 2 means `gh` or git failed, so nothing was decided: fix the cause and rerun. Never read a failure as "not merged".
3. **Check each line yourself.** For every `close #n` line, open the item's comment on the batch pull request with the `Read with` command the script printed, and read it. Close `#n` only when the comment, as a person reads it, says the item finishes `#n`. The script can be wrong about prose; you are the check. Read every item comment on the batch, not only the listed ones: an item can revert an earlier one (the process spec undoes an item by reverting its merge commit), and both merge commits are still in `origin/main`, so the script still lists the issue the reverted item finished. Drop that line. The script also refuses an item whose merge a later commit reverts with git's standard message ("This reverts commit <sha>") and a batch whose own merge was reverted, but it cannot find a revert with a hand-written message, so read the `Check history` line it prints: the whole range from the batch merge's first parent (`main` as it was before the batch) to `origin/main`, with no length limit. It starts there, not at the merge itself, because a revert committed on the integration branch sits between the two. Done when each line is confirmed or dropped.
4. **Close.** For each confirmed issue, run the command the script printed. A rerun of the script lists nothing new, because every closed issue is gone from the list.
5. **Write the task record lines.** For each closed issue, one line for the pull request's `## Task record`: "closed by hand at the close-out of batch #<n>". Paste each item's own `## Task record` into `docs/tasks.md` through a pull request of its own, as `AGENTS.md` (Delivering, step 8) says. Do not edit `docs/tasks.md` on another branch.
6. **Clean up the branch.** The script printed the commands, each with `--repo`: the open pull requests based on the branch, and for each the two that turn auto-merge off and move it to `main`. GitHub moves an open pull request to `main` when its base branch is deleted, with auto-merge still on, so do these first, then name each under what waits on the owner. With none left, the owner deletes the branch by hand once they agree. The script prints no delete command: a git config or environment key can send a push elsewhere, and no list of those keys is complete (process spec, row `2027-01-01-close-batch-choices` D1). The `integration-*` rule allows deletion. Done when the branch is gone or each open pull request is named.

## The comment format

An item's session adds one comment to the batch pull request, as the process spec says. Write it so the script can read it:

```
Item: #<pull request number> (<a few words about it>).
Closes: #12 #15 #20
```

- `Closes:` is on a line of its own and holds only issue numbers, separated by spaces or commas. `Closes: none` closes nothing. Put everything else in the first line or on lines before it.
- A comment with a `Closes:` line is read by that line alone. A word on it (`Closes: #1 and the docs`) makes it name nothing.
- An issue the item only touches goes in a sentence that starts `Refs`, never on the `Closes:` line.
- A comment with no `Closes:` line is read as the older `Finishes #a, #b and #c.` sentence (the comments of 2026-12-20 to 2026-12-31 use it). That sentence must start after a full stop and end with a full stop or colon right after the last number; anything else lists nothing.
- Write plain lines. A comment with a code fence, an HTML tag or comment, a quote line, an indented block, a reference definition or an odd number of backticks on a line lists nothing, and a backtick on a directive's own line makes it list nothing. A code span in the first line, such as a commit hash, is fine.

## Rules

- The script decides only what to list. You decide what to close, after reading the comment. Do not close an issue that was not listed, and do not edit a batch comment to make an issue appear.
- The owner is the account `gh` is logged in as, the same rule `scripts/open-work.py` uses for decision-sweep markers. Sessions and the owner share one account (`AGENTS.md`), so a second person who runs this script makes their own comments count. Run it only from the owner's login.
- A comment is the record: the owner's account writes it when the item merges, so it is as true as the session that wrote it.
