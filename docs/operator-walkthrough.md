# Appendix A. Operator walkthrough

Part of the [phase 1 design](../openspec/specs/roadmap-phase-1/spec.md#shared-sections).

This is the sequence from a clean machine to a merged fix, using a repo called `report` and GitHub issue #42. Steps 1 to 4 are done once per machine, steps 5 to 7 once per repo, and steps 8 to 15 every time.

**Once per machine**

1. **Prerequisites.** Python 3.10+, `git`, `gh` (for GitHub requests), and the `claude` CLI. Log it in, or prepare its API key.
2. **Install the factory CLI.** Clone this repo, then install the launcher from the checkout: `uv venv ~/factory-venv && VIRTUAL_ENV=~/factory-venv uv pip install -e <factory repo>/factory/launcher`, and put `~/factory-venv/bin` on your PATH. No `factory-cli` package is published. This launcher finds the kit in each repo's `factory/` folder and runs that repo's engine version, so repos upgrade independently. It also carries the dashboard, since one dashboard serves every repo.
3. **Machine config.** Run `factory config init`, which creates `~/.factory/config.yaml` with `repos: []` and a `tick` default. It does not create an env file or set modes on the folder. Then fill in:
   - `harnesses` (command paths, models, `${...}` keys)
   - `worktree_root: /home/me/dev/worktree`
   - `tick.every_minutes`
   - the keys: create the env file yourself and run `chmod 600` on it
4. **Check.** Run `factory doctor --as-scheduler`. It must pass before scheduling, because cron starts with an empty environment.

**Once per repo**

5. **Add the kit.** In `/work/report`, run `factory init --github`. It:
   - copies the kit into `factory/`
   - writes `.factory/config/` (`factory.yaml`, `merge-policy.yaml`) and `.factory/.gitignore`
   - creates the GitHub labels (`factory`, `factory:queued`, `factory:needs-human`, and the rest)
   - adds the repo to `repos` in the machine config
6. **Review the settings** in `.factory/config/`: base branch, routing, merge policy, workflows, plugins.
7. **Commit.** Commit `factory/` and `.factory/config/` through a normal pull request. Nothing else from the factory is ever committed.

**Start the services** (once per machine, after the first repo)

8. **Dashboard.** Run `factory dashboard --detach`, then open http://127.0.0.1:8765. To keep it running (macOS):
   - Put `factory` on your PATH, for example `ln -sf <factory repo>/factory/launcher/.venv/bin/factory ~/.local/bin/factory`. The agent starts with almost no PATH, so the install writes the full path of the `factory` it finds.
   - Open a new shell, so `FACTORY_HOME` is set if you use a non-default home. The install copies its value into the agent.
   - Run `factory dashboard install` (add `--port N` to change the port, default 8765). It starts at login, and launchd restarts it when it exits. Logs: `$FACTORY_HOME/logs/dashboard.launchd.log`.
   - Run `factory dashboard status` to check it, and `factory dashboard remove` to undo it. The link keeps the same token across restarts; `factory dashboard --rotate-token` makes a new one.
9. **Scheduler.** Run `factory tick --all-repos` once by hand and check its output, then run `factory schedule install --every 10m`. The dashboard now shows "last tick".

**Every request**

10. **Submit.** Use one of these:
    - label issue #42 `factory` plus a type label such as `bug`
    - drop a folder of markdown files into `.factory/inbox/`
    - run `factory add "Login fails on expired token" --type bug` in the repo
11. **Pick-up.** Within one interval, a tick creates run `login-fails-on-expired-k3m9x`:
    - a branch of that name
    - a worktree at `/home/me/dev/worktree/report/login-fails-on-expired-k3m9x`
    - state at `~/.factory/runs/github.com/acme/report/login-fails-on-expired-k3m9x/`
    - the label `factory:queued` and a comment on the issue

    The run appears on the dashboard at the next refresh. A CLI request skips the wait and starts at once.
12. **Watch.** The dashboard shows stages, tasks, the log tail and token use. To steer a task, add a note on the dashboard, or run `factory note <run>/<task> "..."`.
13. **Answer human stops.**
    - **Where you see it:** the issue gets `factory:needs-human` and a comment, and the run appears under Needs you.
    - **How you answer:** open the decision page, choose, then either copy the command it shows (`factory decide login-fails-on-expired-k3m9x --packet 661cb74d D1=approve`) or press Submit on the dashboard.
    - **Where to run the command:** from any folder, because each run's folder in the factory home records its repo. `factory where <run>` shows every folder of a run.
    - **What happens next:** the engine resumes at once.
14. **Failures.** A failed gate routes the run back automatically, and you see the loop on the stage strip. Only a blocked run needs you; answer its decision page with retry, goto, skip or abort.
15. **Delivery and cleanup.**
    - **Pull request:** opened with `summary.md` as its body and `Closes #42`.
    - **Merge:** a small chore with an explicit type auto-merges. Anything else waits for your review on GitHub.
    - **While it works:** the issue's label follows the run (`factory:running`, `factory:needs-human` when it waits for you, `factory:blocked`), with one comment at each stop and a reminder each day while it still waits.
    - **After merge:** the run is done, the issue is closed and labelled `factory:done`, and the worktree and branches are removed. A worktree that is not clean is removed only when the repo's `cleanup_check` passes; otherwise `factory gc` reports it and leaves it.
    - **Later:** `factory gc` archives the run folder after the retention period.

Useful checks at any time: `factory status`, `factory inbox`, `factory usage`.
