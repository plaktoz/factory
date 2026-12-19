"""tests/repo_template.py: a starting repo built once per process and copied into each test."""

import subprocess

import pytest

import repo_template as RT


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout.strip()


def _seed(src):
    (src / "app.py").write_text("x = 1\n")


@pytest.fixture
def fresh_cache(monkeypatch):
    """Each test here starts with no template built, so a build in one does not hide a build in another."""
    monkeypatch.setattr(RT, "_TEMPLATES", {})


def test_two_copies_share_the_commit_and_each_points_at_its_own_remote(tmp_path, fresh_cache):
    a = RT.seeded_repo(tmp_path / "a", "t-share", _seed)
    b = RT.seeded_repo(tmp_path / "b", "t-share", _seed)
    assert _git(a, "rev-parse", "HEAD") == _git(b, "rev-parse", "HEAD") == _git(a, "rev-parse", "origin/main")
    assert _git(a, "status", "--porcelain") == ""
    assert _git(a, "remote", "get-url", "origin") == str(tmp_path / "a" / "remote.git")
    assert _git(tmp_path / "a" / "remote.git", "remote", "get-url", "origin") == str(a)
    template_root = str(RT._root())
    for path in (a / ".git" / "config", a / ".git" / "FETCH_HEAD", tmp_path / "a" / "remote.git" / "config"):
        assert template_root not in path.read_text(), path


def test_a_commit_and_a_push_in_one_copy_do_not_reach_the_other_or_the_template(tmp_path, fresh_cache):
    a = RT.seeded_repo(tmp_path / "a", "t-iso", _seed)
    b = RT.seeded_repo(tmp_path / "b", "t-iso", _seed)
    start = _git(b, "rev-parse", "HEAD")
    (a / "app.py").write_text("x = 2\n")
    _git(a, "-c", "user.name=t", "-c", "user.email=t@x", "commit", "-q", "-am", "change")
    _git(a, "push", "-q", "origin", "HEAD:refs/heads/side")
    assert _git(b, "rev-parse", "HEAD") == start
    assert "side" not in _git(tmp_path / "b" / "remote.git", "branch", "--list")
    c = RT.seeded_repo(tmp_path / "c", "t-iso", _seed)
    assert _git(c, "rev-parse", "HEAD") == start and (c / "app.py").read_text() == "x = 1\n"


def test_a_copy_without_a_remote_has_no_origin(tmp_path, fresh_cache):
    repo = RT.seeded_repo(tmp_path, "t-noremote", _seed, remote=False)
    assert _git(repo, "remote") == ""
    assert not (tmp_path / "remote.git").exists()


def test_the_same_key_with_and_without_a_remote_are_two_templates(tmp_path, fresh_cache):
    """A key asked for first without a remote and then with one must not copy a remote that was never built, and a
    copy without one must never point at a template's bare clone."""
    plain = RT.seeded_repo(tmp_path / "p", "t-both", _seed, remote=False)
    with_remote = RT.seeded_repo(tmp_path / "r", "t-both", _seed)
    again = RT.seeded_repo(tmp_path / "q", "t-both", _seed, remote=False)
    assert _git(plain, "remote") == "" and _git(again, "remote") == ""
    assert _git(with_remote, "remote", "get-url", "origin") == str(tmp_path / "r" / "remote.git")


def test_a_build_that_fails_leaves_no_template_and_the_next_build_starts_clean(tmp_path, fresh_cache):
    calls = []

    def flaky(src):
        calls.append(src)
        (src / "app.py").write_text("x = 1\n")
        if len(calls) == 1:
            raise OSError("disk full")

    with pytest.raises(OSError, match="disk full"):
        RT.seeded_repo(tmp_path / "a", "t-fail", flaky)
    assert "t-fail-remote" not in RT._TEMPLATES
    assert not calls[0].exists()                      # the half-built folder is gone
    repo = RT.seeded_repo(tmp_path / "b", "t-fail", flaky)
    assert _git(repo, "rev-parse", "HEAD") == _git(repo, "rev-parse", "origin/main")
    assert len(calls) == 2


def test_the_template_is_built_once_per_key(tmp_path, fresh_cache):
    calls = []

    def counted(src):
        calls.append(src)
        _seed(src)

    for name in ("a", "b", "c"):
        RT.seeded_repo(tmp_path / name, "t-once", counted)
    assert len(calls) == 1
