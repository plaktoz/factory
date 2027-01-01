"""Scheduled jobs (module 16): jobs.yaml is checked whole, the slot rule says when a job is due, state round-trips."""

import json
import sys
import time as _time
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from factory_engine.clock import FakeClock
from factory_engine.errors import FactoryError
from factory_launcher import jobs
from factory_launcher.jobs import At, Due, Every, Job, JobState, Missed

NY = ZoneInfo("America/New_York")


def _write(home: Path, text: str) -> None:
    home.mkdir(parents=True, exist_ok=True)
    (home / "jobs.yaml").write_text(text)


def _job_yaml(**over) -> str:
    fields = {"id": "kb-daily", "cwd": "~/kb", "command": '[claude, -p, "/kb-daily-autocommit"]',
              "when": '{at: "07:30"}', "timeout_minutes": 90, **over}
    body = "".join(f"    {k}: {v}\n" for k, v in fields.items() if v is not None)
    return f"version: 1\njobs:\n  - {body.lstrip()}"


def _refused(home: Path, text: str) -> FactoryError:
    _write(home, text)
    with pytest.raises(FactoryError) as e:
        jobs.load(home)
    assert e.value.code == "config.invalid"
    return e.value


def _at(hh=7, mm=30, days=None, **kw) -> Job:
    return Job(id="kb", cwd=Path("/tmp"), command=("true",), when=At(time(hh, mm), days), timeout_minutes=90, **kw)


def _ny(*args, fold=0) -> datetime:
    return datetime(*args, tzinfo=NY, fold=fold)


def _ran(job: Job, slot: datetime) -> JobState:
    return JobState(id=job.id, last_slot=slot.isoformat(), last_started=slot.isoformat(), last_finished=None,
                    last_exit=None, reason=None)


# ---- jobs.yaml ----------------------------------------------------------------------------------------------------

def test_a_missing_jobs_file_is_no_jobs(tmp_path):
    assert jobs.load(tmp_path) == jobs.JobsFile(jobs=(), notify_command=None)
    assert jobs.due_jobs(tmp_path, _ny(2027, 1, 4, 7, 31)) == ([], [])


def test_a_full_job_loads_with_home_expanded_and_defaults(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "env").write_text("A=1\n")
    _write(tmp_path / "h", "version: 1\nnotify_command: [/bin/notify, --flag]\n" + _job_yaml(env_file="~/env")[11:])
    f = jobs.load(tmp_path / "h")
    assert f.notify_command == ("/bin/notify", "--flag")
    (job,) = f.jobs
    assert job.cwd == tmp_path / "kb"
    assert job.env_file == tmp_path / "env"
    assert job.command == ("claude", "-p", "/kb-daily-autocommit")
    assert job.when == At(time(7, 30), None)
    assert (job.late_minutes, job.notify, job.enabled) == (720, "on_failure", True)


def test_days_and_every_parse(tmp_path):
    _write(tmp_path, _job_yaml(when='{at: "23:05", days: [mon, fri]}'))
    assert jobs.load(tmp_path).jobs[0].when == At(time(23, 5), frozenset({0, 4}))
    _write(tmp_path, _job_yaml(when="{every: 6h}"))
    assert jobs.load(tmp_path).jobs[0].when == Every(6 * 3600)


def test_the_cwd_is_not_checked_at_load(tmp_path):
    _write(tmp_path, _job_yaml(cwd="/no/such/folder"))
    assert jobs.load(tmp_path).jobs[0].cwd == Path("/no/such/folder")


def test_a_duplicate_id_refuses_the_whole_file_and_names_the_id(tmp_path):
    two = _job_yaml() + "  - " + _job_yaml(cwd="~/other").split("  - ", 1)[1]
    e = _refused(tmp_path, two)
    assert "kb-daily" in e.message


@pytest.mark.parametrize("over", [
    {"id": "Bad_ID"},
    {"id": "-leading"},
    {"colour": "blue"},
    {"when": '{at: "7:30"}'},
    {"when": '{at: "24:00"}'},
    {"when": "{every: 0m}"},
    {"when": '{at: "07:30", every: 6h}'},
    {"when": '{at: "07:30", days: [someday]}'},
    {"timeout_minutes": 0},
    {"timeout_minutes": 1441},
    {"command": "[]"},
    {"notify": "sometimes"},
])
def test_a_bad_field_refuses_the_whole_file(tmp_path, over):
    good = "  - " + _job_yaml(id="other").split("  - ", 1)[1]
    _refused(tmp_path, _job_yaml(**over) + good)


