"""E8: `tasks_from: tracks` builds one task per track of an approved tasks.md, each from its runbook (feature-openspec.md
section 5A; Q16, Q20, Q49). The plan is the source; the runbook gives the skill, scope and gates."""

import subprocess

import pytest

from factory_engine import skills
from factory_engine.config import Config
from factory_engine.errors import FactoryError
from factory_engine.workflow import expand_tracks

CFG = Config(machine={}, repo={})
DESC = "Server work; endpoints and their tests."
PLAN = """\
## 1. Contract (runbook: contract)
- [ ] 1.1 Define the endpoint (scenario: CSV flag)

## 2. Backend (runbook: backend, needs: 1)
- [ ] 2.1 Add the renderer (scenario: CSV flag)
- [ ] 2.2 Test the header row (scenario: CSV flag)
"""


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setenv("FACTORY_HOME", str(tmp_path / "home"))
    skills.use_kit(skills.KIT)
    r = tmp_path / "repo"
    (r / ".factory" / "config" / "runbooks").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(r)], check=True)
    rb = r / ".factory" / "config" / "runbooks"
    (rb / "contract.yaml").write_text(f'description: "Contract work; the API definition."\nskill: implement\nscope: [api/**]\n')
    (rb / "backend.yaml").write_text(f'description: "{DESC}"\nskill: implement\nscope: [services/api/**]\n')
    return r


def test_each_track_becomes_one_task_with_its_runbooks_skill_and_scope(repo):
    tasks = expand_tracks(repo, CFG, PLAN)
    assert [t.id for t in tasks] == ["contract", "backend"]
    backend = next(t for t in tasks if t.id == "backend")
    assert backend.skill == "implement" and backend.scope == ["services/api/**"]


def test_a_track_needs_the_task_of_the_track_it_names(repo):
    backend = next(t for t in expand_tracks(repo, CFG, PLAN) if t.id == "backend")
    assert backend.needs == ["contract"]


def test_a_track_whose_runbook_is_missing_is_refused_with_the_runbook_named(repo):
    plan = PLAN.replace("(runbook: backend, needs: 1)", "(runbook: mobile, needs: 1)")
    with pytest.raises(FactoryError) as e:
        expand_tracks(repo, CFG, plan)
    assert e.value.code == "config.invalid" and "mobile" in e.value.message


def test_a_generated_list_that_names_the_architect_task_is_refused_whatever_the_artifact(repo):
    """Tracks, questions and a model's own list all pass through `expand_tasks_from`, so one check covers all of them
    (seventh review: a generated `architect` item shared the architect task's state)."""
    from factory_engine.types import Stage
    from factory_engine.workflow import expand_tasks_from
    art = repo / "items.json"
    art.write_text('[{"id": "architect", "skill": "implement", "scope": ["**"], "out": "x.json"}]')
    stage = Stage(id="build", needs=[], tasks=[], tasks_from="items.json", join="all", gate=[], on_fail=None,
                  on_conflict=None, approval="none", on_reject=None, sync_base=False, source="workflow",
                  task_template=None)
    with pytest.raises(FactoryError) as e:
        expand_tasks_from(stage, art)
    assert e.value.code == "config.invalid" and "architect" in e.value.message


def test_a_track_whose_runbook_is_named_as_the_engines_architect_task_is_refused(repo):
    """A track's task id is its runbook's name, so a runbook `architect` would share the architect task's state (#476,
    fifth review). The runbook file is written first, so only the reserved id can refuse it."""
    (repo / ".factory" / "config" / "runbooks" / "architect.yaml").write_text(
        'description: "A design runbook named as the engine task."\nskill: implement\nscope: [services/api/**]\n')
    plan = PLAN.replace("(runbook: backend, needs: 1)", "(runbook: architect, needs: 1)")
    with pytest.raises(FactoryError) as e:
        expand_tracks(repo, CFG, plan)
    assert e.value.code == "config.invalid" and "architect" in e.value.message


def test_a_plan_with_no_track_is_refused_with_plan_no_tracks(repo):
    with pytest.raises(FactoryError) as e:
        expand_tracks(repo, CFG, "# Tasks\n\nNothing.\n")
    assert e.value.code == "plan.no_tracks"


def test_two_parallel_tracks_with_overlapping_scopes_are_refused_like_any_generated_task(repo):
    """Two tracks that can run together may not write one file. The check applies to tracks as to any generated task.
    (A track that waits for another is ordered by needs, so an overlap between them is allowed, as it is for tasks.)"""
    (repo / ".factory" / "config" / "runbooks" / "contract.yaml").write_text(
        f'description: "Contract work."\nskill: implement\nscope: [services/**]\n')
    plan = "## 1. Contract (runbook: contract)\n- [ ] 1.1 A\n\n## 2. Backend (runbook: backend)\n- [ ] 2.1 B\n"
    with pytest.raises(FactoryError) as e:
        expand_tracks(repo, CFG, plan)
    assert e.value.code == "config.invalid" and "overlapping" in e.value.message


def test_a_track_that_waits_for_another_may_overlap_it(repo):
    (repo / ".factory" / "config" / "runbooks" / "contract.yaml").write_text(
        f'description: "Contract work."\nskill: implement\nscope: [services/**]\n')
    tasks = expand_tracks(repo, CFG, PLAN)
    assert [t.id for t in tasks] == ["contract", "backend"]


def test_every_track_but_the_contract_denies_the_contract_tracks_files(repo):
    """E10 (Q22): the contract stays fixed. A backend track's deny includes the contract's scope, and the contract's own
    deny does not, so the contract track itself may write its own files."""
    items = expand_tracks(repo, CFG, PLAN)
    by_id = {t.id: t for t in items}
    contract_scope = list(by_id["contract"].scope)
    assert contract_scope, "the contract track has a scope to protect"
    for scope_path in contract_scope:
        assert scope_path in by_id["backend"].deny, f"backend must deny the contract's {scope_path} (E10)"
    assert not set(contract_scope) & set(by_id["contract"].deny), "the contract track is not denied its own files"
