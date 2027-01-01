"""The job wrapper (module 16): lock, slot check, state before and after, timeout, notify, argv and environment."""

import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from factory_engine import filelock
from factory_engine.clock import FakeClock
from factory_launcher import jobrun, jobs

NOW = datetime(2027, 1, 4, 7, 31).astimezone()
SLOT = datetime(2027, 1, 4, 7, 30).astimezone().isoformat()


def _py(code: str) -> str:
    return json.dumps([sys.executable, "-c", code])


def _setup(tmp_path, command=None, *, extra="", when='{at: "07:30"}', env_file=None, notify="on_failure",
           notify_command=None):
    home, repo = tmp_path / "home", tmp_path / "repo"
    home.mkdir(parents=True, exist_ok=True)
    repo.mkdir(parents=True, exist_ok=True)
    fields = {"id": "kb", "cwd": str(repo), "command": command or _py("print('ok')"), "when": when,
              "timeout_minutes": 5, "notify": notify}
    if env_file:
        fields["env_file"] = str(env_file)
    body = "".join(f"    {k}: {v}\n" for k, v in fields.items()).lstrip()
    head = "version: 1\n" + (f"notify_command: {json.dumps(notify_command)}\n" if notify_command else "")
    (home / "jobs.yaml").write_text(f"{head}jobs:\n  - {body}{extra}")
    return home, repo


def _go(home, clock=None, **kw):
    clock = clock or FakeClock(NOW)
    sent = []
    kw.setdefault("notify", lambda h, job, cmd, msg: sent.append(msg))
    code = jobrun.run_job(home, "kb", SLOT, now=clock.now, **kw)
    return code, sent


def _log(home) -> str:
    p = jobs.log_path(home, "kb")
    return p.read_text() if p.exists() else ""


def test_a_due_job_runs_in_its_cwd_and_state_records_the_slot_and_exit(tmp_path):
    home, repo = _setup(tmp_path, _py("import os; print(os.getcwd())"))
    code, sent = _go(home)
    assert code == 0 and sent == []
    assert str(repo.resolve()) in _log(home) or str(repo) in _log(home)
    st = jobs.read_state(home, "kb")
    assert (st.last_slot, st.last_exit, st.reason) == (SLOT, 0, None)
    assert st.last_started == NOW.isoformat() and st.last_finished is not None


def test_state_is_written_before_the_command_runs(tmp_path):
    home, _ = _setup(tmp_path)
    seen = []

    def popen(argv, **kw):
        seen.append(jobs.read_state(home, "kb"))
        return subprocess.Popen(argv, **kw)

    _go(home, popen=popen)
    (during,) = seen
    assert (during.last_slot, during.last_finished, during.last_exit) == (SLOT, None, None)


def test_a_job_that_is_gone_or_disabled_runs_nothing(tmp_path):
    home, _ = _setup(tmp_path, extra="    enabled: false\n")
    assert _go(home)[0] == 0
    assert jobs.read_state(home, "kb") is None
    assert jobrun.run_job(home, "unknown", SLOT, now=FakeClock(NOW).now) == 0


def test_a_held_lock_runs_nothing(tmp_path):
    home, _ = _setup(tmp_path)
    lock = jobs.lock_path(home, "kb")
    lock.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(lock, os.O_RDWR | os.O_CREAT)
    try:
        assert filelock.try_lock(fd)
        code, _ = _go(home, popen=lambda *a, **k: pytest.fail("ran with the lock held"))
    finally:
        os.close(fd)
    assert code == 0 and jobs.read_state(home, "kb") is None


def test_a_doubled_wrapper_for_the_same_slot_runs_the_command_once(tmp_path):
    home, repo = _setup(tmp_path, _py("open('count', 'a').write('x')"))
    _go(home)
    _go(home, FakeClock(NOW + timedelta(minutes=1)))
    assert (repo / "count").read_text() == "x"


def test_a_stale_slot_runs_nothing(tmp_path):
    home, repo = _setup(tmp_path, _py("open('count', 'a').write('x')"))
    stale = datetime(2027, 1, 3, 7, 30).astimezone().isoformat()
    jobrun.run_job(home, "kb", stale, now=FakeClock(NOW).now)
    assert not (repo / "count").exists() and jobs.read_state(home, "kb") is None