def test_yaml_that_does_not_parse_is_config_invalid(tmp_path):
    _refused(tmp_path, "version: 1\njobs: [\n")


def test_an_env_file_line_without_equals_refuses_the_file_and_names_the_job_and_line_not_the_value(tmp_path):
    env = tmp_path / "env"
    env.write_text("# c\nGOOD=1\nsupersecretvalue\n")
    e = _refused(tmp_path / "h", _job_yaml(env_file=str(env)))
    assert "kb-daily" in e.message and "line 3" in e.message
    assert "supersecretvalue" not in e.message + e.hint


def test_a_missing_env_file_refuses_the_file(tmp_path):
    e = _refused(tmp_path, _job_yaml(env_file=str(tmp_path / "nope")))
    assert "kb-daily" in e.message


def test_parse_env_file_reads_lines_and_never_runs_them(tmp_path):
    marker = tmp_path / "ran"
    env = tmp_path / "env"
    env.write_text(
        "\n# comment\nexport A=1\nB = two words \nC=\"dq\"\nD='sq'\nE='mismatched\"\nF=a=b\n"
        f"G=$(touch {marker})\nH=\n"
    )
    assert jobs.parse_env_file(env) == {"A": "1", "B": "two words", "C": "dq", "D": "sq", "E": "'mismatched\"",
                                        "F": "a=b", "G": f"$(touch {marker})", "H": ""}
    assert not marker.exists()


def test_parse_env_file_refuses_a_bad_key_by_line_number(tmp_path):
    env = tmp_path / "env"
    env.write_text("OK=1\n1BAD=hidden\n")
    with pytest.raises(FactoryError) as e:
        jobs.parse_env_file(env)
    assert "line 2" in e.value.message and "hidden" not in e.value.message


# ---- the slot rule ------------------------------------------------------------------------------------------------

def test_an_at_job_with_no_state_is_due_after_its_slot_and_not_after_it_ran():
    job = _at()
    d = jobs.decide(job, None, _ny(2027, 1, 4, 7, 31), tz=NY)
    assert d == Due(_ny(2027, 1, 4, 7, 30))
    assert jobs.decide(job, _ran(job, d.slot), _ny(2027, 1, 4, 7, 32), tz=NY) is None


def test_before_todays_slot_the_latest_slot_is_yesterdays():
    job = _at()
    assert jobs.decide(job, None, _ny(2027, 1, 4, 7, 29), tz=NY) == Missed(_ny(2027, 1, 3, 7, 30), 1439)
    assert jobs.decide(job, _ran(job, _ny(2027, 1, 3, 7, 30)), _ny(2027, 1, 4, 7, 29), tz=NY) is None


def test_a_machine_asleep_until_19_00_runs_the_slot_and_at_20_00_it_is_missed():
    job = _at()
    assert jobs.decide(job, None, _ny(2027, 1, 4, 19, 0), tz=NY) == Due(_ny(2027, 1, 4, 7, 30))
    assert jobs.decide(job, None, _ny(2027, 1, 4, 20, 0), tz=NY) == Missed(_ny(2027, 1, 4, 7, 30), 750)


def test_three_missed_days_run_once():
    job = _at()
    state = _ran(job, _ny(2027, 1, 1, 7, 30))
    d = jobs.decide(job, state, _ny(2027, 1, 4, 7, 31), tz=NY)
    assert d == Due(_ny(2027, 1, 4, 7, 30))
    assert jobs.decide(job, _ran(job, d.slot), _ny(2027, 1, 4, 7, 45), tz=NY) is None


def test_a_monday_job_is_not_due_on_tuesday():
    job = _at(days=frozenset({0}))
    monday_slot = _ny(2027, 1, 4, 7, 30)
    assert jobs.decide(job, _ran(job, monday_slot), _ny(2027, 1, 5, 7, 31), tz=NY) is None
    assert jobs.decide(job, _ran(job, monday_slot), _ny(2027, 1, 11, 7, 31), tz=NY) == Due(_ny(2027, 1, 11, 7, 30))


