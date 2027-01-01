"""#531, spec: openspec/specs/daily-suite. scripts/daily-suite-clean-install.sh, run against a throwaway repo, a bare "origin", a throwaway HOME and stub
`uv` and `launchctl` on PATH. Nothing here touches the real ~/factory-venv or any launchd entry.

The stub `uv` makes a venv whose `bin/factory`, `bin/python` and `.pth` file are what the smoke test reads, so a test can
break one step at a time with an environment variable."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "daily-suite-clean-install.sh"

STUB_UV = r'''#!/bin/sh
echo "uv $*" >>"$STUB_LOG"
case "$1" in
  venv)
    [ -n "${STUB_UV_FAIL_VENV:-}" ] && exit 1
    # the folder is the last argument that is not a flag, `venv` or the value after --python
    dir=""; skip=0; for a in "$@"; do
      if [ "$skip" = 1 ]; then skip=0; continue; fi
      case "$a" in venv|-q) ;; --python) skip=1;; *) dir="$a";; esac
    done
    mkdir -p "$dir/bin" "$dir/lib/python3.13/site-packages"
    printf '#!/bin/sh\n[ -n "${STUB_HELP_FAIL:-}" ] && exit 1\n[ -n "${STUB_HELP_WRONG:-}" ] && { echo "something else"; exit 0; }\necho "usage: factory"\n' >"$dir/bin/factory"
    printf '#!/bin/sh\n[ -n "${STUB_SMOKE_FAIL:-}" ] && exit 1\nif [ "$1" = "-c" ] && [ "${2#*sys.version_info}" != "$2" ]; then echo 3.13; fi\nexit 0\n' >"$dir/bin/python"
    chmod +x "$dir/bin/factory" "$dir/bin/python";;
  pip)
    [ -n "${STUB_UV_FAIL_PIP:-}" ] && exit 1
    for a in "$@"; do last="$a"; done
    base="${last%/factory/launcher}"
    [ -n "${STUB_EDITABLE_BASE:-}" ] && base="$STUB_EDITABLE_BASE"   # as if pip had installed from another checkout
    printf '%s\n%s\n' "$base/factory/engine" "$base/factory/launcher" >"$VIRTUAL_ENV/lib/python3.13/site-packages/_editable.pth";;
esac
exit 0
'''
STUB_LAUNCHCTL = '#!/bin/sh\necho "launchctl $*" >>"$STUB_LOG"\nexit 0\n'


@pytest.fixture
def box(tmp_path):
    """A repo whose origin/main is one commit ahead of its checkout, a HOME with an old venv, and the stubs."""
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    seed = tmp_path / "seed"
    seed.mkdir()
    g = lambda d, *a: subprocess.run(["git", "-C", str(d), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True,
                                     capture_output=True, text=True).stdout
    g(seed, "init", "-q", "-b", "main")
    (seed / "factory/launcher").mkdir(parents=True)
    (seed / "factory/engine").mkdir(parents=True)
    (seed / "a.txt").write_text("1\n")
    g(seed, "add", "-A"); g(seed, "commit", "-q", "-m", "one")
    g(seed, "remote", "add", "origin", str(origin)); g(seed, "push", "-q", "origin", "main")
    repo = tmp_path / "repo"
    subprocess.run(["git", "clone", "-q", str(origin), str(repo)], check=True)
    (seed / "a.txt").write_text("2\n")
    g(seed, "commit", "-qam", "two"); g(seed, "push", "-q", "origin", "main")  # origin/main is ahead of the checkout
    home = tmp_path / "home"
    (home / "factory-venv/bin").mkdir(parents=True)
    (home / "factory-venv/bin/python").write_text('#!/bin/sh\necho 3.13\n')
    (home / "factory-venv/bin/python").chmod(0o755)
    (home / "factory-venv/OLD").write_text("old\n")
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    for name, body in (("uv", STUB_UV), ("launchctl", STUB_LAUNCHCTL)):
        (bin_ / name).write_text(body); (bin_ / name).chmod(0o755)
    log = tmp_path / "stub.log"
    log.write_text("")

    class Box:
        pass
    b = Box()
    b.tmp, b.repo, b.home, b.log, b.origin, b.seed, b.g = tmp_path, repo, home, log, origin, seed, g
    b.venv = home / "factory-venv"

    def run(*args, **env):
        e = {"PATH": f"{bin_}:{os.environ['PATH']}", "HOME": str(home), "STUB_LOG": str(log), **env}
        return subprocess.run(["bash", str(SCRIPT), "--repo", str(repo), "--venv", str(b.venv), *args],
                              capture_output=True, text=True, env=e)
    b.run = run
    b.calls = lambda: log.read_text().splitlines()
    return b


def test_the_steps_run_in_order_and_a_second_run_leaves_the_same_state(box):
    r = box.run()
    assert r.returncode == 0, r.stdout + r.stderr
    assert (box.repo / "a.txt").read_text() == "2\n"                      # fast-forwarded to origin/main
    assert (box.venv / "bin/factory").exists() and not (box.venv / "OLD").exists()   # the new venv replaced the old
    assert not Path(str(box.venv) + ".new").exists() and not Path(str(box.venv) + ".old").exists()
    calls = box.calls()
    assert len(calls) == 2, calls
    assert calls[0].startswith("uv -q venv") or calls[0].startswith("uv venv"), calls[0]
    assert calls[0].endswith("--python 3.13") or "--python 3.13" in calls[0], calls[0]  # the old venv's Python is kept
    assert calls[1].startswith("uv pip") and calls[1].endswith(f"-e {box.repo}/factory/launcher"), calls[1]
    again = box.run()
    assert again.returncode == 0, again.stdout + again.stderr
    assert (box.venv / "bin/factory").exists() and (box.repo / "a.txt").read_text() == "2\n"


def test_a_dirty_checkout_stops_at_the_download_step_and_changes_nothing(box):
    (box.repo / "a.txt").write_text("edited\n")
    r = box.run()
    assert r.returncode == 1 and "uncommitted changes" in r.stderr
    assert (box.venv / "OLD").exists() and box.calls() == []


def test_a_commit_origin_does_not_have_stops_at_the_download_step_and_changes_nothing(box):
    box.g(box.repo, "commit", "-q", "--allow-empty", "-m", "local only")
    r = box.run()
    assert r.returncode == 1 and "commits origin/main does not have" in r.stderr
    assert (box.venv / "OLD").exists() and box.calls() == []


@pytest.mark.parametrize("env", [{"STUB_UV_FAIL_VENV": "1"}, {"STUB_UV_FAIL_PIP": "1"}, {"STUB_SMOKE_FAIL": "1"},
                                 {"STUB_HELP_FAIL": "1"}, {"STUB_HELP_WRONG": "1"}])
def test_a_failing_build_or_smoke_test_leaves_the_old_venv_and_exits_1(box, env):
    r = box.run(**env)
    assert r.returncode == 1, r.stdout + r.stderr
    assert (box.venv / "OLD").exists(), "the old venv must still be in place"
    assert not Path(str(box.venv) + ".new").exists()


def test_dry_run_writes_nothing_and_calls_no_launchctl(box):
    before = sorted(str(p.relative_to(box.tmp)) for p in box.tmp.rglob("*") if ".git" not in p.parts)
    r = box.run("--dry-run")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "would run: uv venv" in r.stdout and "would run: git" in r.stdout
    assert sorted(str(p.relative_to(box.tmp)) for p in box.tmp.rglob("*") if ".git" not in p.parts) == before
    assert not any(c.startswith("launchctl") for c in box.calls()) and (box.repo / "a.txt").read_text() == "1\n"


def test_the_script_never_calls_launchctl(box):
    box.run()
    assert not any(c.startswith("launchctl") for c in box.calls())
    assert "launchctl" not in SCRIPT.read_text().replace("never calls `launchctl`", "").replace("`launchctl`", "")


def test_the_new_venvs_editable_targets_are_the_repo_path(box):
    assert box.run().returncode == 0
    pth = (box.venv / "lib/python3.13/site-packages/_editable.pth").read_text()
    assert f"{box.repo}/factory/engine" in pth and f"{box.repo}/factory/launcher" in pth


def test_an_editable_target_that_is_not_the_repo_fails_the_smoke_test_and_keeps_the_old_venv(box):
    r = box.run(STUB_EDITABLE_BASE=str(box.tmp / "elsewhere"))
    assert r.returncode == 1, r.stdout + r.stderr
    assert "editable target" in r.stderr
    assert (box.venv / "OLD").exists() and not Path(str(box.venv) + ".new").exists()


def test_folders_a_killed_run_left_behind_do_not_stop_the_next_run(box):
    for suffix in (".new", ".old"):
        left = Path(str(box.venv) + suffix)
        (left / "bin").mkdir(parents=True)
        (left / "STALE").write_text("left by a run that was killed\n")
    r = box.run()
    assert r.returncode == 0, r.stdout + r.stderr
    assert (box.venv / "bin/factory").exists()
    assert not Path(str(box.venv) + ".new").exists() and not Path(str(box.venv) + ".old").exists()


def test_the_first_install_with_no_old_venv_works(box):
    shutil.rmtree(box.venv)
    r = box.run()
    assert r.returncode == 0, r.stdout + r.stderr
    assert (box.venv / "bin/factory").exists()
    assert "--python" not in box.calls()[0]  # no old venv, so no Python to keep


def test_a_bad_flag_is_a_usage_error_with_exit_2(box):
    r = box.run("--bogus")
    assert r.returncode == 2 and "usage:" in r.stderr
