---
name: decision-sweep
description: Collect every open GitHub issue and internal task that waits on the owner's decision, put them on a decision page with Claude's understanding of each for the owner to confirm, and turn the answers into a self-contained prompt that writes each decision back to its GitHub issue so the work can be picked up later. Use when the owner asks what needs their decision, wants to clear the decision backlog, or asks to approve the open specs.
---

The decisions this skill collects are the ones `plan-round` leaves out. Each answer goes back onto its GitHub issue as a comment, so the record outlives the page, the branch and the session, and the next `plan-round` run finds the issue ready. Each card also states **Claude's understanding** of what the issue's author wants, so the owner can mark it wrong before anything is built on it.

## Steps

1. **Collect.** From the repo root run `python3 -I scripts/open-work.py collect --json > .scratch/decision-sweep/items.json` (create the folder first) and `python3 -I scripts/open-work.py collect` for the table. Read each `judge` row as `plan-round` step 2 says and keep those that wait on a decision. Done when you have the `decision` rows plus the judged ones, and each `kiv` issue is absent.
2. **Read each one in full.** Read the issue body and every comment (`gh issue view <n> --comments`), or the task item, the plan box or the ADR, and the code or spec it names. Done when you can say, for each, what the author asked for, what is already settled, and what is left to choose.
3. **Triage** as the `decision-page` skill's step 1 says, with one addition: approving a `[Spec]` issue is always the owner's (`AGENTS.md`, Delivering step 2), so it is always a card. Anything you decide yourself goes in `docs/decisions.md` and in the hand-over list under "Decided without you". Done when every item is fixed, decided and logged, made a task, or a card.
4. **Write the cards** in `.scratch/decision-sweep/<date>.json` to the `decision-page` schema, with `"prompt": "full"` and a `preamble` (below) on the page, and on each card:
   - `source`: where it lives, as `issue #<n> "<title>" <url>`, `docs/tasks.md item <n>`, or the ADR's path.
   - `understanding`: two or three sentences in your words: what the author wants, why, and what would count as done. Write it so the author can say "yes, that" or "no". Quote the author where a phrase carries the intent.
   - `writeback`: exactly what the session applying the answer posts and changes, for example `Comment on #452 with the decision; remove the question label.`
   - `question`, `today`, `after`, `preview` and options as `decision-page` asks. A spec approval has three options: `approve` (as written), `approve-with-changes` (the note says which), and `rework` (the note says what is wrong).

   Put at most five cards on a page and make at most one page a day (`AGENTS.md`). Order the cards by what they unblock. Tell the owner how many are left for the next page. Done when every card has the three fields above.
5. **Render and prove the page** with `decision-page` steps 4 to 6 (its "Full prompt" section has the line format). Done when the render shows no warning for `source`, `understanding` or `writeback`, and the check prints `ALL CHECKS PASSED`.
6. **Hand over** the page path and one line per card in the owner's words, plus the "Decided without you" list. Done when the owner has both.
7. **Apply the pasted prompt**, one card at a time, in the order the prompt lists them. The preamble says what to do. For each card:
   1. **Write back.** Post the comment on the source issue (`gh issue comment <n> --body-file <file>`), quoting the card's whole block from the prompt. Then change the labels the card's `writeback` names. Posting on an issue in this repo is not a stop trigger.
   2. **Record in the repo** what `decision-page` step 8 records, when the decision changes a spec, a `Decisions` row or an ADR. An internal task's decision goes in the pull request's `## Task record`.
   3. **Check it.** Run `python3 -I scripts/open-work.py collect` again. A decided issue is now `ready`. A `NOT SURE` card or a wrong understanding is still `decision`. Done when every card's issue is in the bucket its answer puts it in.

## The preamble

The preamble is the prompt's first paragraph and is pasted with it, so it says everything a new session needs:

> These are the owner's decisions from the decision-sweep page of `<date>` in `plaktoz/factory`. Each block below names its source, the question, Claude's understanding of what the author wants ("not marked wrong by the owner", or WRONG with the owner's correction in the note), the option chosen, and the options not chosen. For each block, in order: post the whole block as a comment on its source issue, ending with the line `<!-- decision-sweep: decided -->`, or `<!-- decision-sweep: open -->` when the block says NOT SURE or the understanding is WRONG. For an approved spec, start the comment with `Spec approved by the owner on <date>`; for `approve-with-changes`, first edit the issue body to the approved text, so the issue says what is built. Before posting, read the issue's comments: when one already carries this page's date and card, the block was applied, so skip it. Then do what its "Write back" line says, and remove the `question` label from a decided block. A block marked NOT SURE gets an answer to its question in the comment, keeps its labels, and nothing is applied. A WRONG understanding gets the owner's correction quoted and is asked again on the next page. Record decisions that change a spec or a `Decisions` row as `AGENTS.md` (Deciding) says. Then run `python3 -I scripts/open-work.py collect` and report each issue's bucket.

## Rules

- The comment on the issue is the record that work picks up from. The page in `.scratch/` is deleted, as `decision-page` step 9 says, after each card is written back.
- The collector reads markers and approvals only from the account `gh` is logged in as, which sessions and the owner share. So a marker records an answer the owner gave on the page. Write it only from a pasted prompt, never from your own judgment.
- The last marker on an issue wins. A `question` label on an issue means a new question, whatever the marker says, because applying a block removes that label.
- A spec rejected with `rework` gets the owner's note in its comment and the `open` marker, so it comes back on the next page once its author edits the issue.
