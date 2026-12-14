"""`factory change validate|archive` run as the `spec` and `archive` stage commands, in the task folder, which is not a
git repo. The launcher used to send them through the run path, which added `--repo <worktree>` and the engine's
`change` parser rejected it, so the run failed at `spec`. They go to the engine's change code directly, as triage does.
"""

import json

import pytest

from factory_engine import change_cli
from factory_launcher import cli


@pytest.fixture
def task(tmp_path, monkeypatch):
    folder, worktree = tmp_path / "task", tmp_path / "wt"
    folder.mkdir()
    (worktree / "openspec" / "changes" / "add-x").mkdir(parents=True)
    (folder / "request.json").write_text(json.dumps({
        "request_id": "r1", "source": {"type": "cli", "ref": "r1", "title": "t", "body": ""}, "body_sha": "x",
        "repo": "repo", "title": "t", "type": "feature", "type_source": "explicit", "priority": None,
        "acceptance": [], "change": "add-x"}))
    monkeypatch.setenv("FACTORY_TASK_DIR", str(folder))
    monkeypatch.setenv("FACTORY_WORKTREE", str(worktree))
    monkeypatch.setenv("FACTORY_HOME", str(tmp_path / "home"))
    monkeypatch.chdir(tmp_path)  # not a git repo
    return folder


@pytest.mark.parametrize("sub,word", [("validate", "valid"), ("archive", "archived")])
def test_change_commands_run_without_a_repo(task, monkeypatch, capsys, sub, word):
    calls = []
    monkeypatch.setattr(change_cli, "_run", lambda args, cwd: (calls.append(args) or (0, "ok")))
    assert cli.main(["change", sub, "--json"]) == 0
    assert calls[0][:2] == ["openspec", sub]
    assert word in capsys.readouterr().out


def test_change_validate_failure_exits_nonzero_with_the_log_named(task, monkeypatch, capsys):
    monkeypatch.setattr(change_cli, "_run", lambda args, cwd: (1, "bad"))
    assert cli.main(["change", "validate", "--json"]) != 0
    assert "validate.log" in capsys.readouterr().out
