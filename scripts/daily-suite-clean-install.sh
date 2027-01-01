#!/usr/bin/env bash
# daily-suite-clean-install (issue #531): bring this machine's `factory` command to a known good state. It fetches the
# latest origin/main into the checkout (fast-forward only), rebuilds the venv beside the old one, smoke-tests it, and only
# then swaps it in, so a failed build cannot leave the machine with no `factory` command.
#
#   scripts/daily-suite-clean-install.sh [--repo <path>] [--venv <path>] [--dry-run]
#
# Defaults: --repo is this checkout, --venv is ~/factory-venv. Exit 0 on success, 1 when a step fails and the old state is
# kept, 2 on a usage error. `--dry-run` prints each step and changes nothing; it applies the same refusals as a real run
# (a dirty checkout, a commit origin/main lacks), so it stops there and does not list the build steps. Every step is safe to run twice.
#
# The issue also named two launchd steps: take the old `com.factory.winston-wolf` job out, and write the `daily-suite`
# entry. Both were done by hand on 2027-01-01 (PR #552 deleted the winston-wolf stub and its `run.sh remove`), so this
# script does neither, and it never calls `launchctl`. Loading a job stays the owner's step (daily-suite spec).
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
VENV="${HOME}/factory-venv"
DRY=0

usage() { echo "usage: $0 [--repo <path>] [--venv <path>] [--dry-run]" >&2; exit 2; }
while [ $# -gt 0 ]; do
  case "$1" in
    --repo) [ $# -ge 2 ] || usage; REPO="$2"; shift 2;;
    --venv) [ $# -ge 2 ] || usage; VENV="$2"; shift 2;;
    --dry-run) DRY=1; shift;;
    *) usage;;
  esac
done

say() { echo "clean-install: $*"; }
step() { if [ "$DRY" = 1 ]; then say "would run: $*"; else say "run: $*"; fi; }
fail() { say "$1; the old state is kept" >&2; exit 1; }

[ -d "$REPO/.git" ] || [ -f "$REPO/.git" ] || fail "$REPO is not a git checkout"
NEW="$VENV.new"
OLD="$VENV.old"

# The script removes and renames folders, so it touches only a virtual environment (a folder with a pyvenv.cfg) or a
# path that does not exist. `--venv "$HOME"` is refused before anything happens.
is_venv() { [ -f "$1/pyvenv.cfg" ]; }
# A venv that works: its command exits 0 and prints its usage. The swap decides by this, not by a folder merely existing,
# because a killed run can leave <venv> half built next to a good <venv>.old. The probe must change nothing, so it is run with
# PYTHONDONTWRITEBYTECODE=1 (an editable install would otherwise write .pyc files into the checkout, also under --dry-run).
# It is given 20 seconds (CLEAN_INSTALL_PROBE_SECONDS, for the tests; a value that is not a whole number of seconds from 1 up
# is 20) and then its whole process group is killed, so a launcher that starts a child and waits cannot leave one behind, and
# a command that hangs cannot stop a repair. It looks at the exit status and at the text: `(echo usage: factory; exit 42)` is not
# a working command. The probe's group and temp file are also removed if the script is interrupted (probe_cleanup).
PROBE_PID=""; PROBE_OUT=""; BUILDING=""
probe_cleanup() {
  [ -n "$PROBE_PID" ] && { kill -9 -- "-$PROBE_PID" 2>/dev/null; kill -9 "$PROBE_PID" 2>/dev/null; wait "$PROBE_PID" 2>/dev/null; }
  [ -n "$PROBE_OUT" ] && rm -f "$PROBE_OUT"
  PROBE_PID=""; PROBE_OUT=""
}
# An interrupt during the build also removes <venv>.new, because uv can create the folder before it writes pyvenv.cfg and the
# next run would then refuse it as "not a virtual environment". Only a folder this run began building (BUILDING), never one it found.
run_cleanup() { probe_cleanup; [ -n "$BUILDING" ] && rm -rf "$BUILDING"; BUILDING=""; }
trap 'run_cleanup; exit 130' INT TERM HUP
trap run_cleanup EXIT
works() {
  is_venv "$1" && [ -x "$1/bin/factory" ] || return 1
  local rc n secs="${CLEAN_INSTALL_PROBE_SECONDS:-20}"
  case "$secs" in ''|*[!0-9]*|0) secs=20;; esac
  PROBE_OUT="$(mktemp)" || return 1
  set -m   # the job gets its own process group, so the whole group can be killed
  PYTHONDONTWRITEBYTECODE=1 "$1/bin/factory" --help >"$PROBE_OUT" 2>&1 &
  PROBE_PID=$!
  set +m
  for n in $(seq 1 $(( secs * 2 ))); do kill -0 "$PROBE_PID" 2>/dev/null || break; sleep 0.5; done
  if kill -0 "$PROBE_PID" 2>/dev/null; then probe_cleanup; return 1; fi
  wait "$PROBE_PID"; rc=$?
  PROBE_PID=""
  [ "$rc" = 0 ] && grep -q '^usage: factory' "$PROBE_OUT"; rc=$?
  rm -f "$PROBE_OUT"; PROBE_OUT=""
  return "$rc"
}
for d in "$VENV" "$NEW" "$OLD"; do
  if [ -e "$d" ] && ! is_venv "$d"; then fail "$d exists and is not a virtual environment (no pyvenv.cfg); it is left alone"; fi
