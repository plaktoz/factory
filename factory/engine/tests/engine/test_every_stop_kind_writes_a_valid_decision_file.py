"""Module 11, every stop kind (#424): each kind the engine raises is reached through a real engine run, and the decision
file it writes validates against factory/schemas/decision.schema.json. An approval packet offers approve, rework and
reject. A file that does not validate keeps the run at its stop with `decision_rejected`, and is never skipped or
overwritten. The architecture kind (`decision`) is reached by a feature request labelled `architecture`: the engine
writes the architect skill's checked packet as the stop (module 5, "Architecture stop for a labelled request", #476)."""

import ast
import inspect

import pytest

from factory_engine import decisions as D
from factory_engine import engine as engine_mod
from factory_engine import state
from factory_engine.validate import validate
from factory_engine.yamlio import load_yaml

from engine_helpers import chore_script
from test_engine import _approve_implement, _triage_that_cannot_decide
from test_architecture_stop import STAGE as ARCHITECTURE, labelled_feature_run
from test_t1_skip import _run_verify

ENGINE_STOP_KINDS = {"approval", "triage", "blocked", "decision"}


def _approval(new_run, engine, **_):
    run_dir = new_run()
    script, writes = chore_script(run_dir)
    eng, _ = engine(script, writes)
    _approve_implement(eng)
    eng.run(["bump-q1w2e"])
    return run_dir, eng, "implement"


def _triage(new_run, engine, **_):
    run_dir, eng = _triage_that_cannot_decide(new_run, engine)
    eng.run(["bump-q1w2e"])
    return run_dir, eng, "triage"


def _blocked(new_run, engine, repo, cfg, tracker, prs, clock):
    run_dir, eng = _run_verify(new_run, repo, cfg, tracker, prs, clock, "<testsuite/>")
    return run_dir, eng, "verify"


def _decision(new_run, engine, **_):
    run_dir, eng, _ = labelled_feature_run(new_run, engine)
    return run_dir, eng, ARCHITECTURE


REACH = {"approval": (_approval, "awaiting_approval"), "triage": (_triage, "awaiting_approval"),
         "blocked": (_blocked, "blocked"), "decision": (_decision, "awaiting_approval")}


@pytest.fixture
def stop(new_run, engine, repo, cfg, tracker, prs, clock):
    def reach(kind):
        how, status = REACH[kind]
        run_dir, eng, stage = how(new_run, engine, repo=repo, cfg=cfg, tracker=tracker, prs=prs, clock=clock)
        assert state.read_run(run_dir).status == status
        return run_dir, eng, stage, status
    return reach


def test_the_kinds_tested_here_are_every_kind_the_engine_raises():
    """Each `decisions.request(..., kind=...)` call in the engine names its kind as a literal, so a new kind fails here
    until it gets a row in REACH."""
    calls = [n for n in ast.walk(ast.parse(inspect.getsource(engine_mod)))
             if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "request"
             and isinstance(n.func.value, ast.Name) and n.func.value.id == "decisions"]
    kinds = {k.value.value for c in calls for k in c.keywords if k.arg == "kind"}
    assert kinds == ENGINE_STOP_KINDS == set(REACH)


@pytest.mark.parametrize("kind", sorted(ENGINE_STOP_KINDS))
def test_each_stop_kind_the_engine_reaches_writes_a_decision_file_that_validates(stop, kind):
    run_dir, _, stage, _ = stop(kind)
    path = D.decision_path(run_dir, stage, D.latest_visit(state.read_run(run_dir), stage))
    doc = load_yaml(path.read_text(), file=str(path))

    validate(doc, "decision", file=str(path))
    assert D.kind_of(doc["packet"]) == kind
    assert D.hash_packet(doc["packet"]) == doc["packet"]["sha"]
    assert doc["decision"]["status"] == "pending"
    if kind == "approval":
        assert [{o["id"] for o in d["options"]} for d in doc["packet"]["decisions"]] == [{"approve", "rework", "reject"}]


@pytest.mark.parametrize("kind", sorted(ENGINE_STOP_KINDS))
def test_a_decision_file_that_does_not_validate_keeps_the_run_at_its_stop_with_an_error(stop, kind):
    run_dir, eng, stage, status = stop(kind)
    path = D.decision_path(run_dir, stage, D.latest_visit(state.read_run(run_dir), stage))
    broken = path.read_text().replace("status: pending", "status: maybe", 1)
    assert broken != path.read_text()
    path.write_text(broken)

    result = eng.run(["bump-q1w2e"])

    assert result.runs == {"bump-q1w2e": status}
    run = state.read_run(run_dir)
    assert (run.status, run.stage) == (status, stage)
    assert path.read_text() == broken  # not replaced by a fresh file, so the person's answer is still there to fix
    rejected = [e.data for e in state.read_events(run_dir) if e.type == "decision_rejected"]
    assert [(e["stage"], e["code"]) for e in rejected] == [(stage, "config.invalid")]
    assert "maybe" in rejected[0]["reason"]

    eng.run(["bump-q1w2e"])  # a second pass over the same bytes logs nothing more
    assert len([e for e in state.read_events(run_dir) if e.type == "decision_rejected"]) == 1
