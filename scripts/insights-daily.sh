#!/usr/bin/env bash
# insights-daily (issue #458): judge the `★ Insight` blocks the Stop hook spooled, and open one pull request a day that
# adds a docs/insights/<date>-<slug>.md file for each kept one. `run` does the day's run, `install` writes the daily
# launchd job (it loads nothing), `remove` unloads and deletes it.
#
# The model only judges: a headless `claude -p` with read-only tools answers with a JSON list of verdicts, and
# .claude/hooks/insights.py writes the files. Code then checks every file with `records.py --insights`. A refused file
# is deleted and its entry goes back to the spool with the reason; the other files still go out. A change outside
# docs/insights/, a failed model run or a failed check pushes nothing and hands the whole batch back, so a secret never
# reaches the remote. The branch is `insights/<date>`, gets the normal adversarial review and a cost file, and its pull
# request waits for the owner's merge: auto-merge stays off (owner decision 2026-12-22, decision-sweep D2).
#
# Environment: INSIGHTS_REPO (default: this checkout), INSIGHTS_OUT (default ~/.factory/insights-daily),
# INSIGHTS_DATE (default today). Tests set all three and put stub `claude`, `codex` and `gh` on PATH.
set -u
REPO="${INSIGHTS_REPO:-$(git -C "$(dirname "$0")" rev-parse --show-toplevel)}"
OUT="${INSIGHTS_OUT:-$HOME/.factory/insights-daily}"
DATE="${INSIGHTS_DATE:-$(date +%Y-%m-%d)}"
BRANCH="insights/$DATE"
LABEL="com.factory.insights-daily"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
NOTIFY="$HOME/.claude/channels/telegram/notify.sh"

say() { [ -x "$NOTIFY" ] && "$NOTIFY" "insights-daily: $1" >/dev/null 2>&1; echo "insights-daily: $1" >&2; }

cleanup() {
  rm -rf "$OUT/lock"
  git -C "$REPO" for-each-ref --format='%(refname)' refs/insights-open/ 2>/dev/null | while read -r r; do git -C "$REPO" update-ref -d "$r" 2>/dev/null; done
  if [ -n "${tree:-}" ]; then
    git -C "$REPO" worktree remove --force "$tree/wt" 2>/dev/null; rm -rf "$tree"
    git -C "$REPO" branch -q -D "$BRANCH" 2>/dev/null
  fi
}

# Hand the batch back to the spool. With an outcome file, the entries it settles stay out. The judge's drops stay out only
# with --finished, which a run passes once it judged and checked to the end (it may have had nothing to push); a run that
# failed earlier hands the drops back with the rest (issue #522).
handback() { python3 -I "$HOOK" back "$wt" "$@" || say "could not hand the batch back to the spool"; }