def test_a_failed_slot_is_not_run_again_and_notifies_once(tmp_path):
    home, repo = _setup(tmp_path, _py("open('count', 'a').write('x'); raise SystemExit(3)"))
    _, sent = _go(home)
    assert len(sent) == 1 and "failed" in sent[0] and "exit 3" in sent[0] and "kb" in sent[0]
    st = jobs.read_state(home, "kb")
    assert (st.last_exit, st.reason) == (3, "exit")
    _, again = _go(home, FakeClock(NOW + timedelta(minutes=5)))
    assert again == [] and (repo / "count").read_text() == "x"
    assert jobs.due_jobs(home, NOW + timedelta(minutes=5)) == ([], [])


@pytest.mark.parametrize("policy,code,expected", [
    ("on_failure", 0, 0), ("on_failure", 1, 1),
    ("always", 0, 1), ("always", 1, 1),
    ("never", 0, 0), ("never", 1, 0),
])
def test_notify_follows_the_policy(tmp_path, policy, code, expected):
    home, _ = _setup(tmp_path, _py(f"raise SystemExit({code})"), notify=policy, notify_command=["/bin/notify"])
    received = []
    jobrun.run_job(home, "kb", SLOT, now=FakeClock(NOW).now, notify=lambda h, j, cmd, msg: received.append((cmd, msg)))
    assert len(received) == expected
    if received:
        assert received[0][0] == ("/bin/notify",)
        assert ("ok" if code == 0 else "failed") in received[0][1]


def test_notify_command_gets_the_message_as_its_last_argument_and_a_failure_is_swallowed(tmp_path):
    out = tmp_path / "out"
    script = tmp_path / "n.py"
    script.write_text(f"import sys; open({str(out)!r}, 'w').write(repr(sys.argv[1:]))")
    home, _ = _setup(tmp_path, notify="always", notify_command=[sys.executable, str(script), "--flag"])
    _go(home, notify=jobrun.send_notify)
    argv = eval(out.read_text())
    assert argv[0] == "--flag" and "kb" in argv[1] and "ok" in argv[1]

    home2, _ = _setup(tmp_path / "two", notify="always", notify_command=["/no/such/notify"])
    jobrun.run_job(home2, "kb", SLOT, now=FakeClock(NOW).now)
    assert "notify_command failed" in _log(home2)
    assert jobs.read_state(home2, "kb").reason is None


def test_a_missing_cwd_is_a_failed_run_with_reason_no_cwd(tmp_path):
    home, repo = _setup(tmp_path)
    repo.rmdir()
    _, sent = _go(home)
    st = jobs.read_state(home, "kb")
    assert (st.reason, st.last_exit) == ("no_cwd", None) and st.last_finished
    assert len(sent) == 1 and "no_cwd" in sent[0]


def test_a_command_not_on_path_is_a_failed_run_with_reason_not_found(tmp_path):
    home, _ = _setup(tmp_path, '[definitely-not-a-command-xyz]')
    _, sent = _go(home)
    st = jobs.read_state(home, "kb")
    assert (st.reason, st.last_exit) == ("not_found", None)
    assert "Traceback" not in _log(home) and "not_found" in sent[0]


def test_arguments_arrive_unchanged(tmp_path):
    tricky = ["a b", 'say "hi"', "$HOME", "it's `x`", ""]
    code = "import json, sys; open('argv.json', 'w').write(json.dumps(sys.argv[1:]))"
    home, repo = _setup(tmp_path, json.dumps([sys.executable, "-c", code, *tricky]))
    _go(home)
    assert json.loads((repo / "argv.json").read_text()) == tricky


def test_env_file_values_reach_the_child_and_never_the_log(tmp_path):
    env = tmp_path / "env"
    env.write_text("export SECRET_TOKEN='hunter2-value'\nPLAIN=yes\n")
    home, repo = _setup(tmp_path, _py("import os; open('seen', 'w').write(os.environ['SECRET_TOKEN'] + os.environ['PLAIN'])"),
                        env_file=env, notify="always", notify_command=["/bin/notify"])
    sent = []
    jobrun.run_job(home, "kb", SLOT, now=FakeClock(NOW).now, notify=lambda h, j, c, m: sent.append(m))
    assert (repo / "seen").read_text() == "hunter2-valueyes"
    assert "hunter2-value" not in _log(home) and "hunter2-value" not in sent[0]


def test_path_gains_the_missing_directories_only(tmp_path):
    job = jobs.load(_setup(tmp_path)[0]).jobs[0]
    env = jobrun.job_env(job, {"PATH": "/usr/bin:/opt/homebrew/bin"})
    assert env["PATH"].split(":") == ["/usr/bin", "/opt/homebrew/bin", "/usr/sbin", "/sbin", "/usr/local/bin"]
    assert jobrun.job_env(job, {})["PATH"].split(":") == list(jobrun.EXTRA_PATH)


