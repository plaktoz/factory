"""A fixture repo built once per test process and copied into each test that asks for it.

Making a repo costs a real `git commit`, and the managed secrets scan runs on every commit (about 70 processes; owner
decision `keep-company-scan-on-test-pushes` keeps it on). A suite that built the same starting repo for each of about
500 tests spent most of its time in that scan. Here the first test of a process builds the repo with the same real,
scanned commands as before, and every later test gets a byte copy of it: the same commits, the same objects, the same
`origin/main`. No commit is made without the scan; the copy makes no commit.

A copy differs from its template only in where it sits. Git stores the remote's path in the two config files and in
FETCH_HEAD, so those are rewritten to the copy's own paths; nothing else in a repo or a bare clone names one.
"""

from __future__ import annotations

import atexit
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path

_TEMPLATES: dict[str, Path] = {}
_ROOT: Path | None = None


def _root() -> Path:
    global _ROOT
    if _ROOT is None:
        _ROOT = Path(tempfile.mkdtemp(prefix="repo-templates-"))
        atexit.register(shutil.rmtree, _ROOT, True)
    return _ROOT


def _git(*args: str) -> None:
    subprocess.run(["git", *args], check=True, capture_output=True)


def seeded_repo(tmp_path: Path, key: str, build: Callable[[Path], None], *, remote: bool = True) -> Path:
    """`tmp_path/repo`: a git repo on `main` whose one commit `init` holds what `build(src)` wrote. With `remote`, it
    has a bare clone at `tmp_path/remote.git` as `origin`, fetched, so `origin/main` exists without a push.

    `key` names the content: two fixtures that build different trees must pass different keys."""
    slot = f"{key}-remote" if remote else key
    template = _TEMPLATES.get(slot)
    if template is None:
        # Built in a fresh folder and kept only when every step passed, so a failed build fails one test, not the rest.
        template = Path(tempfile.mkdtemp(prefix=f"{slot}-", dir=_root()))
        try:
            _build(template, build, remote=remote)
        except BaseException:
            shutil.rmtree(template, ignore_errors=True)
            raise
        _TEMPLATES[slot] = template
    src = tmp_path / "repo"
    shutil.copytree(template / "repo", src, symlinks=True)
    if remote:
        bare = tmp_path / "remote.git"
        shutil.copytree(template / "remote.git", bare, symlinks=True)
        _git("-C", str(src), "remote", "set-url", "origin", str(bare))
        _git("-C", str(bare), "remote", "set-url", "origin", str(src))
        fetch_head = src / ".git" / "FETCH_HEAD"
        fetch_head.write_text(fetch_head.read_text().replace(str(template / "remote"), str(tmp_path / "remote")))
    return src


def _build(template: Path, build: Callable[[Path], None], *, remote: bool) -> None:
    src = template / "repo"
    # `git commit` and `git fetch` start a detached `git maintenance run --auto`, which can still be writing in the
    # template's .git while the next test copies it. The template is built once and never needs one.
    quiet = ("-c", "maintenance.auto=false")
    _git("init", "-q", "-b", "main", str(src))
    build(src)
    _git("-C", str(src), "add", "-A")
    _git(*quiet, "-C", str(src), "-c", "user.name=test", "-c", "user.email=test@example.invalid",
         "commit", "-q", "-m", "init")
    if remote:
        # A bare clone and a fetch give origin/main without a push: the managed pre-push scan costs a push each.
        bare = template / "remote.git"
        _git("clone", "-q", "--bare", str(src), str(bare))
        _git("-C", str(src), "remote", "add", "origin", str(bare))
        _git(*quiet, "-C", str(src), "fetch", "-q", "origin")
