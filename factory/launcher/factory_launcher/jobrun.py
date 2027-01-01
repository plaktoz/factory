"""The wrapper the tick starts for one due job: `python -m factory_launcher.jobrun <id> <slot>` (module 16).

It holds the job's lock for the whole run, checks the slot again, records the start before the command runs, and
records the end after. A second wrapper for the same slot, or one started from a stale tick, exits without running.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Callable

from factory_engine import filelock, state
from factory_engine.errors import FactoryError

from . import jobs
from .jobs import Due, Job, JobState

EXTRA_PATH = ("/usr/sbin", "/sbin", "/opt/homebrew/bin", "/usr/local/bin")
KILL_GRACE_SECONDS = 30
NOTIFY_TIMEOUT_SECONDS = 30


def _now() -> datetime:
    return datetime.now().astimezone()


def _log(home: Path, job_id: str, line: str) -> None:
    path = jobs.log_path(home, job_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        f.write(f"{_now().isoformat(timespec='seconds')} jobrun {job_id}: {line}\n")


def job_env(job: Job, base: dict[str, str]) -> dict[str, str]:
    env = {**base, **(jobs.parse_env_file(job.env_file) if job.env_file else {})}
    parts = [p for p in env.get("PATH", "").split(os.pathsep) if p]
    env["PATH"] = os.pathsep.join([*parts, *(p for p in EXTRA_PATH if p not in parts)])
    return env


def _kill_group(proc: subprocess.Popen, grace: float) -> None:
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        proc.wait(timeout=grace)
    except subprocess.TimeoutExpired:
        pass
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    proc.wait()


def _execute(job: Job, home: Path, *, popen: Callable, timeout: float, grace: float,
             lock_fd: int) -> tuple[int | None, str | None]:
    """(exit code, reason). The command's output goes to the job log; env values never do. The command inherits the
    job's flock, so a wrapper killed mid-run leaves the lock held until the command itself exits."""
    if not job.cwd.is_dir():
        _log(home, job.id, f"cwd {job.cwd} is not a folder")
        return None, "no_cwd"
    env = job_env(job, dict(os.environ))
    jobs.log_path(home, job.id).parent.mkdir(parents=True, exist_ok=True)
    with open(jobs.log_path(home, job.id), "ab") as out:
        try:
            proc = popen(list(job.command), cwd=str(job.cwd), env=env, stdin=subprocess.DEVNULL, stdout=out,
                         stderr=subprocess.STDOUT, start_new_session=True, pass_fds=(lock_fd,))
        except OSError as e:
            _log(home, job.id, f"cannot run {job.command[0]!r}: {e.strerror}")
            return None, "not_found"
        try:
            code = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            _kill_group(proc, grace)
            _log(home, job.id, f"timed out after {job.timeout_minutes} minutes; process group killed")
            return proc.returncode, "timeout"
    return code, None if code == 0 else "exit"


def _message(job: Job, code: int | None, reason: str | None, seconds: float) -> str:
    result = "ok" if reason is None else "failed"
    return (f"factory job {job.id}: {result}, reason {reason or 'none'}, exit {code if code is not None else 'none'}, "
            f"{round(seconds)} s")


def send_notify(home: Path, job: Job, command: tuple[str, ...] | None, message: str) -> None:
    """Call notify_command with the message as its last argument. A failure is logged and never fails the job."""
    if not command:
        return
    try:
        r = subprocess.run([*command, message], stdin=subprocess.DEVNULL, capture_output=True,
                           timeout=NOTIFY_TIMEOUT_SECONDS)
        if r.returncode != 0:
            _log(home, job.id, f"notify_command exited {r.returncode}")
    except (OSError, subprocess.SubprocessError) as e:
        _log(home, job.id, f"notify_command failed: {type(e).__name__}: {e}")


def _still_due(job: Job, prior: JobState | None, slot_iso: str, now: datetime) -> bool:
    """True when the slot the tick passed is still the one to run. An `every` slot is consumed once a run started at or
    after it, so a wrapper that wakes late for a slot another wrapper already ran does nothing."""
    if isinstance(job.when, jobs.Every):
        last = datetime.fromisoformat(prior.last_started) if prior and prior.last_started else None
        return last is None or last < datetime.fromisoformat(slot_iso)
    d = jobs.decide(job, prior, now)
    return isinstance(d, Due) and d.slot.isoformat() == slot_iso


def run_job(home: Path, job_id: str, slot_iso: str, *, now: Callable[[], datetime] = _now,
            popen: Callable = subprocess.Popen, notify: Callable = send_notify,
            timeout_seconds: float | None = None, grace_seconds: float = KILL_GRACE_SECONDS) -> int:
    """Run one job for one slot and return the wrapper's exit code. Every reason to run nothing exits 0."""
    try:
        file = jobs.load(home)
    except FactoryError as e:
        print(f"jobrun {job_id}: {e.code}: {e.message}", file=sys.stderr)
        return 0
    job = next((j for j in file.jobs if j.id == job_id), None)
    if job is None or not job.enabled:
        return 0
    lock = jobs.lock_path(home, job_id)
    lock.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(lock, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        if not filelock.try_lock(fd):
            return 0
        started = now()
        prior = jobs.read_state(home, job_id)
        if not _still_due(job, prior, slot_iso, started):
            return 0
        slot = slot_iso
        jobs.write_state(home, JobState(id=job_id, last_slot=slot, last_started=started.isoformat(),
                                        last_finished=None, last_exit=None, reason=None))
        timeout = timeout_seconds if timeout_seconds is not None else job.timeout_minutes * 60
        code, reason = _execute(job, home, popen=popen, timeout=timeout, grace=grace_seconds, lock_fd=fd)
        finished = now()
        jobs.write_state(home, JobState(id=job_id, last_slot=slot, last_started=started.isoformat(),
                                        last_finished=finished.isoformat(), last_exit=code, reason=reason))
        _log(home, job_id, f"finished: {reason or 'ok'}, exit {code}")
        if job.notify == "always" or (job.notify == "on_failure" and reason is not None):
            notify(home, job, file.notify_command, _message(job, code, reason, (finished - started).total_seconds()))
        return 0
    finally:
        os.close(fd)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print("usage: python -m factory_launcher.jobrun <job id> <slot>", file=sys.stderr)
        return 2
    return run_job(state.factory_home(), args[0], args[1])


if __name__ == "__main__":
    sys.exit(main())
