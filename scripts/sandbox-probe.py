#!/usr/bin/env python3
"""Run one command under srt the way the factory runs a cmd task, and say what it needed.

    python3 scripts/sandbox-probe.py --repo PATH [--allow HOST ...] [--mach SERVICE ...] -- CMD [ARG ...]

It builds the srt settings with the engine's own `srt_settings`, sets the engine's own `cache_env`, passes only the
minimal base environment, and points TMPDIR at the task folder. It prints the exit code and the log lines that match
a known sandbox trap, with the fix that module 17A names for it. Use it to find the least a command needs: start with
no --allow and no --mach, then add only what the first failure names.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1] / "factory" / "engine"
sys.path.insert(0, str(ENGINE))

from factory_engine.adapters.worker import sandbox  # noqa: E402
from factory_engine.adapters.worker.runtime import cache_env  # noqa: E402

TRAPS = [
    (r"Operation not permitted", "a write outside the worktree and the task folder: redirect that tool's cache or temp folder"),
    (r"tunnel error|Could not resolve host|Failed to fetch|Connect|ENOTFOUND|connection refused|not on the allow list|Could not transfer artifact",
     "a host the sandbox blocks: add it with --allow (module 17A)"),
    (r"OSStatus -26276|SSLCertVerificationError|x509: |certificate verify failed",
     "the macOS trust store (trustd): add --mach com.apple.trustd.agent"),
    (r"mkdtemp failed|mktemp:", "bare mktemp ignores TMPDIR under srt: give it an explicit template under $TMPDIR"),
]
# Harmless: JLine cannot lock its native library in a temp folder, and Maven runs without it.
IGNORED = re.compile(r"jlinenative")
BASE_ENV = ("PATH", "HOME", "LANG", "LC_ALL", "LC_CTYPE")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True, type=Path, help="a git checkout; the command runs in a copy of it")
    ap.add_argument("--allow", action="append", default=[], help="a host the task may reach (repeatable)")
    ap.add_argument("--mach", action="append", default=[], help="a Mach service the task may look up (repeatable)")
    ap.add_argument("--timeout", type=int, default=240)
    ap.add_argument("--local-binding", action="store_true", help="let the command use local ports (srt allowLocalBinding)")
    ap.add_argument("--show", type=int, default=0, help="print the last N lines of the command's output")
    ap.add_argument("--out", help="the file the task must leave in its task folder, as the engine requires")
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd
    if not cmd:
        ap.error("give the command after --")
    srt = sandbox.require_srt()
    root = Path(tempfile.mkdtemp(prefix="sandbox-probe-"))
    work, task = root / "wt", root / "task"
    (task / "tmp").mkdir(parents=True)
    subprocess.run(["git", "clone", "-q", str(a.repo.resolve()), str(work)], check=True)
    settings = root / "srt-settings.json"
    import json
    settings.write_text(json.dumps(sandbox.srt_settings(work, task, domains=a.allow, mach=a.mach, local_binding=a.local_binding)))
    env = {k: os.environ[k] for k in BASE_ENV if k in os.environ}
    env.update(cache_env(task))
    env.update({"TMPDIR": str(task / "tmp"), "FACTORY_TASK_DIR": str(task), "FACTORY_WORKTREE": str(work)})
    print(f"allow={a.allow or '[]'} mach={a.mach or '[]'} local_binding={a.local_binding} cmd={' '.join(cmd)}", flush=True)
    try:
        r = subprocess.run(sandbox.srt_command(srt, settings, cmd), cwd=work, env=env, capture_output=True, text=True,
                           timeout=a.timeout)
        out, code = r.stdout + r.stderr, r.returncode
    except subprocess.TimeoutExpired as e:
        out, code = (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or ""), 124
    print(f"exit={code}")
    if a.out:
        landed = (task / a.out).is_file()
        print(f"out={a.out} {'written' if landed else 'MISSING: the engine marks this task failed'}")
        if not landed:
            code = code or 3
    if a.show:
        print("\n".join("  | " + ln[:200] for ln in out.splitlines()[-a.show:]))
    seen = set()
    for line in out.splitlines():
        if IGNORED.search(line):
            continue
        for pattern, fix in TRAPS:
            if re.search(pattern, line) and fix not in seen:
                seen.add(fix)
                print(f"  trap: {line.strip()[:160]}\n   fix: {fix}")
    if code != 0 and not seen:
        print("  no known trap matched; last lines:")
        print("\n".join("    " + ln[:160] for ln in out.splitlines()[-6:]))
    shutil.rmtree(root, ignore_errors=True)
    return 0 if code == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
