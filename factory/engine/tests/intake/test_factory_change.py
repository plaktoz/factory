"""The feature workflow's commands, `factory change validate` and `factory change archive` (feature-openspec.md
section 4B.1, Q8, Q10, E4, E6).

The engine copies the run's request.json into a deterministic task's folder. The command reads `change` from it,
checks that openspec/changes/<id>/ is in the task's worktree, and runs `openspec validate <id> --strict` there. The
OpenSpec CLI is injected, so these tests never need it installed.
"""

import json
from pathlib import Path

import pytest

from factory_engine.errors import FactoryError
from factory_engine.types import Request, Source


def _request(**over) -> Request:
    src = Source("markdown", "csv.md", "Add CSV export", "body", [], None, [])
    base = dict(request_id="md-1", source=src, body_sha="sha", repo="app", title=src.title, type="feature",
                type_source="front_matter", priority=None, acceptance=[], change="add-csv-export", runbooks=["backend"])
    return Request(**{**base, **over})


def _setup(tmp_path, monkeypatch, req: Request, *, change_folder: bool = True, openspec_folder: bool = True):
    from factory_engine.state import _dataclass_doc
    task, worktree = tmp_path / "task", tmp_path / "wt"
    task.mkdir()
    worktree.mkdir()
    (task / "request.json").write_text(json.dumps({"schema_version": 1, **_dataclass_doc(req)}))
    if openspec_folder:
        (worktree / "openspec" / "changes").mkdir(parents=True)
    if openspec_folder and change_folder and req.change:
        (worktree / "openspec" / "changes" / req.change).mkdir()
    monkeypatch.setenv("FACTORY_TASK_DIR", str(task))
    monkeypatch.setenv("FACTORY_WORKTREE", str(worktree))
    return task, worktree


class _Runner:
    """Stands in for the OpenSpec CLI: records the call and returns the exit code and output it is given."""

    def __init__(self, code: int = 0, output: str = "Change 'add-csv-export' is valid"):
        self.code, self.output, self.calls = code, output, []

    def __call__(self, args: list[str], cwd: Path) -> tuple[int, str]:
        self.calls.append((args, cwd))
        return self.code, self.output


def test_a_valid_change_runs_openspec_validate_strict_in_the_worktree_and_passes(tmp_path, monkeypatch):
    from factory_engine.change_cli import run_validate
    task, worktree = _setup(tmp_path, monkeypatch, _request())
    runner = _Runner(0)
    assert run_validate(runner=runner) == 0
    assert runner.calls == [(["openspec", "validate", "add-csv-export", "--strict"], worktree)]
    assert "is valid" in (task / "validate.log").read_text()


def test_a_change_that_fails_validation_exits_non_zero_with_openspecs_output_in_the_log(tmp_path, monkeypatch):
    from factory_engine.change_cli import run_validate
    task, _ = _setup(tmp_path, monkeypatch, _request())
    assert run_validate(runner=_Runner(1, "requirements.0.scenarios: Requirement must have at least one scenario")) == 1
    assert "at least one scenario" in (task / "validate.log").read_text()


def test_a_request_that_names_no_change_is_refused_before_openspec_runs(tmp_path, monkeypatch):
    from factory_engine.change_cli import run_validate
    _setup(tmp_path, monkeypatch, _request(change=None))
    runner = _Runner(0)
    with pytest.raises(FactoryError) as e:
        run_validate(runner=runner)
    assert e.value.code == "change.not_named" and runner.calls == []


def test_a_repo_with_no_openspec_folder_names_openspec_init_as_the_fix(tmp_path, monkeypatch):
    """Q10: the run blocks at `spec` and names `openspec init` as the fix."""
    from factory_engine.change_cli import run_validate
    _setup(tmp_path, monkeypatch, _request(), openspec_folder=False)
    runner = _Runner(0)
    with pytest.raises(FactoryError) as e:
        run_validate(runner=runner)
    assert e.value.code == "change.no_openspec" and "openspec init" in e.value.hint and runner.calls == []