# The insights on open `insights/*` pull requests (#519). Until the owner merges one, origin/main does not hold it, so two
# sessions that wrote the same lesson in different words would both be kept. The branches are the head branches of OPEN
# pull requests, asked of GitHub: the repository keeps a merged or closed pull request's branch, and a closed one's lessons
# will never reach main; a pull request from a fork is left out, because its branch is not on origin. Each such branch's docs/insights/*.md is copied to a folder OUTSIDE the worktree ($1), so the
# stray-file check and the push never see it. A branch that cannot be read is skipped and named on stderr, and when `gh`
# fails nothing is shown and that is said: an outage must not drop a lesson. It prints how many files it copied.
open_insights() {
  local dest="$1" name f n=0 heads
  mkdir -p "$dest"
  heads="$(cd "$REPO" && gh pr list --state open --limit 1000 --search 'head:insights/' --json headRefName,isCrossRepository --jq '.[] | select(.isCrossRepository | not) | .headRefName' 2>/dev/null)" || {
    echo "insights-daily: could not ask GitHub for the open pull requests; the judge sees none of them" >&2; echo 0; return 0; }
  while IFS= read -r name; do
    case "$name" in insights/*) ;; *) continue;; esac
    [ "$name" = "$BRANCH" ] && continue
    case "$name" in *[!A-Za-z0-9._/-]*) echo "insights-daily: skipped $name (an odd character in its name)" >&2; continue;; esac
    if ! git -C "$REPO" fetch -q origin "+refs/heads/$name:refs/insights-open/$name" 2>/dev/null; then
      echo "insights-daily: could not fetch $name; its insights are not shown to the judge" >&2; continue
    fi
    while IFS= read -r -d '' f; do
      mkdir -p "$dest/$name"
      git -C "$REPO" show "refs/insights-open/$name:$f" >"$dest/$name/$(basename "$f")" 2>/dev/null && n=$((n + 1))
    done < <(git -C "$REPO" ls-tree -z --name-only "refs/insights-open/$name" -- docs/insights/ 2>/dev/null | grep -z '\.md$' | grep -zv '/README\.md$')
    git -C "$REPO" update-ref -d "refs/insights-open/$name" 2>/dev/null || echo "insights-daily: could not remove refs/insights-open/$name" >&2
  done <<<"$heads"
  echo "$n"
}

judge_prompt() {
  cat <<EOF
You judge the insights that coding sessions in this repository wrote while they worked. Read $BATCH: each line is one
JSON entry {"hash", "session_id", "branch", "timestamp", "text"}. An entry with "refused" was written yesterday and
refused by the check for the reason given; rewrite it without that, or drop it. Read docs/insights/ (the insights kept
so far) and any file of the repository you need. Change nothing.${OPEN_NOTE:-}

For each entry decide:
- Keep it only when it is specific to this repository or its agent harness, and no file in docs/insights/ says it.
- A kept one is rewritten to stand alone in two to five sentences, for a reader who never saw the session. Name the
  pull request, issue, commit, ADR or file it rests on. Write no machine path, e-mail address, token or person's name:
  the file is published.
- Its status is "encoded" when a test or rule in the repository already enforces it; then "encoded_in" names that test
  (path::test_name) or rule file. Otherwise its status is "observed".
- "evidence" lists what it rests on: "PR #n", "issue #n", a commit sha, or repo-relative paths that exist.
- "slug" is a short kebab-case name for the file, unique in this answer.

Answer with only a JSON array, one object per entry, and nothing else:
[{"hash": "<the entry's hash>", "keep": true, "slug": "...", "body": "...", "candidate_rule": "<one line, or empty>",
  "status": "observed", "encoded_in": "", "evidence": ["..."]},
 {"hash": "<the entry's hash>", "keep": false, "reason": "<one line>"}]
EOF
}

run() {
  mkdir -p "$OUT"
  if ! mkdir "$OUT/lock" 2>/dev/null; then
    local held; held="$(cat "$OUT/lock/pid" 2>/dev/null)"
    if [ -n "$held" ] && kill -0 "$held" 2>/dev/null; then
      # A lock a run has held for more than a day is a stalled judging run, not a run in progress: say so once, so the
      # owner learns the job is stuck (sixteenth review; the judge call has no timeout).
      # The lock's age in seconds, from python3 (stat takes different flags on macOS and Linux, and the tests run on both).
      # A failed read is said out loud, so a broken check cannot pass for a healthy short lock (nineteenth review).
      local age
      if ! age="$(python3 -I -c 'import os,sys,time; print(int(time.time() - os.path.getmtime(sys.argv[1])))' "$OUT/lock/pid" 2>/dev/null)"; then
        echo "insights-daily: cannot read the lock's age; not judging whether it is stalled" >&2; age=0
      fi
      # One notice per stall: the marker is written with it, so the next day's run stays quiet (seventeenth review).
      if [ "$age" -gt 86400 ] && [ ! -e "$OUT/lock/stalled-told" ]; then
        touch "$OUT/lock/stalled-told"
        say "a run has held its lock for over a day (pid $held); it is stalled and needs a look"
      fi
      echo "insights-daily is already running" >&2; return 0
    fi
    rm -rf "$OUT/lock"; mkdir "$OUT/lock" 2>/dev/null || { echo "insights-daily is already running" >&2; return 0; }
  fi
  echo $$ >"$OUT/lock/pid"
  tree="$(mktemp -d)"; trap cleanup EXIT
  local ferr; ferr="$(git -C "$REPO" fetch -q origin main 2>&1)" || {
    say "fetch of origin/main failed: $(printf '%s' "$ferr" | head -1 | cut -c1-160)"; return 1; }
  # One pull request a day: a branch already pushed today means today's run went out; the spool waits for tomorrow.
  if [ -n "$(git -C "$REPO" ls-remote --heads origin "$BRANCH" 2>/dev/null)" ]; then
    echo "insights-daily: $BRANCH is already on origin; nothing to do" >&2; return 0
  fi
  wt="$tree/wt"
  git -C "$REPO" worktree add -q --detach "$wt" origin/main || { say "could not make a worktree"; return 1; }
  HOOK="$wt/.claude/hooks/insights.py"; BATCH="$wt/.scratch/insights-batch.jsonl"
  mkdir -p "$wt/.scratch"
  local n; n="$(python3 -I "$HOOK" take "$wt" "$BATCH")" || { say "could not read the spool"; return 1; }
  if [ "$n" = 0 ]; then handback; return 0; fi  # nothing spooled: no model call, no message

  local judged="$OUT/$DATE-judge.json"
  local opened="$tree/open-insights" shown
  shown="$(open_insights "$opened")"
  OPEN_NOTE=""
  if [ "${shown:-0}" -gt 0 ]; then
    OPEN_NOTE="
Insights already on open pull requests are in $opened, one folder per branch. Read them too: drop an entry whose lesson one of them already says."
  fi
  # --setting-sources project and --strict-mcp-config keep the owner's user settings, plugins and MCP servers out of the
  # judge, which reads text copied from sessions (the same isolation the worker adapter uses; fourteenth review).
  local jrc=0
  ( cd "$wt" && INSIGHTS_JUDGE=1 claude -p --output-format json --setting-sources project --strict-mcp-config \
      --tools Read,Grep,Glob \
      --permission-mode dontAsk "$(judge_prompt)" ) >"$judged" 2>"$OUT/$DATE-judge.err" || jrc=$?
  if [ "$jrc" -ne 0 ]; then
    handback; say "the judging run failed (exit $jrc); the $n spooled insights wait for tomorrow"; return 1
  fi
  local written; written="$(python3 -I "$HOOK" write "$wt" "$judged" "$DATE")" || {
    handback; say "the judging run gave no verdicts; the $n spooled insights wait for tomorrow"; return 1; }

  # The model has read-only tools; this is the check that it changed nothing else.
  local stray; stray="$(git -C "$wt" status --porcelain --untracked-files=all | cut -c4- | grep -v '^docs/insights/')"
  if [ -n "$stray" ]; then
    handback; say "the run changed files outside docs/insights ($(printf '%s' "$stray" | head -3 | tr '\n' ' ')); nothing was pushed"
    return 1
  fi

  local outcome="$OUT/$DATE-outcome.tsv" passed=() refused=() f problems
  : >"$outcome"
  # A verdict write() refused (a bad slug, a file that exists) is already in the verdicts; every written file is checked.
  for f in $written; do
    if problems="$(cd "$wt" && python3 -I scripts/docs-check/records.py --insights "$f")"; then
      passed+=("$f")
    else
      printf '%s\t%s\n' "$f" "$(printf '%s\n' "$problems" | grep "^records: $f: " | sed "s|^records: $f: ||" | tr '\n' ';' | sed 's/;$//')" >>"$outcome"
      refused+=("$(basename "$f")"); rm -f "$wt/$f"
    fi
  done
  local note=""; [ ${#refused[@]} -gt 0 ] && note="; refused ${refused[*]} (kept in the spool with the reason)"
  if [ ${#passed[@]} -eq 0 ]; then
    handback --finished "$outcome"; [ -n "$note" ] && say "no insight passed the check$note"; return 0
  fi

  local run_id; run_id="$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1])).get("session_id") or "unknown")' "$judged")"
  git -C "$wt" switch -q -C "$BRANCH" && git -C "$wt" add -- "${passed[@]}" &&
    git -C "$wt" commit -q -m "Add the insights of $DATE (${#passed[@]} files)" -m "$(printf '%s\n' "${passed[@]}")" \
      -m "Agent-Run: $run_id" || { handback "$outcome"; say "could not commit the insights; nothing was pushed"; return 1; }

  # The normal adversarial review (owner decision 2026-12-22, D2 choice 4): its verdict goes in the pull request body.
  local review rv=ok
  review="$(cd "$wt" && python3 -I .claude/skills/adversarial-review/review.py run \
    "Add the insights a daily headless run judged from the sessions of $DATE, one docs/insights file each.")" || rv=failed
  local folder; folder="$(printf '%s\n' "$review" | head -1)"
  [ -d "$folder" ] && { mkdir -p "$OUT/$DATE-review"; cp "$folder"/*.md "$OUT/$DATE-review/" 2>/dev/null; }

  ( cd "$wt" && python3 -I scripts/task-record.py write >/dev/null ) && git -C "$wt" add docs/retro &&
    git -C "$wt" commit -q -m "Record the task cost for $BRANCH" -m "Agent-Run: $run_id" ||
    { handback "$outcome"; say "could not write the cost file; nothing was pushed"; return 1; }
  git -C "$wt" push -q origin "HEAD:refs/heads/$BRANCH" || { handback "$outcome"; say "push of $BRANCH failed"; return 1; }
  for f in "${passed[@]}"; do printf '%s\tok\n' "$f" >>"$outcome"; done
  handback --finished "$outcome"

  local body; body="$(pr_body "$rv" "$OUT/$DATE-review" "$wt")"
  local url; url="$(cd "$wt" && gh pr create --base main --head "$BRANCH" --title "Insights of $DATE" --body "$body")" || {
    say "pushed $BRANCH, but could not open its pull request; open it by hand$note"; return 1; }
  say "${#passed[@]} insight(s) in $url, which waits for your merge (auto-merge is off)$note"
  return 0
}

# The pull request body. A review line that holds a machine path, an e-mail address or a token shape is left out,
# since the body is public: records.py's INSIGHT_LEAKS decides, as it does for the insight files. $3 is the worktree.
pr_body() {
  local lens
  printf 'One file per insight that the daily run kept from the sessions of %s (issue #458).\n\n' "$DATE"
  printf 'Auto-merge is off: this waits for the owner'"'"'s merge (owner decision 2026-12-22, decision-sweep D2).\n\n'
  printf '## Adversarial review\n\nThe review run %s.\n' "$1"
  for lens in "$2"/*.md; do
    [ -f "$lens" ] || continue
    printf '\n### %s\n\n' "$(basename "$lens" .md)"
    python3 -I "$3/scripts/docs-check/records.py" --strip-leaks < "$lens"
  done
  printf '\n🤖 Generated with [Claude Code](https://claude.com/claude-code)\n'
}

install() {
  mkdir -p "$(dirname "$PLIST")" "$OUT"
  # launchd reads no shell profile, so the job loads ~/.config/env.sh for the model login, as the dashboard's launch
  # script does (process row 2026-12-15-dashboard-agent-login). It runs origin/main's copy of this script.
  cat >"$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array><string>/bin/bash</string><string>-c</string><string>[ -f "\$HOME/.config/env.sh" ] &amp;&amp; . "\$HOME/.config/env.sh"; git -C "\$INSIGHTS_REPO" fetch -q origin main; s="\$(git -C "\$INSIGHTS_REPO" show origin/main:scripts/insights-daily.sh)" || { n="\$HOME/.claude/channels/telegram/notify.sh"; [ -x "\$n" ] &amp;&amp; "\$n" "insights-daily: no origin/main copy of the script to run (fetch failed?)"; exit 1; }; printf %s "\$s" | bash -s run</string></array>
  <key>EnvironmentVariables</key><dict><key>PATH</key><string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string><key>INSIGHTS_REPO</key><string>$REPO</string></dict>
  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>7</integer><key>Minute</key><integer>0</integer></dict>
  <key>StandardOutPath</key><string>$OUT/launchd.log</string><key>StandardErrorPath</key><string>$OUT/launchd.log</string>
</dict></plist>
PL
  echo "wrote $PLIST"; echo "load it: launchctl bootstrap gui/\$(id -u) $PLIST"
}

remove() { launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null; rm -f "$PLIST" && echo "removed"; }

case "${1:-run}" in run) run;; install) install;; remove) remove;; *) echo "usage: insights-daily.sh run|install|remove" >&2; exit 2;; esac
