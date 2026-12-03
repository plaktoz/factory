"""E13's engine call: when a track passes its gate, the engine ticks that track's lines in tasks.md, in the run's worktree,
and no worker writes tasks.md (feature-openspec.md Q23). Written before the call exists."""

from factory_engine import state
from factory_engine.tracks import parse_tracks
from factory_engine.tracks import tick_track_on_pass

PLAN = """\
## 1. Contract (runbook: contract)
- [ ] 1.1 Define the endpoint

## 2. Backend (runbook: backend, needs: 1)
- [ ] 2.1 Add the renderer
"""


def test_a_passed_track_has_its_lines_ticked_and_the_others_are_not(tmp_path):
    plan = tmp_path / "tasks.md"
    plan.write_text(PLAN)
    tick_track_on_pass(plan, "contract")
    text = plan.read_text()
    assert "- [x] 1.1 Define the endpoint" in text
    assert "- [ ] 2.1 Add the renderer" in text


def test_ticking_a_track_twice_leaves_the_plan_as_it_was_after_the_first(tmp_path):
    plan = tmp_path / "tasks.md"
    plan.write_text(PLAN)
    tick_track_on_pass(plan, "contract")
    once = plan.read_text()
    tick_track_on_pass(plan, "contract")
    assert plan.read_text() == once


def test_the_plan_still_parses_into_the_same_tracks_after_a_tick(tmp_path):
    plan = tmp_path / "tasks.md"
    plan.write_text(PLAN)
    before = [t.id for t in parse_tracks(PLAN)]
    tick_track_on_pass(plan, "backend")
    assert [t.id for t in parse_tracks(plan.read_text())] == before


def test_the_engine_ticks_each_track_of_a_tracks_stage_when_its_join_passes(new_run, engine, repo):
    """The end-to-end path: a tracks stage's tasks run, the join passes, and the engine ticks their tracks in the approved
    tasks.md in the run's worktree. A worker never writes that file (Q23)."""
    from factory_engine.adapters.worker.fake import ok
    from factory_engine import decisions as D
    from engine_helpers import TRIAGE_JSON
    from test_tracks_stage import PLAN, WORKFLOW, _request_naming_a_change, _runbooks

    run_dir = new_run(_request_naming_a_change())
    _runbooks(repo)
    wf = repo / ".factory" / "config" / "workflows"
    wf.mkdir(parents=True, exist_ok=True)
    (wf / "chore.yaml").write_text(WORKFLOW)
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    script = {"rules": [ok(work("rules", "triage.json"))], "plan": [ok(work("plan", "tasks.md"))],
              "contract": [ok(work("contract", "artifact.json"))], "backend": [ok(work("backend", "artifact.json"))]}
    writes = {"rules": {"triage.json": TRIAGE_JSON}, "plan": {"tasks.md": PLAN},
              "contract": {"artifact.json": "{}"}, "backend": {"artifact.json": "{}"}}
    eng, worker = engine(script, writes)
    eng.run(["bump-q1w2e"])
    eng.run(["bump-q1w2e"])
    run = state.read_run(run_dir)
    plan_path = run.worktree / "openspec" / "changes" / "add-csv-export" / "tasks.md"
    plan_path.parent.mkdir(parents=True, exist_ok=True)
    plan_path.write_text(PLAN)
    visit = 1
    doc = D.read_decision(run_dir, "plan", visit)
    D.record(run_dir, "plan", visit, packet_sha=doc["packet"]["sha"],
             choices={d["id"]: "approve" for d in doc["packet"]["decisions"]}, by="owner", channel="cli")
    eng.run(["bump-q1w2e"])
    ticked = plan_path.read_text()
    assert "- [x] 1.1 Define the endpoint (scenario: CSV flag)" in ticked
    assert "- [x] 2.1 Add the renderer (scenario: CSV flag)" in ticked
    assert "- [ ]" not in ticked