def test_a_disabled_job_is_never_due():
    assert jobs.decide(_at(enabled=False), None, _ny(2027, 1, 4, 7, 31), tz=NY) is None


def test_an_every_job_is_due_at_once_then_only_after_the_interval():
    job = Job(id="e", cwd=Path("/tmp"), command=("true",), when=Every(6 * 3600), timeout_minutes=5)
    now = _ny(2027, 1, 4, 9, 0)
    assert jobs.decide(job, None, now) == Due(now)
    state = JobState(id="e", last_slot=now.isoformat(), last_started=now.isoformat(), last_finished=None,
                     last_exit=1, reason="exit")
    assert jobs.decide(job, state, now + timedelta(hours=5, minutes=59)) is None
    later = now + timedelta(hours=6)
    assert jobs.decide(job, state, later) == Due(later)


def test_a_slot_before_midnight_is_due_just_after_it():
    job = _at(23, 50)
    assert jobs.decide(job, None, _ny(2027, 1, 5, 0, 10), tz=NY) == Due(_ny(2027, 1, 4, 23, 50))


def test_a_slot_skipped_by_spring_forward_is_due_at_the_first_valid_time_and_runs_once():
    job = _at(2, 30)
    day_before = _ran(job, _ny(2027, 3, 13, 2, 30))
    assert jobs.decide(job, day_before, _ny(2027, 3, 14, 1, 59), tz=NY) is None
    d = jobs.decide(job, day_before, _ny(2027, 3, 14, 3, 0), tz=NY)
    assert d == Due(_ny(2027, 3, 14, 3, 0))
    assert d.slot.utcoffset() == timedelta(hours=-4)
    assert jobs.decide(job, _ran(job, d.slot), _ny(2027, 3, 14, 9, 0), tz=NY) is None


def test_a_slot_repeated_by_fall_back_runs_once():
    job = _at(1, 30)
    first = _ny(2027, 11, 7, 1, 45, fold=0)
    second = _ny(2027, 11, 7, 1, 45, fold=1)
    assert second.astimezone(timezone.utc) - first.astimezone(timezone.utc) == timedelta(hours=1)
    d = jobs.decide(job, None, first, tz=NY)
    assert d == Due(_ny(2027, 11, 7, 1, 30, fold=0))
    assert jobs.decide(job, _ran(job, d.slot), second, tz=NY) is None
    assert jobs.decide(job, None, second, tz=NY) == Due(d.slot)


def test_a_clock_ticking_every_ten_minutes_across_midnight_and_both_dst_days_runs_each_slot_once():
    for job, start, days in [
        (_at(0, 0), _ny(2027, 1, 3, 12, 0), 3),
        (_at(2, 30), _ny(2027, 3, 12, 12, 0), 4),
        (_at(1, 30), _ny(2027, 11, 5, 12, 0), 4),
    ]:
        clock = FakeClock(start)
        first = jobs.decide(job, None, start, tz=NY)
        state = _ran(job, first.slot)
        runs = []
        end = start + timedelta(days=days)
        while clock.now() < end:
            d = jobs.decide(job, state, clock.now(), tz=NY)
            if isinstance(d, Due):
                runs.append(d.slot)
                state = _ran(job, d.slot)
            clock.advance(600)
        assert len(runs) == days, (job.when, runs)
        assert len({r.date() for r in runs}) == days


# ---- state and the tick's side ------------------------------------------------------------------------------------

def test_state_round_trips_and_a_damaged_file_reads_as_none(tmp_path):
    st = JobState(id="kb", last_slot="2027-01-04T07:30:00-05:00", last_started="2027-01-04T07:31:00-05:00",
                  last_finished="2027-01-04T07:40:00-05:00", last_exit=0, reason=None)
    jobs.write_state(tmp_path, st)
    assert json.loads(jobs.state_path(tmp_path, "kb").read_text())["schema_version"] == 1
    assert jobs.read_state(tmp_path, "kb") == st
    assert jobs.read_state(tmp_path, "other") is None
    jobs.state_path(tmp_path, "kb").write_text('{"id": "kb"}')
    assert jobs.read_state(tmp_path, "kb") is None
    jobs.state_path(tmp_path, "kb").write_text("not json")
    assert jobs.read_state(tmp_path, "kb") is None


