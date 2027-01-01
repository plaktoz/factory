"""#531, spec: openspec/specs/daily-suite. scripts/daily-suite-clean-install.sh, run against a throwaway repo, a bare "origin", a throwaway HOME and stub
`uv` and `launchctl` on PATH. Nothing here touches the real ~/factory-venv or any launchd entry.

The stub `uv` makes a venv whose `bin/factory`, `bin/python` and `.pth` file are what the smoke test reads, so a test can
break one step at a time with an environment variable."""
import os
import shutil
import subprocess
import sys
import time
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
      case "$a" in venv|-q|--relocatable) ;; --python) skip=1;; *) dir="$a";; esac
    done
    mkdir -p "$dir/bin" "$dir/lib/python3.13/site-packages"
    printf 'home = /stub\n' >"$dir/pyvenv.cfg"
    printf '#!/bin/sh\n[ -n "${STUB_HELP_FAIL:-}" ] && exit 1\n[ -n "${STUB_HELP_WRONG:-}" ] && { echo "something else"; exit 0; }\necho "usage: factory"\n' >"$dir/bin/factory"
    printf '#!/bin/sh\n[ -n "${STUB_SMOKE_FAIL:-}" ] && exit 1\nif [ "$1" = "-c" ] && [ "${2#*sys.version_info}" != "$2" ]; then echo 3.13; fi\nexit 0\n' >"$dir/bin/python"
    chmod +x "$dir/bin/factory" "$dir/bin/python";;
  pip)
    [ -n "${STUB_UV_FAIL_PIP:-}" ] && exit 1
    for a in "$@"; do last="$a"; done
    base="${last%/factory/launcher}"
    [ -n "${STUB_EDITABLE_BASE:-}" ] && base="$STUB_EDITABLE_BASE"   # as if pip had installed from another checkout
    # as real uv does: one .pth file per package, and no newline after the path
    sp="$VIRTUAL_ENV/lib/python3.13/site-packages"
    printf '%s' "$base/factory/engine${STUB_EDITABLE_SUFFIX:-}" >"$sp/_editable_impl_factory_engine.pth"
    printf '%s' "$base/factory/launcher${STUB_EDITABLE_SUFFIX:-}" >"$sp/_editable_impl_factory_launcher.pth";;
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
    (home / "factory-venv/pyvenv.cfg").write_text("home = /stub\n")
    (home / "factory-venv/bin/factory").write_text('#!/bin/sh\necho "usage: factory"\n')
    (home / "factory-venv/bin/factory").chmod(0o755)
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
    site = box.venv / "lib/python3.13/site-packages"
    assert (site / "_editable_impl_factory_engine.pth").read_text() == f"{box.repo}/factory/engine"
    assert (site / "_editable_impl_factory_launcher.pth").read_text() == f"{box.repo}/factory/launcher"


def test_an_editable_target_that_is_not_the_repo_fails_the_smoke_test_and_keeps_the_old_venv(box):
    r = box.run(STUB_EDITABLE_BASE=str(box.tmp / "elsewhere"))
    assert r.returncode == 1, r.stdout + r.stderr
    assert "editable target" in r.stderr
    assert (box.venv / "OLD").exists() and not Path(str(box.venv) + ".new").exists()


def test_folders_a_killed_run_left_behind_do_not_stop_the_next_run(box):
    for suffix in (".new", ".old"):
        left = Path(str(box.venv) + suffix)   # what a killed run leaves: a venv folder, with its pyvenv.cfg
        (left / "bin").mkdir(parents=True)
        (left / "pyvenv.cfg").write_text("home = /stub\n")
        (left / "STALE").write_text("left by a run that was killed\n")
        if suffix == ".old":  # the copy a run moved aside and died before deleting: it worked
            (left / "bin/factory").write_text('#!/bin/sh\necho "usage: factory"\n')
            (left / "bin/factory").chmod(0o755)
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


def test_the_new_venv_is_built_relocatable_because_it_is_renamed_after_the_build(box):
    assert box.run().returncode == 0
    build = next(c for c in box.calls() if c.startswith("uv") and " venv " in c + " ")
    assert "--relocatable" in build, build


