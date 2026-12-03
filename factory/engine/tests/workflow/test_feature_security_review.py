"""A feature workflow must run `review-security` before `archive` (feature-openspec.md 4B.3 and 10A item 12).

A repo's own `feature.yaml` wins over the shipped one, so the loader refuses a feature workflow that drops the review.
"""

import re
import subprocess
from pathlib import Path

import pytest

from factory_engine import skills
from factory_engine.config import Config
from factory_engine.errors import FactoryError
from factory_engine.workflow import load_workflow

KIT = Path(__file__).resolve().parents[3]  # factory/
CFG = Config(machine={}, repo={})
SECURITY_STAGE = re.compile(r"  # Required: no `skippable`.*?\n(?=  # Command task, in the run's branch)", re.S)


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("FACTORY_HOME", str(tmp_path / "home"))
    skills.use_kit(KIT)
    yield
    skills.use_kit(Path(skills.__file__).resolve().parents[2])


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    (r / ".factory" / "config" / "workflows").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(r)], check=True)
    return r


def shipped(name: str) -> str:
    return (KIT / "workflows" / f"{name}.yaml").read_text()


def refused(repo: Path, name: str, text: str) -> FactoryError:
    (repo / ".factory" / "config" / "workflows" / f"{name}.yaml").write_text(text)
    with pytest.raises(FactoryError) as e:
        load_workflow(repo, CFG, name)
    assert e.value.code == "config.invalid" and e.value.kind == "fail_fast"
    return e.value


@pytest.mark.parametrize("name", ["feature", "feature-oneshot"])
def test_the_shipped_feature_workflows_load_with_their_security_review(repo, name):
    wf = load_workflow(repo, CFG, name)
    assert any(t.skill == "review-security" for s in wf.stages for t in s.tasks)


@pytest.mark.parametrize("name", ["feature", "feature-oneshot"])
def test_a_feature_workflow_with_no_security_review_is_refused_and_the_message_names_archive(repo, name):
    text = shipped(name)
    assert SECURITY_STAGE.search(text), "the shipped file's security stage moved; update this test's pattern"
    without = SECURITY_STAGE.sub("", text).replace("needs: [security]", "needs: [review]")
    err = refused(repo, name, without)
    assert "review-security" in str(err) and "archive" in str(err)


def test_the_security_review_must_come_before_archive_not_after_it(repo):
    text = shipped("feature")
    block = SECURITY_STAGE.search(text).group(0)
    after = SECURITY_STAGE.sub("", text).replace("needs: [security]", "needs: [review]")
    after = after.rstrip("\n") + "\n" + block.replace("needs: [review]", "needs: [archive]")
    err = refused(repo, "feature", after)
    assert "review-security" in str(err)


def test_a_repo_feature_file_with_no_type_key_takes_feature_from_its_name_and_is_checked(repo):
    text = SECURITY_STAGE.sub("", shipped("feature")).replace("needs: [security]", "needs: [review]")
    err = refused(repo, "feature", text.replace("type: feature\n", ""))
    assert "review-security" in str(err)


def test_a_workflow_of_another_type_needs_no_security_review(repo):
    text = shipped("feature").replace("type: feature", "type: other")
    text = SECURITY_STAGE.sub("", text).replace("needs: [security]", "needs: [review]")
    (repo / ".factory" / "config" / "workflows" / "feature.yaml").write_text(text)
    assert load_workflow(repo, CFG, "feature").type == "other"