def test_write_state_refuses_a_state_that_fails_its_schema(tmp_path):
    with pytest.raises(FactoryError):
        jobs.write_state(tmp_path, JobState(id="kb", last_slot=None, last_started=None, last_finished=None,
                                            last_exit=None, reason="bogus"))


def test_due_jobs_returns_each_due_job_with_its_slot_and_logs_a_missed_one(tmp_path):
    _write(tmp_path, _job_yaml(id="due", when='{at: "07:30"}') + "  - "
           + _job_yaml(id="late", when='{at: "06:00"}', late_minutes=10).split("  - ", 1)[1])
    now = datetime(2027, 1, 4, 7, 31).astimezone()
    due, missed = jobs.due_jobs(tmp_path, now)
    assert [(j.id, s) for j, s in due] == [("due", datetime(2027, 1, 4, 7, 30).astimezone())]
    assert len(missed) == 1 and "late" in missed[0] and "skipped" in missed[0]


def test_due_jobs_lets_an_invalid_file_raise(tmp_path):
    _write(tmp_path, "version: 2\njobs: []\n")
    with pytest.raises(FactoryError):
        jobs.due_jobs(tmp_path, datetime(2027, 1, 4, 7, 31).astimezone())


def test_start_runs_the_wrapper_detached_and_the_wrapper_records_the_slot(tmp_path):
    home, repo = tmp_path / "home", tmp_path / "repo"
    repo.mkdir()
    _write(home, _job_yaml(cwd=str(repo), command=json.dumps([sys.executable, "-c", "print('hello')"]),
                  when="{every: 6h}"))
    (job, slot), = jobs.due_jobs(home, datetime.now().astimezone())[0]
    assert jobs.start(job, slot, home=home) > 0
    deadline = _time.monotonic() + 20
    while _time.monotonic() < deadline:
        st = jobs.read_state(home, job.id)
        if st and st.last_finished:
            break
        _time.sleep(0.1)
    assert st == JobState(id=job.id, last_slot=slot.isoformat(), last_started=st.last_started,
                          last_finished=st.last_finished, last_exit=0, reason=None)
    assert "hello" in jobs.log_path(home, job.id).read_text()


def test_a_state_timestamp_with_no_offset_reads_as_no_state(tmp_path):
    (tmp_path / "jobs").mkdir()
    (tmp_path / "jobs" / "a.json").write_text(json.dumps({
        "schema_version": 1, "id": "a", "last_slot": "2027-01-01T07:30:00", "last_started": None,
        "last_finished": None, "last_exit": None, "reason": None}))
    assert jobs.read_state(tmp_path, "a") is None


def test_a_jobs_file_that_is_not_utf8_is_config_invalid_not_a_crash(tmp_path):
    (tmp_path / "jobs.yaml").write_bytes(b"\xff\xfe not text")
    with pytest.raises(FactoryError) as e:
        jobs.load(tmp_path)
    assert e.value.code == "config.invalid"


# ---- cron `when` (issue #544, ADR 2027-01-01-cron-when-and-env-from) -----------------------------------------------

def _cron_yaml(expr: str) -> str:
    return _job_yaml(when='{cron: "' + expr + '"}')


def test_a_cron_job_loads_and_its_when_is_a_cron_type(tmp_path):
    _write(tmp_path, _cron_yaml("30 7 * * 1-5"))
    job = jobs.load(tmp_path).jobs[0]
    assert job.when == jobs.Cron("30 7 * * 1-5")


@pytest.mark.parametrize("expr", ["61 * * * *", "@daily", "30 7 * * 1-5 2027", "0 0 31 2 *", "*/0 * * * *", " ", "R * * * *", "H * * * *", "0 R * * *"])
def test_a_cron_expression_that_is_not_five_valid_fields_refuses_the_whole_file(tmp_path, expr):
    # 0 0 31 2 * parses but never matches; it is refused, because a job that can never run is a mistake.
    err = _refused(tmp_path, _cron_yaml(expr))
    assert "cron" in err.message