def test_a_folder_that_is_not_a_venv_is_refused_and_left_alone(box):
    home_like = box.tmp / "notes"
    (home_like / "docs").mkdir(parents=True)
    (home_like / "docs/thesis.txt").write_text("keep\n")
    e = {"PATH": f"{box.tmp / 'bin'}:{os.environ['PATH']}", "HOME": str(box.home), "STUB_LOG": str(box.log)}
    r = subprocess.run(["bash", str(SCRIPT), "--repo", str(box.repo), "--venv", str(home_like)],
                       capture_output=True, text=True, env=e)
    assert r.returncode == 1 and "not a virtual environment" in r.stderr
    assert (home_like / "docs/thesis.txt").read_text() == "keep\n" and box.calls() == []
    # the same for a .new or .old sibling that is not a venv
    stray = Path(str(box.venv) + ".old")
    stray.mkdir()
    (stray / "thesis.txt").write_text("keep\n")
    r = box.run()
    assert r.returncode == 1 and (stray / "thesis.txt").read_text() == "keep\n" and (box.venv / "OLD").exists()


def test_a_run_killed_mid_swap_is_put_back_before_anything_is_deleted(box):
    """The previous run moved the good venv to <venv>.old and died before moving the new one in."""
    old = Path(str(box.venv) + ".old")
    box.venv.rename(old)
    assert not box.venv.exists()
    r = box.run(STUB_UV_FAIL_PIP="1")  # and this run's build fails too: the good venv must still be there
    assert r.returncode == 1
    assert (box.venv / "OLD").exists(), "the good venv was restored and not lost"
    assert not old.exists()


def test_a_half_built_venv_next_to_a_good_old_one_is_moved_aside_and_the_good_one_restored(box):
    """The review's case: <venv> is a half-built replacement (a pyvenv.cfg, no command) and <venv>.old is the good one. The good
    one must not be deleted or nested inside the broken one."""
    old = Path(str(box.venv) + ".old")
    box.venv.rename(old)
    (box.venv / "bin").mkdir(parents=True)
    (box.venv / "pyvenv.cfg").write_text("home = /stub\n")
    (box.venv / "HALF").write_text("a run was killed while it built this\n")
    r = box.run(STUB_UV_FAIL_PIP="1")
    assert r.returncode == 1
    assert (box.venv / "OLD").exists() and not (box.venv / "HALF").exists(), "the good venv is back at <venv>"
    assert not (box.venv / (box.venv.name + ".old")).exists(), "nothing was nested inside it"
    assert any(p.name.startswith("factory-venv.broken.") and (p / "HALF").exists() for p in box.home.iterdir()), "the half-built one is kept"


def test_a_venv_that_does_not_work_beside_an_old_one_is_not_guessed_at(box):
    """Neither copy is known good: the script stops and deletes nothing."""
    old = Path(str(box.venv) + ".old")
    (old / "bin").mkdir(parents=True)
    (old / "pyvenv.cfg").write_text("home = /stub\n")
    (old / "MARK").write_text("old\n")
    (box.venv / "bin/factory").unlink()
    r = box.run()
    assert r.returncode == 1 and "neither is deleted" in r.stderr
    assert (old / "MARK").exists() and (box.venv / "OLD").exists()


def test_a_dry_run_in_a_checkout_that_never_fetched_origin_main_says_so_and_does_not_list_a_build(box):
    """A dry run does not fetch, so `origin/main` can be unknown when it checks for unpublished commits. That is the one case
    where the check cannot be answered, and it must stop there and not read it as "none ahead" and list the whole build."""
    box.g(box.repo, "update-ref", "-d", "refs/remotes/origin/main")
    r = box.run("--dry-run")
    assert r.returncode == 1, r.stdout + r.stderr
    assert "origin/main is not known" in r.stderr
    assert "would run: uv venv" not in r.stdout and box.calls() == []


