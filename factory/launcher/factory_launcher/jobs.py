"""Scheduled jobs (module 16, "Scheduled jobs"): the machine's ~/.factory/jobs.yaml, the slot rule, and job state.

The tick calls `due_jobs` and `start` for each due job. `start` runs `python -m factory_launcher.jobrun` detached, and
that wrapper checks the slot again under the job's own lock, so the tick never waits for a job and never writes state.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timedelta, timezone, tzinfo
from pathlib import Path
from typing import Literal, Union

import yaml
from croniter import CroniterBadCronError, croniter

from factory_engine.atomic import write_json_atomic
from factory_engine.errors import FactoryError
from factory_engine.validate import validate

from .schedule import interval_seconds

JOBS_FILE = "jobs.yaml"
_DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
_LOOK_BACK_DAYS = 8
_ENV_KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

Notify = Literal["on_failure", "always", "never"]
Reason = Literal["exit", "timeout", "no_cwd", "not_found"]


@dataclass(frozen=True)
class At:
    time: time
    days: frozenset[int] | None  # weekday numbers, Monday 0; None is every day


@dataclass(frozen=True)
class Every:
    seconds: int


@dataclass(frozen=True)
class Cron:
    expr: str  # five fields, local wall time; checked by `_cron_checked`


When = Union[At, Every, Cron]


@dataclass(frozen=True)
class Job:
    id: str
    cwd: Path
    command: tuple[str, ...]
    when: When
    timeout_minutes: int
    late_minutes: int = 720
    env_file: Path | None = None
    notify: Notify = "on_failure"
    enabled: bool = True


@dataclass(frozen=True)
class JobsFile:
    jobs: tuple[Job, ...] = ()
    notify_command: tuple[str, ...] | None = None


@dataclass(frozen=True)
class JobState:
    """Mirrors factory/schemas/job-state.schema.json."""

    id: str
    last_slot: str | None
    last_started: str | None
    last_finished: str | None
    last_exit: int | None
    reason: Reason | None
    schema_version: int = 1


@dataclass(frozen=True)
class Due:
    slot: datetime


@dataclass(frozen=True)
class Missed:
    slot: datetime
    minutes_late: int


# ---- jobs.yaml ----------------------------------------------------------------------------------------------------

def jobs_path(home: Path) -> Path:
    return home / JOBS_FILE


def _expand(p: str) -> Path:
    return Path(os.path.expanduser(p))


def _cron_checked(expr: str) -> str:
    """Five plain fields only: croniter also takes `@daily` and a sixth (seconds) field, which this file does not. A
    job that can never match (`0 0 31 2 *`) is refused, because it is a mistake and would sit silent."""
    if len(expr.split()) != 5 or expr.strip().startswith("@"):
        raise FactoryError("config.invalid", f"cron {expr!r} is not five fields", hint='write "minute hour day month weekday"')
    if re.search(r"(?<![A-Za-z])[RrHh]", expr):
        # croniter's R (random) and H (hashed) fields pick a different minute for each iterator, so the tick and the
        # wrapper could disagree about the slot. A job's slot must be the same every time it is asked.
        raise FactoryError("config.invalid", f"cron {expr!r} uses R or H, which are not fixed times",
                           hint="write fixed minutes and hours, such as 30 7 * * 1-5")
    try:
        croniter(expr).get_next(datetime)
    except (CroniterBadCronError, ValueError, KeyError) as e:
        raise FactoryError("config.invalid", f"cron {expr!r} is not valid: {type(e).__name__}",
                           hint='write "minute hour day month weekday", for example "30 7 * * 1-5"') from None
    return " ".join(expr.split())


def _when(raw: dict) -> When:
    if "every" in raw:
        return Every(interval_seconds(raw["every"]))
    if "cron" in raw:
        return Cron(_cron_checked(raw["cron"]))
    hh, mm = raw["at"].split(":")
    days = frozenset(_DAYS.index(d) for d in raw["days"]) if "days" in raw else None
    return At(time(int(hh), int(mm)), days)


def load(home: Path) -> JobsFile:
    """The jobs file, checked whole. Any problem refuses the whole file with config.invalid; a missing file is no jobs.
    A job's cwd is not checked here: a missing folder is a failed run (no_cwd), so one moved repo stops only its job."""
    path = jobs_path(home)
    if not path.is_file():
        return JobsFile()
    try:
        doc = yaml.safe_load(path.read_text())
    except (OSError, UnicodeDecodeError) as e:
        raise FactoryError("config.invalid", f"{path}: cannot read it ({type(e).__name__})",
                           hint="make the file readable UTF-8 text") from None
    except yaml.YAMLError as e:
        raise FactoryError("config.invalid", f"{path}: not YAML: {e}", hint="fix the YAML syntax") from None
    validate(doc, "jobs", file=str(path))
    jobs: list[Job] = []
    seen: set[str] = set()
    for raw in doc["jobs"]:
        jid = raw["id"]
        if jid in seen:
            raise FactoryError("config.invalid", f"{path}: job {jid!r} is listed twice", hint="give each job its own id")
        seen.add(jid)
        env_file = _expand(raw["env_file"]) if "env_file" in raw else None
        if env_file is not None:
            try:
                parse_env_file(env_file)
            except FactoryError as e:
                raise FactoryError("config.invalid", f"{path}: job {jid!r}: {e.message}", hint=e.hint) from None
        try:
            when = _when(raw["when"])
        except FactoryError as e:
            raise FactoryError("config.invalid", f"{path}: job {jid!r}: {e.message}", hint=e.hint) from None
        jobs.append(Job(
            id=jid, cwd=_expand(raw["cwd"]), command=tuple(raw["command"]), when=when,
            timeout_minutes=raw["timeout_minutes"], late_minutes=raw.get("late_minutes", 720), env_file=env_file,
            notify=raw.get("notify", "on_failure"), enabled=raw.get("enabled", True),
        ))
    notify_command = tuple(doc["notify_command"]) if "notify_command" in doc else None
    return JobsFile(tuple(jobs), notify_command)


