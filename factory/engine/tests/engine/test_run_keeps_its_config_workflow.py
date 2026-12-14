"""Section 20: a workflow in `.factory/config/workflows/` of the main checkout, edited while a run is active.

Module 3 says the engine, workflows and `.factory/config/` of a run come from its snapshot, never from the working
tree. `workflow._find` looks in `<repo>/.factory/config/workflows` first, and `repo` is the main checkout, so a repo
override added or edited after the snapshot reaches a run that has already started. This test shows which one holds.
"""

import pytest

from factory_engine import skills, state
from factory_engine.engine import Engine

from engine_helpers import chore_script
from test_run_keeps_its_kit_snapshot import BROKEN, EditsTheCheckoutMidRun


@pytest.mark.xfail(strict=True, reason="workflow._find reads <repo>/.factory/config/workflows from the live checkout, "
                                       "not from the run's kit snapshot, so a mid-run edit there changes the run")
def test_a_run_keeps_its_snapshot_when_the_checkout_config_workflow_changes_mid_run(new_run, repo, cfg, tracker, prs,
                                                                                  clock):
    run_dir = new_run()
    kit_hash = state.read_run(run_dir).kit_hash
    skills.use_kit(state.factory_home() / "kits" / kit_hash / "factory")
    override = repo / ".factory" / "config" / "workflows" / "chore.yaml"
    override.parent.mkdir(parents=True, exist_ok=True)  # not committed, so the snapshot has no such file
    script, writes = chore_script(run_dir)
    worker = EditsTheCheckoutMidRun(script, writes, override)
    eng = Engine(repo, cfg, workers={"fake": worker}, command=worker, tracker=tracker, prs=prs, clock=clock)

    result = eng.run(["bump-q1w2e"])

    assert override.read_text() == BROKEN
    assert result.runs == {"bump-q1w2e": "awaiting_approval"}
