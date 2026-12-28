---
name: factory-synthesize
description: Write the research report from the gathered sources.
---

Write `report.md`: the answer first, then the evidence, then what is unknown. Every claim cites a source you were given. Say plainly where sources disagree or do not cover a point; never fill a gap with a guess.

## How to cite

The gate `every-claim-has-source` reads `report.md` line by line, so cite in this form:

- Each paragraph, list item and table row is a claim, and each claim cites at least one source: a number such as `[1]`, or the source's address written out.
- End the report with a `## Sources` section that lists each number once, as `[1] <address>`. Use the address exactly as the gather notes give it.
- Cite only addresses that appear in the gather notes you were given. An address from memory fails the gate.
- Put what the sources do not answer under a heading that contains the word "unknown" or "unknowns", such as `## What is unknown`. Lines there, and in the Sources section, need no citation.

## Rules for every factory skill

- **Never ask a question.** You run headless: nobody answers. If you need a person to decide, write a decision packet
  (see the architect skill's format) instead, and stop.
- **Read your inputs from the prompt** and the files it names. Do not browse for more unless the task allows it.
- **Write one artifact** to `$FACTORY_TASK_DIR`, with the file name the task gives you. Write nothing else there except
  `progress.md` (a short note of where you are, so a restart can resume) and the helpers ledger when the task allows helpers.
- **Never commit, push, merge or touch an issue.** The engine does every git and GitHub action.
- **Stay inside your scope.** Edit only the paths in your task's scope, and never the deny paths.
- **Start no subagents** except as the helper policy in your prompt allows.