def parse_env_file(path: Path) -> dict[str, str]:
    """KEY=VALUE lines, read as text and never run. An error names the line number, never a value."""
    try:
        text = Path(path).read_text()
    except OSError as e:
        raise FactoryError("config.invalid", f"env_file {path}: cannot read it ({e.strerror})",
                           hint="create the file or fix env_file") from None
    out: dict[str, str] = {}
    for n, line in enumerate(text.splitlines(), start=1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("export "):
            s = s[len("export "):].lstrip()
        key, eq, value = s.partition("=")
        key = key.strip()
        if not eq or not _ENV_KEY.match(key):
            raise FactoryError("config.invalid", f"env_file {path}: line {n} is not KEY=VALUE",
                               hint="write each line as KEY=VALUE, with a key of letters, digits and _")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        out[key] = value
    return out


# ---- the slot rule ------------------------------------------------------------------------------------------------

def _localize(naive: datetime, tz: tzinfo | None) -> datetime:
    return naive.astimezone() if tz is None else naive.replace(tzinfo=tz)


def _exists(naive: datetime, tz: tzinfo | None) -> bool:
    back = _localize(naive, tz).astimezone(timezone.utc).astimezone(tz)
    return back.replace(tzinfo=None) == naive


def _slot_on(day: date, at: time, tz: tzinfo | None) -> datetime:
    """The slot's instant on one day. A wall time a spring-forward change skips moves to the first minute that exists.
    A wall time a fall-back change repeats is its first pass (fold 0), so both passes name the same slot."""
    naive = datetime.combine(day, at)
    while not _exists(naive, tz):
        naive += timedelta(minutes=1)
    return _localize(naive, tz)


def _latest_cron_slot(when: Cron, now: datetime, tz: tzinfo | None) -> datetime | None:
    """The latest slot at or before `now`. Matches are wall-clock minutes, found on naive times so a DST change never
    enters croniter; each is placed with `_slot_on`'s rule (a skipped time moves forward, a repeated one is its first
    pass). When the clock went back, a match later on the wall clock can be earlier in real time. `back` is the most the
    zone's offset fell over the look-back window (an hour in New York, three in Antarctica/Casey in 2020), so the walk
    starts that far past `now` and stops once a match is that much older than the best one found."""
    local = now.astimezone(tz)
    wall = local.replace(tzinfo=None, second=0, microsecond=0)
    floor = wall - timedelta(days=_LOOK_BACK_DAYS)
    # A zone can change offset at any hour, so sample every hour of the window, not once a day.
    offsets = [(now - timedelta(hours=h)).astimezone(tz).utcoffset() for h in range(_LOOK_BACK_DAYS * 24 + 1)]
    back = max(max(offsets) - local.utcoffset(), timedelta(0))  # the offset the clock fell, if it fell at all
    walk = croniter(when.expr, wall + back + timedelta(minutes=1))  # one minute past now, as `at` includes the current minute
    best: datetime | None = None
    best_wall = wall
    while True:
        try:
            match = walk.get_prev(datetime)
        except (CroniterBadCronError, ValueError):
            break
        if match < floor or (best is not None and match < best_wall - back):
            break
        slot = _slot_on(match.date(), match.time(), tz)
        instant = slot.astimezone(timezone.utc)
        if instant <= now and (best is None or instant > best.astimezone(timezone.utc)):
            best, best_wall = slot, match
    return best


def _latest_slot(when: At | Cron, now: datetime, tz: tzinfo | None) -> datetime | None:
    if isinstance(when, Cron):
        return _latest_cron_slot(when, now, tz)
    today = now.astimezone(tz).date()
    for back in range(_LOOK_BACK_DAYS + 1):
        day = today - timedelta(days=back)
        if when.days is not None and day.weekday() not in when.days:
            continue
        slot = _slot_on(day, when.time, tz)
        if slot.astimezone(timezone.utc) <= now:
            return slot
    return None


def _parse(ts: str | None) -> datetime | None:
    return datetime.fromisoformat(ts) if ts else None


def decide(job: Job, state: JobState | None, now: datetime, *, tz: tzinfo | None = None) -> Due | Missed | None:
    """Whether `job` is due at `now` (tz-aware). Pure. Slots are wall-clock times in `tz`, the machine's zone by default."""
    if not job.enabled:
        return None
    if isinstance(job.when, Every):
        started = _parse(state.last_started) if state else None
        if started is None or (now - started).total_seconds() >= job.when.seconds:
            return Due(now)
        return None
    now = now.astimezone(timezone.utc)  # a zone's own arithmetic ignores fold, which a fall-back hour needs
    slot = _latest_slot(job.when, now, tz)
    if slot is None:
        return None
    last = _parse(state.last_slot) if state else None
    if last is not None and last >= slot.astimezone(timezone.utc):
        return None
    late = now - slot.astimezone(timezone.utc)
    if late > timedelta(minutes=job.late_minutes):
        return Missed(slot, int(late.total_seconds() // 60))
    return Due(slot)


# ---- state --------------------------------------------------------------------------------------------------------

def state_path(home: Path, job_id: str) -> Path:
    return home / "jobs" / f"{job_id}.json"


def lock_path(home: Path, job_id: str) -> Path:
    return home / "jobs" / f"{job_id}.lock"


def log_path(home: Path, job_id: str) -> Path:
    return home / "logs" / f"job-{job_id}.log"


def read_state(home: Path, job_id: str) -> JobState | None:
    """The job's last run, or None when there is none or the file is unusable, so a damaged file makes the job due
    rather than stopping the tick."""
    path = state_path(home, job_id)
    try:
        doc = json.loads(path.read_text())
        validate(doc, "job-state", file=str(path))
        st = JobState(**doc)
        for ts in (st.last_slot, st.last_started, st.last_finished):
            parsed = _parse(ts)
            if parsed is not None and parsed.utcoffset() is None:
                return None
    except (OSError, ValueError, TypeError, FactoryError):
        return None
    return st


def write_state(home: Path, st: JobState) -> None:
    doc = asdict(st)
    validate(doc, "job-state", file=str(state_path(home, st.id)))
    write_json_atomic(state_path(home, st.id), doc)


# ---- the tick's side ----------------------------------------------------------------------------------------------

def due_jobs(home: Path, now: datetime) -> tuple[list[tuple[Job, datetime]], list[str]]:
    """Each due job with its slot, and one log line for each missed slot. An invalid file raises config.invalid."""
    due: list[tuple[Job, datetime]] = []
    missed: list[str] = []
    for job in load(home).jobs:
        d = decide(job, read_state(home, job.id), now)
        if isinstance(d, Due):
            due.append((job, d.slot))
        elif isinstance(d, Missed):
            missed.append(f"job {job.id}: slot {d.slot.isoformat()} skipped, {d.minutes_late} minutes late "
                          f"(late_minutes {job.late_minutes})")
    return due, missed


def start(job: Job, slot: datetime, *, home: Path) -> int:
    """Start the job's wrapper in its own session and return its pid. The tick does not wait for it."""
    log = log_path(home, job.id)
    log.parent.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "FACTORY_HOME": str(home)}
    with open(log, "ab") as out:
        proc = subprocess.Popen([sys.executable, "-m", "factory_launcher.jobrun", job.id, slot.isoformat()],
                                cwd=str(home), env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                                start_new_session=True)
    return proc.pid
