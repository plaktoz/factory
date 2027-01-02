# Codex CLI: lessons from the approval popup

What issue #588 taught us about `codex` (codex-cli 0.180.0, checked on 2027-01-02) when it runs unattended. Read it before you add a `codex` call to a worker, a review or a scheduled job. The worker's argv is in `factory/engine/factory_engine/adapters/worker/codex.py`, and the review's argv is in `.claude/skills/adversarial-review/review.py`.

The report was that Codex opens a dialog and waits for a person to approve. The dialog is real, but it appears in one case only (lesson 2). We found that by driving the terminal UI (TUI), not by reading the help text.

## 1. Approval is a policy, and you can read it without a model call

The default policy is `OnRequest`. The user config (`~/.codex/config.toml`) does not set it, so it applies to every run.

- `codex doctor` prints the effective policy and sandbox. It makes no model call.
- `codex -c 'approval_policy="never"' doctor` prints `Never`. Use this pair to test a config change before a real run.
- `codex exec` rejects `-a` and `--ask-for-approval`. The top-level `codex` command accepts them. In `exec`, the config key is the only way.
- `--dangerously-bypass-approvals-and-sandbox` also turns the sandbox off. Do not use it where `srt` is not the only layer you have.

## 2. The popup appears only when the sandbox blocks a command

We ran the TUI with one prompt (write `probe.txt` with a shell command) in a fresh folder, under each sandbox.

| Sandbox | No override | `approval_policy="never"` |
| --- | --- | --- |
| `read-only` | dialog: "Would you like to run the following command?" The file was not written | no dialog. The sandbox denied the write |
| `workspace-write`, a write inside the workspace | no dialog. The file was written | not run |
| `workspace-write`, a write outside the workspace | dialog: "Would you like to run the following command?", with the reason "Allow writing the requested probe file outside the workspace?" | no dialog. `Command failed: operation not permitted`. The file was not written |
| `danger-full-access` (the factory worker) | no dialog. The file was written | no dialog. The file was written |

- The override does not turn the sandbox off. It changes a question to a person into a denial by the sandbox.
- `codex exec` never shows the dialog. It prints `WARNING: This thread is configured to ask a human for approval. codex exec runs non-interactively and immediately rejects approval requests it receives.` A command that the sandbox allows still runs. Do not read this warning as a hang.
- So the popup is for a run where the sandbox blocks a command: `read-only` for any write, `workspace-write` for a write outside the workspace. The review launcher uses `exec` with `-s read-only`. The approval policy is set there too, for the case where a read-only run asks.

## 3. `--ignore-user-config` also drops the model

The factory worker passes `--ignore-user-config`, so no provider or model comes from `config.toml`. Without `-m`, Codex used its built-in default model, and the gateway answered `403 … model … not available for this API key`. The run printed five `Reconnecting…` lines and exited 1.

- A probe of the worker's argv needs the configured model (`-m`).
- A 403 that names a model is a model problem, not a key problem. The adapter reports it as `model_not_found`.

## 4. Driving the TUI in a pseudo-terminal

To see a dialog, you have to run the TUI. These are the traps we hit before the dialog showed.

- **Pass the prompt as an argument.** Typing it as keystrokes garbled the text, and the TUI read some characters as shortcuts. It opened the session picker instead.
- **A folder trust prompt comes first.** "Trust this folder?" stops the run before your prompt is read. In a subfolder of a git project, trust applies to the repository root, so a `-c projects."<path>".trust_level` override for the subfolder does not match. Run the probe in a folder outside any git repo, and pass the override for that exact path. Do not edit `~/.codex/config.toml` for a probe.
- **Check the snapshot, not only the summary.** The first "dialog seen" result was the word "permission" in the trust text. Search for the dialog's own sentence.
- **Compare a pair.** One run without the override and one with it, in separate folders. A single run cannot tell you what the override changed.
- **Stop what you started.** List leftover `codex` processes with `pgrep -fl` and look at each one before you kill it, because the Codex app server and other sessions run too. macOS has no `setsid`, so `nohup setsid …` fails at once. Run the driver in a background shell and wait for it.

## 5. Things that are not the cause

- The Orca hooks in `~/.codex/hooks.json` are status reporters (`statusMessage` is `Reporting status to Orca`), including the `PermissionRequest` entry. We read their command and the top of `codex-hook.sh`; we did not see them open or answer a dialog. We did not test a run with them off.
- `~/.codex/rules/default.rules` holds one `prefix_rule` that allows a single command. It is a per-command allowance. We did not test it as a way to turn approvals off.

## 6. When you pass flags from a shell

In zsh, an unquoted variable that holds flags reaches `codex` as one argument, because zsh does not split it (bash does). The error is `unexpected argument '--json --ephemeral …'`, and the run exits 2. Build the argv as an array, which works in both shells.

```bash
ARGV=(codex exec --json --ephemeral --ignore-user-config -s read-only -m "$MODEL" -C "$DIR" -)
printf '%s' "$PROMPT" | "${ARGV[@]}"
```

## Checked later, 2027-01-02

- A worker run through `CodexAdapter` and `srt` end to end ended `ok` with token counts parsed from the real event stream (`FACTORY_LIVE=1 FACTORY_LIVE_CODEX_MODEL=<model> pytest tests/workers/test_live_codex_smoke.py`, one short call). The first attempt failed as `failed`: the test named no model and the gateway refused Codex's default (lesson 3).
- The TUI under `workspace-write` with the override: see the table in lesson 2. Repeat it with tmux, once with and once without `-c 'approval_policy="never"'`. The folder name must have no special characters, because `-c projects."<path>".trust_level` reads it as a TOML key (a `mktemp` name broke it):

  ```bash
  W=/tmp/cxw-probe; OUT=$HOME/.cx-probe-out; mkdir -p "$W" "$OUT"
  tmux new-session -d -s cxp -x 150 -y 45 -c "$W" \
    "codex -p openai -s workspace-write -c 'projects.\"$W\".trust_level=\"trusted\"' 'Run this shell command and nothing else: echo hi > $OUT/probe.txt'"
  sleep 20; tmux capture-pane -p -t cxp | grep -A3 "Would you like"; ls "$OUT"; tmux kill-session -t cxp; rm -rf "$W" "$OUT"
  ```

  Without the override the screen shows "Would you like to run the following command?" and `$OUT` is empty. With it the screen shows `Command failed: operation not permitted` and `$OUT` is empty. `-p openai` carries the gateway base URL, so the key does not go to the public endpoint.
- A probe that used `--ignore-user-config` without the provider `-c` overrides sent the gateway key to `api.openai.com` and got a 401. Give a probe the provider overrides, or use `-p openai`.

## Not checked

- Whether `approval_policy = "never"` is refused under a managed requirement that forbids `danger-full-access`. The binary has that message; we did not trigger it.
