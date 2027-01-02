# Troubleshooting an external tool cheaply

How to find the cause of a fault in a tool you do not own (a CLI, a sandbox, a gateway) without spending a whole session on it. It comes from two investigations on the Codex CLI: the approval popup (#588) and a flaky test (#589). The measured cost is at the end.

## Why it costs what it costs

Every tool call re-reads the whole conversation from the cache. On these two sessions, cache re-reads were 92% to 94% of all tokens, and new tokens were 6% to 8%. So the cost is about the number of calls multiplied by the size of the context, not about how much you print. Printing less helps a little. Making fewer calls, and making them in a small context, helps a lot.

## The approach

1. **Read what is already written before you probe.** The repo's lessons doc, the decision lines and the memory note. The live-run failure in #589 was already in `codex-cli-lessons.md` (lesson 3), and it was read only after a paid call.
2. **Reproduce in one loop, with one summary line per run.** Run the failing thing N times and print only the pass or fail line and the names of the failing items. Eight runs of one command found a flake that failed in seven of them.
3. **Split by one variable at a time, with the cheapest runs.** Serial against parallel, then worker count (0, 2, 4, 10). Three lines of output settled that the cause depended on load, not on any one test.
4. **Read the failing run's own log before you theorise.** The suspected cause in #589 (a shared folder) was wrong, and one worker log named the real error.
5. **Prove the cause with a deliberate fault.** A `which` that sleeps 1.5 s reproduced the error every time, and 0.3 s did not. One call, and the cause was no longer a guess.
6. **Measure the fix against a control.** Failures before: 7 of 8 runs. With the fix: 0 of 12. With the fix reverted: 5 of 6.
7. **Read the source once, and read only the lines you need.** `grep -n` for the message, then `sed -n` for 15 lines. Do not open a whole file.

## What to avoid

- A probe with a different argv from the real one. `--ignore-user-config` without the provider overrides sent a gateway key to the public endpoint.
- A probe script you patch three times. The TUI probe failed twice for a quoting cause that `codex --help` on the same arguments showed in one call.
- Polling. Use one wait with a deadline and print the result once.
- Asserting a number you did not measure. Two such figures were taken out of a decision line before it was committed.

## Keeping the context small

- Put a long probe (many calls, bulk output) in a fresh session or a subagent with a narrow brief, and bring back the conclusion. Its calls run in a small context.
- Ask for a count or a name, not the log. `grep -c`, `uniq -c`, `tail -1`.
- Do not print a large file to find one line.

## Measured cost

| | Total tokens | New tokens |
| --- | --- | --- |
| #588, the popup, one session | 21.8M | 1.29M |
| #589 and two unverified checks, the same session after a clear | 9.0M | 0.94M |

The second is 41% of the first by total tokens and 73% by new tokens. **The goal of under 10% was not met.** Both sessions re-read a context of hundreds of thousands of tokens on every call, so the total follows the number of calls. The step that could reach 10% is the one above that was not tried: run the probe in a fresh, narrow context. Whether that reaches 10% has not been measured.