done

# 1. Download: fast-forward the checkout to origin/main. Refuse, and change nothing, when it holds uncommitted changes or
# commits origin/main does not have.
step "git -C $REPO fetch origin main"
if [ "$DRY" = 0 ]; then
  git -C "$REPO" fetch -q origin main || fail "git fetch failed"
fi
if [ -n "$(git -C "$REPO" status --porcelain --untracked-files=no 2>/dev/null)" ]; then
  fail "the checkout has uncommitted changes"
fi
ahead="$(git -C "$REPO" rev-list --count origin/main..HEAD 2>/dev/null)" || fail "origin/main is not known in the checkout (git fetch origin main first)"
if [ "$ahead" != 0 ]; then
  fail "the checkout has commits origin/main does not have"
fi
step "git -C $REPO merge --ff-only origin/main"
if [ "$DRY" = 0 ]; then
  git -C "$REPO" merge -q --ff-only origin/main || fail "the checkout could not be fast-forwarded"
fi

# 1b. A run killed during the swap leaves the good venv at <venv>.old, and at <venv> either nothing or a half-built one.
# Put the good one back first, so it is never the copy that gets deleted. A broken <venv> is moved aside (never deleted, and
# never mv'd onto, which would nest the good venv inside it), so the restore is a rename onto a path that does not exist.
if [ -e "$OLD" ] && works "$OLD" && ! works "$VENV"; then
  if [ -e "$VENV" ]; then
    ASIDE="$VENV.broken.$$"
    step "mv $VENV $ASIDE   (a half-built venv a killed run left)"
    [ "$DRY" = 0 ] && { mv "$VENV" "$ASIDE" || fail "could not move the broken $VENV aside"; }
  fi
  step "mv $OLD $VENV   (a run that was killed mid-swap left the good venv there)"
  [ "$DRY" = 0 ] && { mv "$OLD" "$VENV" || fail "could not restore $OLD to $VENV"; }
fi

# 2. The venv: build a new one beside the old one with the recipe in the guide, using the old one's Python when it has one.
PYVER=""
if [ -x "$VENV/bin/python" ]; then PYVER="$("$VENV/bin/python" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null)"; fi
step "rm -rf $NEW"
[ "$DRY" = 0 ] && rm -rf "$NEW"
step "uv venv $NEW --relocatable${PYVER:+ --python $PYVER}"
step "VIRTUAL_ENV=$NEW uv pip install -e $REPO/factory/launcher"
if [ "$DRY" = 1 ]; then
  step "smoke-test $NEW: factory --help, import factory_engine factory_launcher, editable targets are $REPO"
  step "swap: mv $VENV $OLD; mv $NEW $VENV; rm -rf $OLD"
  exit 0
fi
BUILDING="$NEW"
uv venv -q "$NEW" --relocatable ${PYVER:+--python "$PYVER"} || { rm -rf "$NEW"; fail "uv venv failed"; }
VIRTUAL_ENV="$NEW" uv pip install -q -e "$REPO/factory/launcher" || { rm -rf "$NEW"; fail "uv pip install failed"; }

# Smoke test: the command runs, both packages import, and the editable install points at --repo.
works "$NEW" || { rm -rf "$NEW"; fail "the new venv's factory --help failed"; }
"$NEW/bin/python" -c "import factory_engine, factory_launcher" 2>/dev/null || { rm -rf "$NEW"; fail "the new venv cannot import factory_engine and factory_launcher"; }
# uv writes one .pth file per package, with no trailing newline, so `cat` would join two paths into one line.
targets="$(for f in "$NEW"/lib/python*/site-packages/*.pth; do [ -f "$f" ] && { cat "$f"; echo; }; done 2>/dev/null)"
for pkg in engine launcher; do
  printf '%s\n' "$targets" | grep -qxF "$REPO/factory/$pkg" || { rm -rf "$NEW"; fail "the new venv's editable target for $pkg is not $REPO/factory/$pkg"; }
done

# 3. Swap: only now is the old venv touched. A <venv>.old that is still here, with a <venv> that works, is a copy an earlier
# run made and may go. It is never deleted while <venv> is not a working venv, because then it may be the only good copy.
if [ -e "$VENV" ]; then
  if works "$VENV"; then rm -rf "$OLD"; elif [ -e "$OLD" ]; then rm -rf "$NEW"; fail "$VENV does not work and $OLD exists; neither is deleted"; fi
  mv "$VENV" "$OLD" || { rm -rf "$NEW"; fail "could not move the old venv aside"; }
fi
BUILDING=""   # from here $NEW is the swap's to handle, and the rollback below owns what is left
if ! mv "$NEW" "$VENV"; then
  # $VENV may now be a half-made folder: move it aside, so the rollback is a rename onto a missing path, not a nest. <venv>.new
  # and <venv> are siblings, so the rename is atomic and this cannot happen on one filesystem; it covers a --venv that is a
  # mount point, where mv copies and can stop partway. No test reaches it (nothing here can make a same-device rename half-happen).
  [ -e "$VENV" ] && mv "$VENV" "$VENV.broken.$$"
  [ -e "$OLD" ] && mv "$OLD" "$VENV"
  fail "could not move the new venv into place"
fi
rm -rf "$OLD"
say "done: $VENV is built from $REPO"