def test_a_cron_job_is_due_at_its_latest_matching_minute_and_not_after_it_ran():
    job = Job(id="kb", cwd=Path("/tmp"), command=("true",), when=jobs.Cron("30 7 * * 1-5"),
              timeout_minutes=90)
    d = jobs.decide(job, None, _ny(2027, 1, 4, 7, 40), tz=NY)           # Monday
    assert d == Due(_ny(2027, 1, 4, 7, 30))
    assert jobs.decide(job, _ran(job, d.slot), _ny(2027, 1, 4, 7, 41), tz=NY) is None


def test_a_cron_job_on_a_weekend_is_not_due_on_saturday():
    job = Job(id="kb", cwd=Path("/tmp"), command=("true",), when=jobs.Cron("30 7 * * 1-5"),
              timeout_minutes=90)
    # Saturday 12:00: the latest weekday slot is Friday 07:30, which the job already ran.
    friday = _ran(job, _ny(2027, 1, 8, 7, 30))
    assert jobs.decide(job, friday, _ny(2027, 1, 9, 12, 0), tz=NY) is None


def test_a_cron_slot_missed_by_more_than_late_minutes_is_logged_as_missed():
    job = Job(id="kb", cwd=Path("/tmp"), command=("true",), when=jobs.Cron("30 7 * * *"),
              timeout_minutes=90, late_minutes=60)
    assert jobs.decide(job, None, _ny(2027, 1, 4, 9, 0), tz=NY) == Missed(_ny(2027, 1, 4, 7, 30), 90)


def test_a_cron_slot_skipped_by_spring_forward_runs_once_at_the_first_valid_time():
    job = Job(id="kb", cwd=Path("/tmp"), command=("true",), when=jobs.Cron("30 2 * * *"),
              timeout_minutes=90)
    d = jobs.decide(job, None, _ny(2027, 3, 14, 3, 0), tz=NY)
    assert d == Due(_ny(2027, 3, 14, 3, 0))
    assert jobs.decide(job, _ran(job, d.slot), _ny(2027, 3, 14, 9, 0), tz=NY) is None


def test_a_cron_slot_repeated_by_fall_back_runs_once():
    job = Job(id="kb", cwd=Path("/tmp"), command=("true",), when=jobs.Cron("30 1 * * *"),
              timeout_minutes=90)
    first = _ny(2027, 11, 7, 1, 45, fold=0)
    second = _ny(2027, 11, 7, 1, 45, fold=1)
    d = jobs.decide(job, None, first, tz=NY)
    assert d == Due(_ny(2027, 11, 7, 1, 30, fold=0))
    assert jobs.decide(job, _ran(job, d.slot), second, tz=NY) is None


def test_a_cron_job_with_a_day_of_month_and_a_weekday_runs_when_either_matches():
    # cron's rule: when both day fields are restricted, a day matches if either one does.
    job = Job(id="kb", cwd=Path("/tmp"), command=("true",), when=jobs.Cron("0 9 1 * mon"), timeout_minutes=90,
              late_minutes=60 * 24 * 10)  # long enough that an older match still counts as due, not missed
    assert jobs.decide(job, None, _ny(2027, 1, 4, 10, 0), tz=NY) == Due(_ny(2027, 1, 4, 9, 0))   # a Monday
    assert jobs.decide(job, None, _ny(2027, 2, 1, 10, 0), tz=NY) == Due(_ny(2027, 2, 1, 9, 0))   # the 1st, a Monday
    assert jobs.decide(job, None, _ny(2027, 1, 6, 10, 0), tz=NY) == Due(_ny(2027, 1, 4, 9, 0))   # Wed: last Monday


