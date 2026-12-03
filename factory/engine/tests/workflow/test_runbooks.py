"""E9: a runbook is a named task template, kept in factory/runbooks/ with a repo override in .factory/config/runbooks/
(feature-openspec.md Q17, Q21, Q34, Q35; owner decisions 2026-12-03). Written before the loader exists."""

import subprocess

import pytest

from factory_engine import skills
from factory_engine.config import Config
from factory_engine.errors import FactoryError
from factory_engine.runbooks import load_runbook

CFG = Config(machine={}, repo={})
DESC = "Server work; endpoints, business rules, data access and their tests."


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setenv("FACTORY_HOME", str(tmp_path / "home"))
    skills.use_kit(skills.KIT)
    r = tmp_path / "repo"
    (r / ".factory" / "config" / "runbooks").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(r)], check=True)
    return r


def write(repo, name, text):
    (repo / ".factory" / "config" / "runbooks" / f"{name}.yaml").write_text(text)


def test_a_runbook_loads_with_its_description_skill_and_task_fields(repo):
    write(repo, "backend", f"description: \"{DESC}\"\nskill: implement\nscope: [services/api/**]\n"
          "deny: [services/api/generated/**]\ngate: [{check: scope-diff}]\ntimeout_minutes: 30\n")
    rb = load_runbook(repo, CFG, "backend")
    assert rb.description == DESC and rb.skill == "implement"
    assert rb.scope == ["services/api/**"] and rb.deny == ["services/api/generated/**"]
    assert [g.check for g in rb.gate] == ["scope-diff"] and rb.timeout_minutes == 30


def test_a_runbook_with_no_description_is_refused_at_load(repo):
    write(repo, "backend", "skill: implement\nscope: [x/**]\n")
    with pytest.raises(FactoryError) as e:
        load_runbook(repo, CFG, "backend")
    assert e.value.code == "config.invalid" and "description" in e.value.message


def test_a_description_over_the_length_limit_is_refused(repo):
    write(repo, "backend", f"description: {'x' * 260}\nskill: implement\n")
    with pytest.raises(FactoryError) as e:
        load_runbook(repo, CFG, "backend")
    assert e.value.code == "config.invalid" and "description" in e.value.message


def test_a_repo_override_wins_over_the_shipped_runbook(repo):
    write(repo, "backend", f"description: \"{DESC}\"\nskill: implement\nscope: [mine/**]\n")
    rb = load_runbook(repo, CFG, "backend")
    assert rb.scope == ["mine/**"]


def test_extends_replaces_a_field_the_file_writes_and_keeps_the_rest(repo):
    """Q34 as decided: a field the file writes replaces that field of the runbook it extends, and a field it leaves out
    comes from there. A list is replaced whole, never added to."""
    write(repo, "base", f"description: \"{DESC}\"\nskill: implement\nscope: [src/**]\ndeny: [src/gen/**]\n")
    write(repo, "backend", "extends: base\nscope: [services/api/**]\n")
    rb = load_runbook(repo, CFG, "backend")
    assert rb.scope == ["services/api/**"]          # the file's list replaces the base's
    assert rb.deny == ["src/gen/**"]                 # a field it leaves out comes from the base
    assert rb.description == DESC and rb.skill == "implement"


def test_extends_is_one_level_deep(repo):
    write(repo, "a", f"description: \"{DESC}\"\nskill: implement\n")
    write(repo, "b", "extends: a\n")
    write(repo, "c", "extends: b\n")
    with pytest.raises(FactoryError) as e:
        load_runbook(repo, CFG, "c")
    assert e.value.code == "config.invalid" and "itself extends another" in e.value.message


def test_extends_a_runbook_that_does_not_exist_is_refused(repo):
    write(repo, "backend", "extends: nothing-here\n")
    with pytest.raises(FactoryError) as e:
        load_runbook(repo, CFG, "backend")
    assert e.value.code == "config.invalid" and "nothing-here" in e.value.message


def test_a_review_list_names_review_skills_and_each_must_resolve(repo):
    write(repo, "frontend", f"description: \"{DESC}\"\nskill: implement\nreview: [review-standards]\n")
    rb = load_runbook(repo, CFG, "frontend")
    assert rb.review == ["review-standards"]
    write(repo, "frontend", f"description: \"{DESC}\"\nskill: implement\nreview: [no-such-skill]\n")
    with pytest.raises(FactoryError) as e:
        load_runbook(repo, CFG, "frontend")
    assert e.value.code == "skills.unknown"


def test_a_test_command_is_a_cmd_list(repo):
    write(repo, "backend", f"description: \"{DESC}\"\nskill: implement\ntest: {{cmd: [pytest, backend/tests]}}\n")
    assert load_runbook(repo, CFG, "backend").test == {"cmd": ["pytest", "backend/tests"]}


def test_an_unknown_key_is_refused_at_load(repo):
    write(repo, "backend", f"description: \"{DESC}\"\nskill: implement\ncolour: \"red\"\n")
    with pytest.raises(FactoryError) as e:
        load_runbook(repo, CFG, "backend")
    assert e.value.code == "config.invalid" and "colour" in e.value.message