def test_a_timeout_kills_the_whole_process_group_and_records_it(tmp_path):
    child_pid = tmp_path / "child.pid"
    code = ("import subprocess, sys, time\n"
            f"p = subprocess.Popen(['sleep', '60'])\nopen({str(child_pid)!r}, 'w').write(str(p.pid))\ntime.sleep(60)")
    home, _ = _setup(tmp_path, _py(code))
    start = time.monotonic()
    _, sent = _go(home, timeout_seconds=1.0, grace_seconds=1.0)
    assert time.monotonic() - start < 15
    st = jobs.read_state(home, "kb")
    assert st.reason == "timeout" and st.last_finished
    assert len(sent) == 1 and "timeout" in sent[0]
    pid = int(child_pid.read_text())
    for _ in range(50):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            break
        time.sleep(0.1)
    else:
        os.kill(pid, signal.SIGKILL)
        pytest.fail("the command's child outlived the timeout")


def test_a_command_that_ignores_sigterm_is_killed_after_the_grace(tmp_path):
    code = "import signal, time\nsignal.signal(signal.SIGTERM, signal.SIG_IGN)\ntime.sleep(60)"
    home, _ = _setup(tmp_path, _py(code))
    start = time.monotonic()
    _go(home, timeout_seconds=0.5, grace_seconds=0.5)
    assert time.monotonic() - start < 15
    assert jobs.read_state(home, "kb").reason == "timeout"


def test_main_runs_the_job_named_on_the_command_line(tmp_path, monkeypatch):
    home, repo = _setup(tmp_path, _py("open('ran', 'w').write('1')"), when="{every: 1h}")
    monkeypatch.setenv("FACTORY_HOME", str(home))
    assert jobrun.main(["kb", datetime.now().astimezone().isoformat()]) == 0
    assert (repo / "ran").exists()
    assert jobrun.main([]) == 2


def test_an_every_wrapper_refuses_a_slot_a_run_already_consumed(tmp_path):
    home, _ = _setup(tmp_path, when="{every: 1m}")
    slot = NOW.isoformat()
    runs = []
    first = FakeClock(NOW)
    jobrun.run_job(home, "kb", slot, now=first.now, popen=_recording_popen(runs), notify=lambda *a: None)
    later = FakeClock(NOW + timedelta(seconds=61))
    jobrun.run_job(home, "kb", slot, now=later.now, popen=_recording_popen(runs), notify=lambda *a: None)
    assert len(runs) == 1
    fresh = (NOW + timedelta(seconds=61)).isoformat()
    jobrun.run_job(home, "kb", fresh, now=later.now, popen=_recording_popen(runs), notify=lambda *a: None)
    assert len(runs) == 2


def _recording_popen(runs):
    def popen(argv, **kw):
        runs.append(argv)
        return subprocess.Popen([sys.executable, "-c", "pass"], **{k: v for k, v in kw.items() if k != "pass_fds"})
    return popen


def test_a_launch_failure_of_any_kind_is_a_recorded_failure_and_notifies(tmp_path):
    home, _ = _setup(tmp_path)

    def popen(argv, **kw):
        raise OSError(8, "Exec format error")

    code, sent = _go(home, popen=popen)
    st = jobs.read_state(home, "kb")
    assert code == 0 and st.reason == "not_found" and st.last_finished is not None
    assert len(sent) == 1


def test_a_command_that_outlives_its_killed_wrapper_keeps_the_job_lock(tmp_path):
    home, repo = _setup(tmp_path, _py("import time; time.sleep(30)"), when="{every: 1m}")
    env = {**os.environ, "FACTORY_HOME": str(home), "PYTHONPATH": os.pathsep.join(sys.path)}
    wrapper = subprocess.Popen([sys.executable, "-m", "factory_launcher.jobrun", "kb",
                                datetime.now().astimezone().isoformat()], env=env,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        deadline = time.time() + 10
        while time.time() < deadline:
            st = jobs.read_state(home, "kb")
            if st and st.last_started and st.last_finished is None:
                break
            time.sleep(0.05)
        else:
            pytest.fail("the wrapper never started the command")
        time.sleep(0.5)
        wrapper.kill()
        wrapper.wait()
        fd = os.open(jobs.lock_path(home, "kb"), os.O_RDWR)
        try:
            assert filelock.try_lock(fd) is False
        finally:
            os.close(fd)
    finally:
        subprocess.run(["pkill", "-f", "time.sleep\\(30\\)"], check=False)