def test_a_cron_slot_inside_a_repeated_hour_is_found_on_the_second_pass():
    # 10,50 1 * * * on the fall-back day: 01:10 EDT and 01:50 EDT have run or are due; at 01:20 EST the 01:50 EDT
    # slot is 30 minutes old and still due, though 01:50 is later on the wall clock than 01:20.
    job = Job(id="kb", cwd=Path("/tmp"), command=("true",), when=jobs.Cron("10,50 1 * * *"), timeout_minutes=90)
    first = _ny(2027, 11, 7, 1, 10, fold=0)
    now = _ny(2027, 11, 7, 1, 20, fold=1)
    assert jobs.decide(job, _ran(job, first), now, tz=NY) == Due(_ny(2027, 11, 7, 1, 50, fold=0))


def test_a_cron_slot_in_the_first_pass_of_a_repeated_hour_is_still_due_on_the_second_pass_within_late_minutes():
    # 30 1 * * * on the fall-back day, no state. The first 01:30 (EDT) is 40 minutes old at 01:10 EST; a tick asleep
    # through it must still run it, as an `at` job does, and not fall back to yesterday's slot.
    cron = Job(id="kb", cwd=Path("/tmp"), command=("true",), when=jobs.Cron("30 1 * * *"), timeout_minutes=90,
               late_minutes=45)
    at = _at(1, 30, late_minutes=45)
    now = _ny(2027, 11, 7, 1, 10, fold=1)
    assert jobs.decide(cron, None, now, tz=NY) == Due(_ny(2027, 11, 7, 1, 30, fold=0))
    assert jobs.decide(cron, None, now, tz=NY) == jobs.decide(at, None, now, tz=NY)


@pytest.mark.parametrize("expr", ["r * * * *", "h * * * *", "0 r * * *", "R(0-59) * * * *"])
def test_a_lowercase_or_ranged_random_or_hashed_field_is_refused_too(tmp_path, expr):
    err = _refused(tmp_path, _cron_yaml(expr))
    assert "R or H" in err.message


def test_a_cron_search_stays_bounded_for_every_minute(monkeypatch):
    # `* * * * *` matches every minute. The search must stop near the latest match, not walk all eight days.
    calls = []
    real = jobs._slot_on
    monkeypatch.setattr(jobs, "_slot_on", lambda *a, **k: (calls.append(1), real(*a, **k))[1])
    job = Job(id="kb", cwd=Path("/tmp"), command=("true",), when=jobs.Cron("* * * * *"), timeout_minutes=90)
    jobs.decide(job, None, _ny(2027, 1, 4, 12, 0), tz=NY)
    assert len(calls) < 400  # one day is 1440 matches; walking all eight days would place about 11520


def test_a_cron_slot_is_found_when_the_clock_went_back_three_hours():
    # Antarctica/Casey moved from +11 to +08 on 2020-03-08: 02:30+11:00 happened, then the clock went back. At 00:10+08:00
    # (second pass) the 02:30 slot is 40 minutes old and due, as an `at` job finds it.
    casey = ZoneInfo("Antarctica/Casey")
    cron = Job(id="kb", cwd=Path("/tmp"), command=("true",), when=jobs.Cron("30 2 * * *"), timeout_minutes=90,
               late_minutes=45)
    at = _at(2, 30, late_minutes=45)
    now = datetime(2020, 3, 8, 0, 10, tzinfo=casey, fold=1)
    d = jobs.decide(cron, None, now, tz=casey)
    assert isinstance(d, Due) and d.slot.utcoffset() == timedelta(hours=11)
    assert d == jobs.decide(at, None, now, tz=casey)


def test_a_cron_slot_is_found_across_an_offset_change_that_starts_and_ends_between_daily_samples():
    # A zone whose DST starts and ends inside one day, so each day-sized sample reads the same offset. Hourly samples
    # see the change; cron must then find today's 05:30 as `at` does.
    from dateutil.tz import tzstr
    zone = tzstr("STD0DST-3,M3.2.0/0,M3.2.0/6")
    cron = Job(id="kb", cwd=Path("/tmp"), command=("true",), when=jobs.Cron("30 5 * * *"), timeout_minutes=90,
               late_minutes=45)
    at = _at(5, 30, late_minutes=45)
    now = datetime(2027, 3, 14, 3, 10, tzinfo=zone, fold=1)
    assert jobs.decide(cron, None, now, tz=zone) == jobs.decide(at, None, now, tz=zone)
    assert isinstance(jobs.decide(cron, None, now, tz=zone), Due)
