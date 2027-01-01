#!/usr/bin/env bash
# daily-suite: the daily full-suite check of origin/main. `run` tests, `install` adds the daily launchd job, `remove` deletes it.
# Tests run in a throwaway worktree of origin/main, so a half-edited checkout cannot change the result. The engine and
# launcher venvs are the main checkout's; PYTHONPATH points them at the worktree's code.
set -u
REPO="${SUITE_REPO:-$(git -C "$(dirname "$0")" rev-parse --show-toplevel)}"
OUT="${SUITE_OUT:-$HOME/.factory/daily-suite}"
LABEL="com.factory.daily-suite"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
NOTIFY="$HOME/.claude/channels/telegram/notify.sh"

cleanup() {
  rm -rf "$OUT/lock"
  [ -n "${tree:-}" ] && { git -C "$REPO" worktree remove --force "$tree/wt" 2>/dev/null; rm -rf "$tree"; }
}

run() {
  mkdir -p "$OUT"; local stamp log sha; stamp="$(date +%Y-%m-%d-%H%M)"; log="$OUT/$stamp.log"
  # One run at a time: a second one while the first still tests would double the machine load and skew timings.
  # A lock whose process is gone (a killed run, a reboot) is cleared; one with no pid file counts as gone.
  if ! mkdir "$OUT/lock" 2>/dev/null; then
    local held; held="$(cat "$OUT/lock/pid" 2>/dev/null)"
    if [ -n "$held" ] && kill -0 "$held" 2>/dev/null; then echo "daily-suite is already running" >&2; return 0; fi
    rm -rf "$OUT/lock"; mkdir "$OUT/lock" 2>/dev/null || { echo "daily-suite is already running" >&2; return 0; }
  fi
  echo $$ >"$OUT/lock/pid"
  tree="$(mktemp -d)"; trap cleanup EXIT
  # Three tries, 30 s apart: launchd runs a missed job at wake, before the network is up, so the first try often misses.
  local ferr try fetched=""; for try in 1 2 3; do
    ferr="$(git -C "$REPO" fetch -q origin main 2>&1)" && { fetched=1; break; }
    [ "$try" -lt 3 ] && sleep "${FETCH_WAIT:-30}"
  done
  # The reason goes in the message too: launchd.log is the only other place it shows, and nobody reads that on a red day.
  [ -n "$fetched" ] || {
    echo "fetch failed: $ferr" >"$log"; fail "fetch of origin/main failed: $(printf '%s' "$ferr" | head -1 | cut -c1-160)"; return 1; }
  REF="${SUITE_REF:-origin/main}"; sha="$(git -C "$REPO" rev-parse --short "$REF")"
  git -C "$REPO" worktree add -q --detach "$tree/wt" "$REF" || { fail "could not make a worktree"; return 1; }
  local start; start=$(date +%s); : >"$log"; local bad=""
  echo "origin/main $sha, $(date)" >>"$log"
  for part in engine launcher; do
    # Only the engine venv has xdist; the launcher suite is short enough to run on one core.
    local par="" sel=""; [ "$part" = engine ] && { par="-n 6"; sel='-m "not flaky_under_load"'; }
    ( cd "$tree/wt/factory/$part" && PYTHONUNBUFFERED=1 PYTHONPATH="$tree/wt/factory/engine:$tree/wt/factory/launcher" \
      eval "\"$REPO/factory/$part/.venv/bin/python\" -m pytest tests -q $par $sel -p no:cacheprovider -rfE" ) >>"$log" 2>&1 || bad="$bad $part"
  done
  # Quarantine: tests that pass alone and fail under load run last, alone, with nothing else running. A failure here is real.
  echo "--- quarantined tests, run alone" >>"$log"
  ( cd "$tree/wt/factory/engine" && PYTHONUNBUFFERED=1 PYTHONPATH="$tree/wt/factory/engine" \
    "$REPO/factory/engine/.venv/bin/python" -m pytest tests -q -n 0 -m flaky_under_load -p no:cacheprovider -rfE ) >>"$log" 2>&1
  # Exit 5 means no test is quarantined, which is fine: the list may be empty.
  local q=$?; [ $q -ne 0 ] && [ $q -ne 5 ] && bad="$bad quarantine"
  local mins=$(( ($(date +%s) - start) / 60 ))
  echo "done in ${mins}m; failing:${bad:- none}" >>"$log"
  if [ -n "$bad" ]; then
    fail "origin/main $sha: the$bad suite failed after ${mins}m. $(grep -hE '^(FAILED|ERROR)' "$log" | head -5 | cut -c1-120 | tr '\n' ';') Log: $log"
    return 1
  fi
  echo "ok origin/main $sha in ${mins}m" >"$OUT/last-ok"
  # A day with no message means the check did not run (owner decision 2026-12-15, D1).
  [ -x "$NOTIFY" ] && "$NOTIFY" "daily-suite: ok origin/main $sha in ${mins}m" >/dev/null 2>&1
  return 0
}

fail() { [ -x "$NOTIFY" ] && "$NOTIFY" "daily-suite: $1" >/dev/null 2>&1; echo "daily-suite: $1" >&2; }

install() {
  mkdir -p "$(dirname "$PLIST")" "$OUT"
  cat >"$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array><string>/bin/bash</string><string>-c</string><string>git -C "\$SUITE_REPO" fetch -q origin main; s="\$(git -C "\$SUITE_REPO" show origin/main:.claude/skills/daily-suite/run.sh)" || { n="\$HOME/.claude/channels/telegram/notify.sh"; [ -x "\$n" ] &amp;&amp; "\$n" "daily-suite: no origin/main copy of run.sh to run (fetch failed?)"; exit 1; }; printf %s "\$s" | bash -s run</string></array>
  <key>EnvironmentVariables</key><dict><key>PATH</key><string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string><key>SUITE_REPO</key><string>$REPO</string></dict>
  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>7</integer><key>Minute</key><integer>30</integer></dict>
  <key>StandardOutPath</key><string>$OUT/launchd.log</string><key>StandardErrorPath</key><string>$OUT/launchd.log</string>
</dict></plist>
PL
  echo "wrote $PLIST"; echo "load it: launchctl bootstrap gui/\$(id -u) $PLIST"
}

remove() { launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null; rm -f "$PLIST" && echo "removed"; }

case "${1:-run}" in run) run;; install) install;; remove) remove;; *) echo "usage: run.sh run|install|remove" >&2; exit 2;; esac
