"""The LaunchAgent that keeps the dashboard running on macOS (issue #250, step 3; module 15, module 16).

`install` writes ~/Library/LaunchAgents/com.factory.dashboard.plist and loads it with launchctl. The agent runs the
foreground server, through a small launch script that loads ~/.config/env.sh first, with RunAtLoad and KeepAlive, so launchd starts it at login and again when it exits. `remove`
unloads it and deletes the file. Linux (a systemd user unit) is not in scope in phase 1, and this module says so.

`runner` is the launchctl call, so tests can record calls instead of loading anything. It takes an argument list and
returns an object with `returncode`, `stdout` and `stderr` (subprocess.CompletedProcess has all three).
"""

from __future__ import annotations

import os
import plistlib
import platform
import subprocess
import sys
from pathlib import Path
from typing import Callable

from factory_engine.errors import FactoryError

LABEL = "com.factory.dashboard"
Runner = Callable[[list[str]], object]

# launchd never reads ~/.zshrc, so the agent has no ANTHROPIC_* login unless it loads the owner's env file itself
# (decision 2026-12-15-dashboard-agent-login). `set -a` exports every name the file sets, with or without `export`.
LAUNCH_SCRIPT = """#!/bin/sh
env_file="$HOME/.config/env.sh"
if [ -f "$env_file" ]; then
  set -a
  . "$env_file"
  set +a
else
  echo "dashboard-launch: $env_file not found; starting without a login" >&2
fi
exec "$@"
"""


def _system() -> str:
    return "Darwin" if sys.platform == "darwin" else "Linux" if sys.platform.startswith("linux") else platform.system()


def _default_agents() -> Path:
    return Path.home() / "Library" / "LaunchAgents"


def _default_runner() -> Runner:
    def run(argv: list[str]):
        return subprocess.run(argv, capture_output=True, text=True, check=False)
    return run


def _factory_command() -> list[str]:
    """The `factory` script on PATH, else this interpreter. The agent starts with almost no PATH, so the entry names an
    absolute path, and a list keeps an interpreter path with spaces as one argument (as schedule.py does)."""
    import shutil
    found = shutil.which("factory")
    return [found] if found else [sys.executable, "-m", "factory_launcher"]


def _write_launch_script(home: Path) -> Path:
    script = home / "bin" / "dashboard-launch"
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text(LAUNCH_SCRIPT)
    script.chmod(0o755)
    return script


def plist_doc(port: int, *, home: Path, command: list[str], log_dir: Path) -> dict:
    """The LaunchAgent document. The server runs in the foreground (no --detach): launchd must see it exit, so that
    KeepAlive restarts it, and so that a taken port (dashboard.port_in_use) is seen as a failure."""
    log = log_dir / "dashboard.launchd.log"
    return {
        "Label": LABEL,
        "ProgramArguments": [str(home / "bin" / "dashboard-launch"), *command, "dashboard", "--port", str(port)],
        "RunAtLoad": True,
        "KeepAlive": True,
        "StandardOutPath": str(log),
        "StandardErrorPath": str(log),
        # launchd gives an agent a bare PATH; the engine this starts needs the installer's, to find `claude` (as schedule.py does).
        "EnvironmentVariables": {"FACTORY_HOME": str(home), "PATH": os.environ.get("PATH", "/usr/bin:/bin")},
    }


def _plist_path(folder: Path) -> Path:
    return folder / f"{LABEL}.plist"


def _check_mac(system: str | None, verb: str) -> str:
    sysname = system or _system()
    if sysname != "Darwin":
        raise FactoryError("config.invalid", f"`factory dashboard {verb}` is macOS only in phase 1; this is {sysname}",
                           hint="Linux is not in scope in phase 1: start the dashboard with `factory dashboard` in a terminal, or write your own systemd user unit")
    return sysname


def _launchctl(runner: Runner, argv: list[str]):
    return runner(["launchctl", *argv])


def install(*, home: Path, port: int, target_dir: Path | None = None, system: str | None = None,
            runner: Runner | None = None) -> Path:
    """Write the agent and load it. An agent already loaded is unloaded first, so a new port takes effect."""
    _check_mac(system, "install")
    folder = target_dir or _default_agents()
    folder.mkdir(parents=True, exist_ok=True)
    run = runner or _default_runner()
    log_dir = home / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    path = _plist_path(folder)
    _write_launch_script(home)
    if path.exists():
        _launchctl(run, ["bootout", f"gui/{os.getuid()}", str(path)])
    path.write_bytes(plistlib.dumps(plist_doc(port, home=home, command=_factory_command(), log_dir=log_dir)))
    done = _launchctl(run, ["bootstrap", f"gui/{os.getuid()}", str(path)])
    if done.returncode != 0:
        detail = (getattr(done, "stderr", "") or "").strip() or f"exit {done.returncode}"
        # config.invalid: no catalogue code names a failed launchctl call, and adding one changes section 18.
        raise FactoryError("config.invalid", f"launchctl could not load {path}: {detail}",
                           hint=f"run `launchctl print gui/$(id -u)/{LABEL}` to see why")
    return path


def remove(*, target_dir: Path | None = None, system: str | None = None, runner: Runner | None = None) -> bool:
    """Unload the agent and delete its file. True when a file was removed; the server it started stops with it."""
    _check_mac(system, "remove")
    folder = target_dir or _default_agents()
    path = _plist_path(folder)
    if not path.exists():
        return False
    run = runner or _default_runner()
    _launchctl(run, ["bootout", f"gui/{os.getuid()}", str(path)])
    path.unlink()
    return True
