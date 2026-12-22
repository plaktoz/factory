"""The daily full-suite check, `.claude/skills/winston-wolf/run.sh` (spec: openspec/specs/winston-wolf).

The script runs against a temporary git repo whose suites are stub scripts, with HOME pointing at a temporary folder
that holds a recording notifier, so no test suite runs, nothing is sent and nothing outside tmp_path changes.
"""

import os
import plistlib
import re
import subprocess
from pathlib import Path

import pytest

RUN_SH = Path(__file__).resolve().parents[3] / ".claude" / "skills" / "winston-wolf" / "run.sh"
STUB_OK = "#!/bin/sh\nexit 0\n"
STUB_FAIL = "#!/bin/sh\necho 'FAILED tests/x.py::test_a - boom'\nexit 1\n"


def _git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                        "GIT_COMMITTER_EMAIL": "t@t"})


@pytest.fixture
def box(tmp_path):
    """A repo with an origin, stub suites, a recording notifier and an output folder."""
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    repo = tmp_path / "repo"
    subprocess.run(["git", "clone", "-q", str(origin), str(repo)], check=True, capture_output=True)
    for part in ("engine", "launcher"):
        py = repo / "factory" / part / ".venv" / "bin" / "python"
        py.parent.mkdir(parents=True)
        py.write_text(STUB_OK)
        py.chmod(0o755)
        (repo / "factory" / part / "tests").mkdir()
        (repo / "factory" / part / "tests" / "keep").write_text("")
    skill = repo / ".claude" / "skills" / "winston-wolf"
    skill.mkdir(parents=True)
    (skill / "run.sh").write_text(RUN_SH.read_text())
    (repo / ".gitignore").write_text(".venv/\n")
    _git(repo, "checkout", "-q", "-b", "main")
    _git(repo, "add", "-A", "-f", ".claude")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "seed")
    _git(repo, "push", "-q", "origin", "main")
    home = tmp_path / "home"
    notify = home / ".claude" / "channels" / "telegram" / "notify.sh"
    notify.parent.mkdir(parents=True)
    notify.write_text(f'#!/bin/sh\necho "$1" >> "{tmp_path}/sent.txt"\n')
    notify.chmod(0o755)
    out = tmp_path / "out"
    return {"repo": repo, "home": home, "out": out, "sent": tmp_path / "sent.txt", "tmp": tmp_path}


def _run(box, verb="run", **extra):
    env = {"PATH": os.environ["PATH"], "HOME": str(box["home"]), "WOLF_REPO": str(box["repo"]),
           "WOLF_OUT": str(box["out"]), **extra}
    return subprocess.run(["bash", str(box["repo"] / ".claude/skills/winston-wolf/run.sh"), verb],
                          env=env, capture_output=True, text=True)


def _sent(box):
    return box["sent"].read_text().splitlines() if box["sent"].exists() else []


def _fail_suite(box, part="engine"):
    py = box["repo"] / "factory" / part / ".venv" / "bin" / "python"
    py.write_text(STUB_FAIL)


# D1: every run sends one message.

def test_a_green_run_sends_one_ok_message(box):
    r = _run(box)
    assert r.returncode == 0, r.stderr
    sent = _sent(box)
    assert len(sent) == 1 and re.fullmatch(r"winston-wolf: ok origin/main [0-9a-f]+ in \d+m", sent[0])
    assert (box["out"] / "last-ok").read_text().startswith("ok origin/main")


def test_a_failing_run_sends_one_failure_message_and_no_ok(box):
    _fail_suite(box)
    # the failing stub is committed after the fact, so the worktree (taken from origin/main) must have it
    _git(box["repo"], "add", "-A", "-f")
    _git(box["repo"], "commit", "-q", "-m", "fail")
    _git(box["repo"], "push", "-q", "origin", "main")
    r = _run(box)
    sent = _sent(box)
    assert r.returncode == 1 and len(sent) == 1 and "suite failed" in sent[0] and " ok " not in sent[0]


# D2: a dead lock is cleared; a live one is respected.

def test_a_lock_left_by_a_dead_process_is_cleared_and_the_run_goes_ahead(box):
    (box["out"] / "lock").mkdir(parents=True)
    (box["out"] / "lock" / "pid").write_text("999999\n")
    r = _run(box)
    assert r.returncode == 0 and "already running" not in r.stderr
    assert len(_sent(box)) == 1
    assert not (box["out"] / "lock").exists()