@pytest.mark.skipif(shutil.which("uv") is None, reason="needs the real uv")
def test_the_command_still_runs_after_a_real_venv_is_renamed_into_place(tmp_path):
    """The stubs hide this: a venv built at <venv>.new has a launcher whose shebang names .new, and the rename breaks it
    unless the venv is relocatable. Built with the real uv and run after the move."""
    new, final = tmp_path / "v.new", tmp_path / "v"
    subprocess.run(["uv", "venv", "-q", str(new), "--relocatable"], check=True, capture_output=True)
    launcher = new / "bin" / "probe"
    launcher.write_text(f"#!{new}/bin/python\nprint('ran')\n") if False else None
    subprocess.run(["uv", "pip", "install", "-q", "--python", str(new / "bin/python"), "pip"], check=False, capture_output=True)
    new.rename(final)
    out = subprocess.run([str(final / "bin/pip"), "--version"], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert "no such file" not in out.stderr.lower()


def test_an_editable_target_that_only_starts_with_the_repo_path_is_not_accepted(box):
    """`/repo/factory/engine2` is not `/repo/factory/engine`: a prefix match would let the wrong install replace the good one."""
    r = box.run(STUB_EDITABLE_SUFFIX="2")
    assert r.returncode == 1 and "editable target" in r.stderr
    assert (box.venv / "OLD").exists()


def _leave_good_old_beside_launcher(box, launcher_text):
    """<venv>.old is the good copy and <venv> holds a launcher the test chooses; returns the old folder."""
    old = Path(str(box.venv) + ".old")
    (old / "bin").mkdir(parents=True)
    (old / "pyvenv.cfg").write_text("home = /stub\n")
    (old / "bin/factory").write_text('#!/bin/sh\necho "usage: factory"\n')
    (old / "bin/factory").chmod(0o755)
    (old / "GOOD").write_text("the good copy\n")
    (box.venv / "bin/factory").write_text(launcher_text)
    (box.venv / "bin/factory").chmod(0o755)
    return old


def test_a_launcher_that_prints_usage_and_exits_nonzero_is_not_a_working_venv(box):
    """A pipeline's status is the last command's, so `usage; exit 42 | grep` looked fine. The restore must see the exit status."""
    old = _leave_good_old_beside_launcher(box, '#!/bin/sh\necho "usage: factory"\nexit 42\n')
    r = box.run(STUB_UV_FAIL_PIP="1")
    assert r.returncode == 1
    assert (box.venv / "GOOD").exists(), "the good .old was restored over the failing launcher"
    assert not old.exists()


def _alive(marker):
    return subprocess.run(["pgrep", "-f", marker], capture_output=True, text=True).stdout.split()


def test_a_launcher_that_hangs_does_not_stop_the_repair_and_leaves_no_child_running(box):
    marker = f"sleep 3{os.getpid() % 1000:03d}"  # a sleep no other test or session starts
    old = _leave_good_old_beside_launcher(box, f'#!/bin/sh\n{marker} &\nwait\n')
    try:
        r = box.run(STUB_UV_FAIL_PIP="1", CLEAN_INSTALL_PROBE_SECONDS="1")
        assert r.returncode == 1
        assert (box.venv / "GOOD").exists() and not old.exists()
        assert _alive(marker) == [], "the launcher's child was left running after the timeout"
    finally:
        subprocess.run(["pkill", "-f", marker])


@pytest.mark.parametrize("secs", ["0", "-1", "nonsense", ""])
def test_a_timeout_that_is_not_a_positive_whole_number_means_twenty_seconds_and_does_not_kill_a_healthy_command(box, secs):
    old = Path(str(box.venv) + ".old")
    box.venv.rename(old)
    r = box.run(STUB_UV_FAIL_PIP="1", CLEAN_INSTALL_PROBE_SECONDS=secs)
    assert r.returncode == 1 and "unbound variable" not in r.stderr
    assert (box.venv / "OLD").exists(), "a healthy launcher was restored and not judged dead at once"


def test_an_interrupted_probe_leaves_no_temp_file_and_no_child_behind(box):
    marker = f"sleep 4{os.getpid() % 1000:03d}"
    _leave_good_old_beside_launcher(box, f'#!/bin/sh\n{marker} &\nwait\n')
    tmp = box.tmp / "tmpdir"
    tmp.mkdir()
    e = {"PATH": f"{box.tmp / 'bin'}:{os.environ['PATH']}", "HOME": str(box.home), "STUB_LOG": str(box.log), "TMPDIR": str(tmp),
         "CLEAN_INSTALL_PROBE_SECONDS": "60"}
    p = subprocess.Popen(["bash", str(SCRIPT), "--repo", str(box.repo), "--venv", str(box.venv)], env=e,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        for _ in range(100):
            if _alive(marker):
                break
            time.sleep(0.1)
        assert _alive(marker), "the probe never started"
        p.terminate()
        p.wait(timeout=20)
        time.sleep(0.5)
        assert _alive(marker) == [], "the probe's child outlived the interrupted script"
        assert list(tmp.iterdir()) == [], "the probe's temp file was left behind"
    finally:
        subprocess.run(["pkill", "-f", marker])
        if p.poll() is None:
            p.kill()


def test_the_probe_writes_nothing_and_a_dry_run_stays_read_only_even_with_an_old_venv_beside(box):
    """works() runs the installed command. It must set PYTHONDONTWRITEBYTECODE so an editable install writes no .pyc files."""
    probe = box.tmp / "probe-env.txt"
    old = Path(str(box.venv) + ".old")
    box.venv.rename(old)
    (old / "bin/factory").write_text(f'#!/bin/sh\necho "PYTHONDONTWRITEBYTECODE=$PYTHONDONTWRITEBYTECODE" >>{probe}\necho "usage: factory"\n')
    (old / "bin/factory").chmod(0o755)
    before = sorted(str(p.relative_to(box.tmp)) for p in box.tmp.rglob("*") if ".git" not in p.parts)
    r = box.run("--dry-run")
    assert r.returncode == 0, r.stdout + r.stderr
    assert probe.read_text().strip() == "PYTHONDONTWRITEBYTECODE=1"
    after = sorted(str(p.relative_to(box.tmp)) for p in box.tmp.rglob("*") if ".git" not in p.parts)
    assert after == sorted(before + ["probe-env.txt"]), "a dry run moved or wrote something besides the probe's own note"


def test_a_ctrl_c_during_the_build_removes_the_half_made_new_folder(box):
    """uv can create <venv>.new before it writes pyvenv.cfg. A Ctrl-C then used to leave it, and the next run refused it as
    "not a virtual environment", so the owner had to clean up by hand."""
    slow_uv = box.tmp / "slowbin"
    slow_uv.mkdir()
    # The folder is the last argument that is not a flag, `venv` or the value after --python.
    (slow_uv / "uv").write_text('#!/bin/sh\n[ "$1" = "venv" ] && { d=""; skip=0; for a in "$@"; do if [ "$skip" = 1 ]; then skip=0; continue; fi; case "$a" in -q|venv|--relocatable) ;; --python) skip=1;; *) d="$a";; esac; done; mkdir -p "$d/bin"; sleep 31; }\nexit 0\n')
    (slow_uv / "uv").chmod(0o755)
    e = {"PATH": f"{slow_uv}:{os.environ['PATH']}", "HOME": str(box.home), "STUB_LOG": str(box.log)}
    new = Path(str(box.venv) + ".new")
    p = subprocess.Popen(["bash", str(SCRIPT), "--repo", str(box.repo), "--venv", str(box.venv)], env=e,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        for _ in range(150):
            if new.exists():
                break
            time.sleep(0.1)
        assert new.exists() and not (new / "pyvenv.cfg").exists(), "the build never got to the half-made state"
        os.killpg(p.pid, 2)  # SIGINT to the whole group, as Ctrl-C does
        p.wait(timeout=10)
        assert p.returncode == 130
        assert not new.exists(), "the half-made <venv>.new was left behind"
        assert (box.venv / "OLD").exists()
        assert box.run("--dry-run").returncode == 0, "the next run must not refuse a leftover"
    finally:
        subprocess.run(["pkill", "-f", "sleep 31"])
        if p.poll() is None:
            os.killpg(p.pid, 9)


def test_a_bad_flag_is_a_usage_error_with_exit_2(box):
    r = box.run("--bogus")
    assert r.returncode == 2 and "usage:" in r.stderr
