# Scheduled jobs: lessons from the first job

What the first scheduled job, a daily `claude -p` run on a knowledge-base repo, taught us. Read it before you add a job to `~/.factory/jobs.yaml`. The file, its keys and the tick are in [the field guide](../guide.html), "Run your own commands on a schedule", and in the drivers spec, "Scheduled jobs".

The first job took five runs on 2027-01-01 to produce a merged pull request. Four of them ended with exit 0 and no pull request. Each stopped on one missing permission, and each stop was invisible to the factory.

## 1. Exit 0 is not success

The wrapper records the exit code of the command, and a headless `claude -p` run exits 0 when it stops to ask a question nobody can answer. With `notify: always`, the message said `ok` for all four stalled runs.

- Decide what a good run leaves behind before you schedule it: a merged pull request, a new commit on a branch, a changed file. Check that, not the exit code.
- Look at `~/.factory/logs/job-<id>.log`, not only at `~/.factory/jobs/<id>.json`. A stalled run ends with a question to you in the log.
- A job's own skill should say what "done" is (the kb skill prints the PR URL).

## 2. A headless run has no one to approve anything

An interactive session asks. A `claude -p` run denies, or stops and prints the question, and the job ends. Every tool, path and command the pipeline uses must be allowed before the first scheduled slot.

| Stop we hit | Cause | Fix |
| --- | --- | --- |
| `Not logged in` | launchd gives the tick no shell environment | put the credentials in the job's `env_file`, or source the file your shell uses in the command (`zsh -c "source ~/.config/env.sh && exec claude …"`) |
| Tavily `Unauthorized` | the search keys lived in the shell, not in the job | same as above |
| Serper `permission-denied` | the repo's allow list named one search tool | allow each tool the skills call, by its full name (`mcp__serper-search__google_search`) |
| Write to `raw/url/` denied | edits need a permission mode | `--permission-mode acceptEdits` in the command, plus `Edit` and `Write` rules for the folders the pipeline writes |
| `mv` and `mkdir` denied | Bash commands are not edits | allow each by path (`Bash(mv raw/*)`) |
| Read of the scrape folder denied | the folder was in the system temp area | see lesson 3 |

Find every stop in one pass. List the tools and commands the skills name (`grep` the skill files for `mcp__`, `Bash`, `mv`, `mkdir`), and allow them together. Fixing one stop per run cost one run each.

## 3. Keep the pipeline's files inside the repo

The scrape step wrote its queue and article text to the system temp folder (`/var/folders/…/T/kb-scrape-*`). A headless run could not read it, even with a matching `Read` rule, and the run stopped with only some articles saved.

The fix that held (pull request #260 in the kb repo) moved the folder to `.scratch/scrape/<run>/`, inside the repo and gitignored. Use a gitignored folder in the repo for anything a pipeline writes in one step and reads in the next. Permission rules are written for the project, and the OS cleans temp folders.

## 4. Test the way the scheduler runs it

- **Use the real tick, not a hand run.** Run the command the scheduler recorded (`ProgramArguments` in `~/Library/LaunchAgents/com.factory.tick.plist`: the `factory` script, or `<python> -m factory_launcher`, then `tick --all-repos`), with the `PATH` and `FACTORY_HOME` from the same file, and look for the job in `jobs_started` in `tick.json` under that home.
- **Use a short test slot.** Set `when: {at: "HH:MM"}` two or three minutes ahead, run the tick after it, and read the state file. The tick runs every 10 minutes, so a job starts up to 10 minutes after its time.
- **Probe before you pay.** The guide's probe sends `say ok` with the job's own environment and executable. It does not run the job's command, which is the whole pipeline. Run that first, because a full run takes 10 to 15 minutes and spends tokens.
- **A second tick in the same minute usually starts nothing.** The slot is already recorded, so `jobs_started: []` right after a start is not a failure. A tick that runs before the first wrapper has written its state can still spawn a second wrapper and list the job; the job's lock makes that wrapper exit, so the command runs once.

## 5. Things to check on the machine

- **The scheduler runs the command that `schedule install` recorded, and it follows the checkout it was installed from.** Start from that entry, not from your shell's `PATH`, because two installs can differ. It is an editable install, so that checkout must be at a commit that has the jobs step, or the tick ignores `jobs.yaml`. The recorded command is either the `factory` script or `<python> -m factory_launcher`; read it with `plutil -p ~/Library/LaunchAgents/com.factory.tick.plist` (`ProgramArguments`). For the script, its first line names the interpreter (`head -1 <script>`); for `-m`, the first argument is the interpreter. Ask that interpreter for the source: `<interpreter> -c "import factory_launcher; print(factory_launcher.__file__)"`.
- **The tick itself can fail before it reports.** A repo folder that was deleted made the sync raise and stopped the tick, and a missing `gh` does the same (issue #539). The first is fixed on the branch `plaktoz/jobs-cron-when`, which is not merged yet. The jobs pass runs before the sync, so a tick that crashes in the sync has still started its jobs, and leaves `tick.json` at the old time. A stale `last_tick` therefore means the tick did not finish, not that no job ran. Check the job's own state file (`last_started`) and its log before you start the job again.
- **`launchctl` shows the exit code of the last tick, not of your job.** A tick that exits 1 has failed in its own code.
- **A loaded entry keeps its old `PATH`.** After `factory schedule install`, run `launchctl bootout` and `bootstrap`, or the tick keeps the old environment.
- **Another session can move the checkout.** The installed `factory` reads whatever commit that folder is on. We set it to the jobs branch, and later it was back on `origin/main` (`git reflog` in that checkout shows what moved it), so the scheduled tick ran the old code and crashed on a deleted repo folder again. Check the checkout's commit (`git -C <checkout> log --oneline -1`) and that your fix is in it before you trust a run, and merge a fix to `main` instead of leaving a machine checkout on a branch.
- **Secrets stay out of `jobs.yaml` and out of git.** Keep `env_file` at mode 600. Do not print a value when you test: a command that echoes its environment writes it into the job log.

## 6. Leave the job in a state you can trust

- **Reset the test slot.** The job stays on the last `when` you wrote. After the test passes, set the real time, or it runs on the test slot the next day.
- **Clean up a stalled run.** It leaves a branch and untracked files in the repo. The next run stops on untracked files in its own output paths, and deleting the branch does not remove them (a checked-out branch cannot be deleted at all). Save the files first, with `git stash push -u` (a plain `git stash` skips untracked files), because switching to the main branch can be refused while the branch has changes that would be overwritten. Then switch to the main branch, delete the stalled branch, and drop the stash when you no longer need what is in it.
- **Keep a backup of `jobs.yaml`.** It is not in git. Copy it before you edit it. A proper backup is issue #545.

## A checklist for the next job

1. Write down what a good run leaves behind, and how you will check it.
2. List every tool, path and command the job uses, and allow each in the project's settings.
3. Put the credentials in an `env_file` (mode 600), or source your shell file in the command.
4. Keep every file the pipeline writes inside the repo, in a gitignored folder.
5. Run the probe, then a full run on a short slot through the real tick.
6. Read the log, and confirm the result in the repo (a merged pull request or a new commit).
7. Reset `when` to the real time, and remove any leftover branch.

Checked 2027-01-01 against pull requests #260 and #261 in the kb repo, the drivers spec and the launcher at commit `833276b`. The job was `claude -p /kb-daily-autocommit` with `--permission-mode acceptEdits` through the IBM gateway on macOS.