def test_a_lock_held_by_a_live_process_exits_0_and_says_it_is_already_running(box):
    (box["out"] / "lock").mkdir(parents=True)
    (box["out"] / "lock" / "pid").write_text(f"{os.getpid()}\n")
    r = _run(box)
    assert r.returncode == 0 and "already running" in r.stderr
    assert _sent(box) == [] and (box["out"] / "lock").exists()


def test_a_lock_with_no_pid_file_counts_as_dead(box):
    (box["out"] / "lock").mkdir(parents=True)
    r = _run(box)
    assert r.returncode == 0 and "already running" not in r.stderr and len(_sent(box)) == 1


def test_a_run_writes_its_own_pid_into_the_lock_while_it_runs(box):
    py = box["repo"] / "factory" / "launcher" / ".venv" / "bin" / "python"
    py.write_text(f'#!/bin/sh\ncp "{box["out"]}/lock/pid" "{box["tmp"]}/seen-pid"\nexit 0\n')
    _git(box["repo"], "add", "-A", "-f")
    _git(box["repo"], "commit", "-q", "-m", "spy")
    _git(box["repo"], "push", "-q", "origin", "main")
    # the stubs run from $REPO's venv, not the worktree's, so the working-tree edit above is what runs
    r = _run(box)
    assert r.returncode == 0, r.stderr
    assert (box["tmp"] / "seen-pid").read_text().strip().isdigit()


# D4: one log per run, named with the time.

def test_a_run_does_not_empty_the_log_of_an_earlier_run_that_day(box):
    box["out"].mkdir()
    earlier = box["out"] / "2000-01-01-0730.log"
    earlier.write_text("the morning run\n")
    _run(box)
    logs = [p.name for p in box["out"].glob("*.log") if p.name != "launchd.log"]
    assert earlier.read_text() == "the morning run\n"
    new = [n for n in logs if n != earlier.name]
    assert len(new) == 1 and re.fullmatch(r"\d{4}-\d{2}-\d{2}-\d{4}\.log", new[0])


# D3: the schedule runs the script as it is on origin/main.

def test_install_writes_an_entry_that_runs_the_script_from_origin_main(box):
    stubs = box["tmp"] / "stubs"
    stubs.mkdir()
    (stubs / "launchctl").write_text(f'#!/bin/sh\necho "$@" >> "{box["tmp"]}/launchctl.txt"\n')
    (stubs / "launchctl").chmod(0o755)
    r = _run(box, "install", HOME=str(box["home"]), PATH=f"{stubs}:{os.environ['PATH']}")
    assert r.returncode == 0, r.stderr
    assert "launchctl bootstrap gui/" in r.stdout  # the line is printed for the owner to run
    assert not (box["tmp"] / "launchctl.txt").exists()  # and nothing is loaded
    doc = plistlib.loads((box["home"] / "Library/LaunchAgents/com.factory.winston-wolf.plist").read_bytes())
    args = doc["ProgramArguments"]
    assert "origin/main" in " ".join(args) and "git" in " ".join(args)
    assert not any(a.endswith("/.claude/skills/winston-wolf/run.sh") and "show" not in " ".join(args) for a in args)
    assert doc["StartCalendarInterval"] == {"Hour": 7, "Minute": 30}
    assert doc["EnvironmentVariables"]["WOLF_REPO"] == str(box["repo"])


def test_the_entrys_command_runs_the_origin_main_copy_not_the_checkout_copy(box):
    """Edit the checkout's run.sh so it would send a marker; the entry's command must still run origin/main's."""
    _run(box, "install", HOME=str(box["home"]))
    doc = plistlib.loads((box["home"] / "Library/LaunchAgents/com.factory.winston-wolf.plist").read_bytes())
    (box["repo"] / ".claude/skills/winston-wolf/run.sh").write_text('#!/bin/bash\necho CHECKOUT-COPY >&2\nexit 7\n')
    env = {"PATH": os.environ["PATH"], "HOME": str(box["home"]), "WOLF_OUT": str(box["out"]),
           **doc["EnvironmentVariables"]}
    r = subprocess.run(doc["ProgramArguments"], env=env, capture_output=True, text=True)
    assert "CHECKOUT-COPY" not in r.stderr and r.returncode == 0, r.stderr
    assert len(_sent(box)) == 1