def test_a_change_missing_from_the_base_branch_names_the_folder_and_the_spec_pr(tmp_path, monkeypatch):
    """E4: the change must be merged before the run starts, so a missing folder points at the spec pull request."""
    from factory_engine.change_cli import run_validate
    _setup(tmp_path, monkeypatch, _request(), change_folder=False)
    runner = _Runner(0)
    with pytest.raises(FactoryError) as e:
        run_validate(runner=runner)
    assert e.value.code == "change.missing" and "openspec/changes/add-csv-export" in e.value.message
    assert runner.calls == []


def test_a_missing_openspec_cli_is_a_named_error_not_a_crash(tmp_path, monkeypatch):
    from factory_engine.change_cli import run_validate
    _setup(tmp_path, monkeypatch, _request())

    def absent(args, cwd):
        raise FileNotFoundError(args[0])

    with pytest.raises(FactoryError) as e:
        run_validate(runner=absent)
    assert e.value.code == "change.openspec_missing" and "factory doctor" in e.value.hint


def test_the_triage_request_reader_keeps_the_change_and_runbooks(tmp_path):
    """The shared reader in triage_cli predates E3; it must carry the two fields, or `change validate` sees none."""
    from factory_engine.state import _dataclass_doc
    from factory_engine.triage_cli import read_request
    path = tmp_path / "request.json"
    path.write_text(json.dumps({"schema_version": 1, **_dataclass_doc(_request())}))
    req = read_request(path)
    assert req.change == "add-csv-export" and req.runbooks == ["backend"]


# ---- factory change archive (the `archive` stage, E6) -------------------------------------------------------------

def test_archive_runs_openspec_archive_yes_in_the_worktree_and_writes_archive_log(tmp_path, monkeypatch):
    from factory_engine.change_cli import run_archive
    task, worktree = _setup(tmp_path, monkeypatch, _request())
    runner = _Runner(0, "Specs updated. Change archived as 2026-12-03-add-csv-export")
    assert run_archive(runner=runner) == 0
    assert runner.calls == [(["openspec", "archive", "add-csv-export", "--yes"], worktree)]
    assert "archived" in (task / "archive.log").read_text()
    assert not (task / "validate.log").exists()


def test_a_failed_archive_exits_non_zero_with_openspecs_output_in_archive_log(tmp_path, monkeypatch):
    from factory_engine.change_cli import run_archive
    task, _ = _setup(tmp_path, monkeypatch, _request())
    assert run_archive(runner=_Runner(1, "Target spec does not exist; only ADDED requirements are allowed")) == 1
    assert "only ADDED requirements" in (task / "archive.log").read_text()


def test_archive_refuses_a_request_that_names_no_change_before_openspec_runs(tmp_path, monkeypatch):
    from factory_engine.change_cli import run_archive
    _setup(tmp_path, monkeypatch, _request(change=None))
    runner = _Runner(0)
    with pytest.raises(FactoryError) as e:
        run_archive(runner=runner)
    assert e.value.code == "change.not_named" and runner.calls == []


def test_archive_refuses_a_repo_with_no_openspec_folder_before_openspec_runs(tmp_path, monkeypatch):
    from factory_engine.change_cli import run_archive
    _setup(tmp_path, monkeypatch, _request(), openspec_folder=False)
    runner = _Runner(0)
    with pytest.raises(FactoryError) as e:
        run_archive(runner=runner)
    assert e.value.code == "change.no_openspec" and runner.calls == []


def test_archive_refuses_a_change_missing_from_the_worktree_before_openspec_runs(tmp_path, monkeypatch):
    from factory_engine.change_cli import run_archive
    _setup(tmp_path, monkeypatch, _request(), change_folder=False)
    runner = _Runner(0)
    with pytest.raises(FactoryError) as e:
        run_archive(runner=runner)
    assert e.value.code == "change.missing" and runner.calls == []


def test_archive_with_a_missing_openspec_cli_is_a_named_error_not_a_crash(tmp_path, monkeypatch):
    from factory_engine.change_cli import run_archive
    _setup(tmp_path, monkeypatch, _request())

    def absent(args, cwd):
        raise FileNotFoundError(args[0])

    with pytest.raises(FactoryError) as e:
        run_archive(runner=absent)
    assert e.value.code == "change.openspec_missing"
