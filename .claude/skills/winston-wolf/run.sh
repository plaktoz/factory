#!/usr/bin/env bash
# The old path of the daily-suite check (#452). The launchd job installed before the rename runs
# `git show origin/main:.claude/skills/winston-wolf/run.sh | bash -s run`, so this file keeps that job passing until the
# owner reinstalls: it maps the WOLF_* settings to SUITE_* and runs daily-suite/run.sh as it is on origin/main.
# Delete this folder once com.factory.daily-suite is loaded and has sent its first message.
# All in one function, so `bash -s` has read the whole file before anything runs.
main() {
  local repo="${SUITE_REPO:-${WOLF_REPO:-$(git -C "$(dirname "$0")" rev-parse --show-toplevel 2>/dev/null)}}"
  export SUITE_REPO="$repo"
  [ -n "${WOLF_REF:-}" ] && export SUITE_REF="${SUITE_REF:-$WOLF_REF}"
  [ -n "${WOLF_OUT:-}" ] && export SUITE_OUT="${SUITE_OUT:-$WOLF_OUT}"
  if [ "${1:-run}" = remove ]; then
    launchctl bootout "gui/$(id -u)/com.factory.winston-wolf" 2>/dev/null
    rm -f "$HOME/Library/LaunchAgents/com.factory.winston-wolf.plist" && echo "removed"; return 0
  fi
  local s; s="$(git -C "$repo" show origin/main:.claude/skills/daily-suite/run.sh 2>/dev/null)" || {
    local n="$HOME/.claude/channels/telegram/notify.sh" m="daily-suite: no origin/main copy of run.sh to run (fetch failed?)"
    [ -x "$n" ] && "$n" "$m" >/dev/null 2>&1; echo "$m" >&2; return 1; }
  printf %s "$s" | bash -s "${1:-run}"
}
main "$@"; exit $?
