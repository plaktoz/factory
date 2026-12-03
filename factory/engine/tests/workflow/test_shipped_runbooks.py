"""E9: the three runbooks the kit ships in factory/runbooks/. Each names a role and no folder: its scope comes from the
repo's `apps` (repo_rules.default_scope_for_role), so no shipped file may write `scope`."""

import subprocess

import pytest

from factory_engine import skills
from factory_engine.config import Config
from factory_engine.runbooks import DESCRIPTION_MAX, load_runbook
from factory_engine.yamlio import load_yaml

CFG = Config(machine={}, repo={})
SHIPPED = ["contract", "backend", "frontend"]


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setenv("FACTORY_HOME", str(tmp_path / "home"))
    skills.use_kit(skills.KIT)
    r = tmp_path / "repo"
    (r / ".factory" / "config" / "runbooks").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(r)], check=True)
    return r


@pytest.mark.parametrize("name", SHIPPED)
def test_a_shipped_runbook_loads_with_the_real_kit_and_no_repo_override(repo, name):
    rb = load_runbook(repo, CFG, name)
    assert rb.name == name
    assert 0 < len(rb.description) <= DESCRIPTION_MAX and "\n" not in rb.description
    assert rb.skill == "implement" and rb.timeout_minutes
    skills.resolve_skill(rb.skill, repo, CFG)


@pytest.mark.parametrize("name", SHIPPED)
def test_a_shipped_runbook_names_no_scope_so_the_repos_apps_decide(repo, name):
    assert "scope" not in load_yaml((skills.KIT / "runbooks" / f"{name}.yaml").read_text())
    assert load_runbook(repo, CFG, name).scope == []


def test_a_repo_override_of_a_shipped_name_wins(repo):
    shipped = load_runbook(repo, CFG, "backend")
    (repo / ".factory" / "config" / "runbooks" / "backend.yaml").write_text(
        'description: "Our own server work."\nskill: implement\nscope: [mine/**]\n')
    mine = load_runbook(repo, CFG, "backend")
    assert mine.description == "Our own server work." and mine.scope == ["mine/**"]
    assert shipped.description != mine.description
