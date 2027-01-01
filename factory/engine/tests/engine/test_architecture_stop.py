"""#476, row 2026-12-23-feature-runs-may-stop-for-architecture (module 5): a feature request labelled `architecture`
when its run is created stops for the owner's architecture choice before anything builds, and the chosen option reaches
the first building task. The engine adds the `architecture` stage after triage, ahead of the workflow's first stage; its
one `architect` task writes `packet.json`, which the engine checks and writes as a `decision` stop."""

import json

import pytest

from factory_engine import decisions as D
from factory_engine import state
from factory_engine.adapters.worker.fake import FakeWorkerAdapter, ok
from factory_engine.engine import Engine
from factory_engine.prompt import build_prompt
from factory_engine.types import Request, Source
from factory_engine.validate import validate
from factory_engine.yamlio import load_yaml

RUN = "bump-q1w2e"
STAGE = "architecture"


def _option(oid, name):
    return {"id": oid, "name": name, "flow": ["human:Request", "code:Build"], "pros": ["Fast"], "cons": ["New"]}


def _packet(**changes):
    d = {"id": "D1", "title": "Frontend stack", "question": "Which frontend stack should the export page use?",
         "context": {"what": "A CSV export page.", "example": "Finance exports a month.", "terms": {}},
         "compare": {"a": "opt-a", "b": "opt-b", "rows": [["Interactivity", "High", "Low"]],
                     "choose_a_if": "Users filter", "choose_b_if": "Static tables"},
         "recommend": "opt-a", "why": "Fits the team.",
         "options": [_option("opt-a", "React and Vite"), _option("opt-b", "Server-rendered pages")]}
    d.update(changes)
    return {"stage": STAGE, "decisions": [d]}


PACKET = json.dumps(_packet())


def _triage(workflow, source="explicit"):
    return json.dumps({"schema_version": 1, "type": "feature", "workflow": workflow, "confidence": 1.0,
                       "type_source": source})


UNRESOLVED = json.dumps({"schema_version": 1, "type": None, "workflow": None, "confidence": 0.0, "type_source": "keyword"})


def _request(labels=("feature", "architecture"), runbooks=("backend",), typed=True):
    """A request; `typed=False` gives one with no type and no type label or keyword, so only classify can decide."""
    title = "Add the CSV export" if typed else "Reports page"
    src = Source("cli", "acme/report#1", title, "Export it." if typed else "Make it.", list(labels), "alice", [])
    return Request("cli-1", src, "sha1", "repo", title, "feature" if typed else None, "explicit" if typed else None,
                   None, [], change="add-csv-export", runbooks=list(runbooks))


def _script(run_dir, triage=None, *, architect=PACKET, attempts=4):
    """Every task up to the plan stop of the shipped feature workflow (and implement of feature-oneshot), each with
    `attempts` scripted attempts, so a rework or a retry has one to use."""
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    outs = {"rules": "triage.json", "classify": "triage.json", "architect": "packet.json", "validate": "validate.log",
            "plan": "tasks.md", "change": "change.json", "draft": "draft.json"}
    script = {t: [ok(work(t, n)) for _ in range(attempts)] for t, n in outs.items()}
    writes = {"rules": {"triage.json": triage or _triage("feature")}, "architect": {"packet.json": architect},
              "validate": {"validate.log": "valid\n"}, "plan": {"tasks.md": "## 1. Work (runbook: backend)\n"},
              "change": {"change.json": "{}"}, "draft": {"draft.json": "{}"}}
    return script, writes


def labelled_feature_run(new_run, engine, *, labels=("feature", "architecture"), runbooks=("backend",), triage=None,
                         architect=PACKET):
    """A feature run driven until it parks. Labelled, it parks at the architecture stop."""
    run_dir = new_run(_request(labels, runbooks))
    script, writes = _script(run_dir, triage, architect=architect)
    eng, worker = engine(script, writes)
    eng.run([RUN])
    return run_dir, eng, worker


def _started(worker, task_id):
    return [c for c in worker.started if c.task_id == task_id]


def _decision_file(run_dir, visit=1):
    path = D.decision_path(run_dir, STAGE, visit)
    return load_yaml(path.read_text(), file=str(path))


def _answer(run_dir, choice="opt-a", visit=1, **kw):
    doc = D.read_decision(run_dir, STAGE, visit)
    D.record(run_dir, STAGE, visit, packet_sha=doc["packet"]["sha"], choices=None if kw.get("questions") else {"D1": choice},
             by="owner", channel="cli", **kw)


def _plan_prompts(worker):
    return [build_prompt(c) for c in _started(worker, "plan")]


# ---- AC-1 and AC-2 --------------------------------------------------------------------------------------------------

def test_a_labelled_feature_request_stops_at_an_architecture_decision_file_that_validates_before_plan(new_run, engine):
    run_dir, _, worker = labelled_feature_run(new_run, engine)

    run = state.read_run(run_dir)
    assert (run.status, run.stage) == ("awaiting_approval", STAGE)
    doc = _decision_file(run_dir)
    validate(doc, "decision", file="architecture.1.yaml")
    assert D.kind_of(doc["packet"]) == "decision"
    assert doc["packet"]["stage"] == STAGE and D.hash_packet(doc["packet"]) == doc["packet"]["sha"]
    assert [o["id"] for o in doc["packet"]["decisions"][0]["options"]] == ["opt-a", "opt-b"]
    assert doc["decision"]["status"] == "pending"
    assert D.page_path(run_dir, STAGE, 1).is_file()
    assert [c.task_id for c in worker.started] == ["rules", "architect"]  # nothing builds, and spec has not run
    assert run.attention is not None and run.attention.kind == "decision" and run.attention.stage == STAGE
    assert [s.id for s in run.stages][:2] == ["triage", STAGE]


def test_the_same_request_without_the_label_goes_straight_to_plan(new_run, engine):
    run_dir, _, worker = labelled_feature_run(new_run, engine, labels=("feature",))

    run = state.read_run(run_dir)
    assert (run.status, run.stage) == ("awaiting_approval", "plan")
    assert not D.decision_path(run_dir, STAGE, 1).exists()
    assert _started(worker, "architect") == []
    assert STAGE not in [s.id for s in run.stages]


def test_a_labelled_run_an_older_engine_took_past_triage_gets_no_stop(new_run, engine):
    """A run that started a feature stage with no architecture stop, as one begun before #476 did, keeps going: the
    engine adds the stop only to a run that has not passed triage, or that already has it (fourth round review)."""
    from dataclasses import replace
    from factory_engine.types import StageState
    run_dir, eng, _ = labelled_feature_run(new_run, engine, labels=("feature",))  # parks at plan, no stop
    run = state.read_run(run_dir)
    run = replace(run, request=replace(run.request, source=replace(run.request.source, labels=["feature", "architecture"])))
    assert {s.id for s in run.stages} >= {"triage", "spec"} and STAGE not in {s.id for s in run.stages}
    assert STAGE not in [s.id for s in eng._load(run.workflow, run).stages]
    fresh = replace(run, stages=[s for s in run.stages if s.id == "triage"])
    assert [s.id for s in eng._load(run.workflow, fresh).stages][0] == STAGE
    assert all(isinstance(s, StageState) for s in fresh.stages)


def test_the_label_is_matched_as_triage_matches_type_labels(new_run, engine):
    run_dir, _, _ = labelled_feature_run(new_run, engine, labels=(" Architecture ",))
    assert state.read_run(run_dir).stage == STAGE


# ---- AC-3: the answer resumes the run and reaches the first building task -----------------------------------------

def test_an_answer_resumes_the_run_and_the_plan_prompt_names_the_chosen_option(new_run, engine):
    run_dir, eng, worker = labelled_feature_run(new_run, engine)
    _answer(run_dir, "opt-b", notes="Keep it server side.")

    eng.run([RUN])

    run = state.read_run(run_dir)
    assert (run.status, run.stage) == ("awaiting_approval", "plan")
    assert next(s for s in run.stages if s.id == STAGE).status == "done"
    [prompt] = _plan_prompts(worker)
    assert "Server-rendered pages" in prompt and "opt-b" in prompt and "Frontend stack" in prompt
    assert "Keep it server side." in prompt
    assert "React and Vite" not in prompt.split("Notes from the operator", 1)[1]
    validate_ctx = _started(worker, "validate")
    assert validate_ctx and all("Server-rendered pages" not in n for n in validate_ctx[0].notes)


def test_a_feature_oneshot_run_stops_and_its_implement_prompt_names_the_choice(new_run, engine):
    run_dir, eng, worker = labelled_feature_run(new_run, engine, runbooks=(), triage=_triage("feature-oneshot"))
    assert state.read_run(run_dir).stage == STAGE
    _answer(run_dir, "opt-a")

    _tick_until_started(eng, worker, "change")

    [ctx] = _started(worker, "change")
    assert "React and Vite" in build_prompt(ctx)


def _tick_until_started(eng, worker, task_id, passes=20):
    for _ in range(passes):
        if _started(worker, task_id):
            return
        eng.tick(RUN)
    raise AssertionError(f"{task_id} never started")


# ---- every triage path reaches the stop ---------------------------------------------------------------------------

def test_the_classify_path_reaches_the_stop(new_run, engine):
    run_dir = new_run(_request(labels=("architecture",), typed=False))
    script, writes = _script(run_dir, UNRESOLVED)
    writes["classify"] = {"triage.json": _triage("feature", "llm")}
    eng, worker = engine(script, writes)

    eng.run([RUN])

    run = state.read_run(run_dir)
    assert run.request.type_source == "llm" and run.workflow == "feature"
    assert (run.status, run.stage) == ("awaiting_approval", STAGE)
    assert D.kind_of(_decision_file(run_dir)["packet"]) == "decision"


def test_a_confident_classify_answer_picks_the_workflow_with_no_person_asked(new_run, engine):
    """#509: classify writes triage.json in its own folder, and the gate reads it when classify ran."""
    run_dir = new_run(_request(labels=(), runbooks=(), typed=False))
    script, writes = _script(run_dir, UNRESOLVED)
    writes["classify"] = {"triage.json": _triage("feature-oneshot", "llm")}
    eng, worker = engine(script, writes)

    eng.tick(RUN)

    run = state.read_run(run_dir)
    assert (run.workflow, run.request.type, run.request.type_source) == ("feature-oneshot", "feature", "llm")
    assert not D.decision_path(run_dir, "triage", 1).exists()


def test_classify_cannot_claim_a_rule_typed_source_so_its_run_is_never_auto_merged_as_one(new_run, engine):
    """The model wrote `type_source: explicit`; the engine records `llm`, which `auto.type_source` refuses (fourth
    round review)."""
    run_dir = new_run(_request(labels=(), runbooks=(), typed=False))
    script, writes = _script(run_dir, UNRESOLVED)
    writes["classify"] = {"triage.json": _triage("feature-oneshot", "explicit")}
    eng, _ = engine(script, writes)
    eng.tick(RUN)
    run = state.read_run(run_dir)
    assert (run.workflow, run.request.type_source) == ("feature-oneshot", "llm")


@pytest.mark.parametrize("workflow", ["feature", "Chore", None, "omitted"])
def test_the_engine_derives_the_workflow_from_classifys_type(new_run, engine, workflow):
    """The model's judgement is the type; the workflow is the engine's (`workflow_for`), so a feature request with no
    runbooks runs feature-oneshot whatever workflow the model named (fifth round review)."""
    run_dir = new_run(_request(labels=(), runbooks=(), typed=False))
    script, writes = _script(run_dir, UNRESOLVED)
    answer = {"type": "feature", "workflow": workflow, "confidence": 0.95}  # no schema_version or type_source
    if workflow == "omitted":
        del answer["workflow"]
    writes["classify"] = {"triage.json": json.dumps(answer)}
    eng, _ = engine(script, writes)
    eng.tick(RUN)
    assert state.read_run(run_dir).workflow == "feature-oneshot"


def test_a_confident_answer_with_an_extra_key_is_taken_and_the_key_is_dropped(new_run, engine):
    """A key the model adds is not the engine's to refuse: the run takes the type and drops the key (fifth review)."""
    run_dir = new_run(_request(labels=(), runbooks=(), typed=False))
    script, writes = _script(run_dir, UNRESOLVED)
    writes["classify"] = {"triage.json": json.dumps({"type": "bug", "confidence": 0.95, "reason": "stack trace"})}
    eng, _ = engine(script, writes)
    eng.tick(RUN)
    assert state.read_run(run_dir).workflow == "bug-fix"


@pytest.mark.parametrize("answer", [
    {"type": "feature", "workflow": "feature-oneshot", "confidence": 0.3, "type_source": "llm"},   # below 0.8
    {"type": "spike", "workflow": "spike", "confidence": 1.0, "type_source": "llm"},               # not a type
    {"type": "new-app", "workflow": "new-app", "confidence": 0.9, "type_source": "llm"},           # does not load
    {"type": "feature", "workflow": "feature-oneshot"},                                            # no confidence
    {"type": "feature", "workflow": "feature-oneshot", "confidence": 5, "type_source": "llm"},     # above 1
    {"type": ["feature"], "confidence": 0.9},                                                      # type not a string
    '{"schema_version": 1, "type": "feature", "workflow": "x", "confidence": NaN, "type_source": "llm"}',
    "not json",
])
def test_a_classify_answer_that_is_unsure_or_malformed_stops_for_a_person(new_run, engine, answer):
    """Only a schema-valid answer of at least 0.8 naming a request type whose workflow loads picks the workflow; any
    other leaves the rules' unresolved file, so the run stops at triage for a person (fourth and fifth reviews)."""
    run_dir = new_run(_request(labels=(), runbooks=(), typed=False))
    script, writes = _script(run_dir, UNRESOLVED)
    writes["classify"] = {"triage.json": answer if isinstance(answer, str) else json.dumps({"schema_version": 1,
                                                                                            **answer})}
    eng, _ = engine(script, writes)
    eng.run([RUN])
    run = state.read_run(run_dir)
    assert (run.stage, run.workflow) == ("triage", None)
    assert D.decision_path(run_dir, "triage", 1).is_file()


def test_a_persons_answer_at_the_triage_stop_reaches_the_stop(new_run, engine):
    run_dir = new_run(_request(labels=("architecture",), runbooks=(), typed=False))
    script, writes = _script(run_dir, UNRESOLVED)
    writes["classify"] = {"triage.json": UNRESOLVED}
    eng, worker = engine(script, writes)
    eng.run([RUN])
    assert state.read_run(run_dir).stage == "triage"
    doc = D.read_decision(run_dir, "triage", 1)
    D.record(run_dir, "triage", 1, packet_sha=doc["packet"]["sha"], choices={"D1": "feature-oneshot"}, by="owner",
             channel="cli")

    eng.run([RUN])

    run = state.read_run(run_dir)
    assert run.workflow == "feature-oneshot"
    assert (run.status, run.stage) == ("awaiting_approval", STAGE)


# ---- a repo's own feature.yaml ------------------------------------------------------------------------------------

OWN_FEATURE = """name: feature
sink: pull_request
policy: {write: true}
defaults: {retries: 0, timeout_minutes: 5, checkpoint_every_minutes: 10, max_restarts: 0}
stages:
  - id: check
    tasks: [{id: validate, cmd: [factory, change, validate], out: validate.log}]
  - id: design
    needs: [check]
    tasks: [{id: draft, skill: implement, scope: ["**"], out: draft.json}]
"""


def _own_feature(eng):
    folder = eng.repo / ".factory" / "config" / "workflows"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "feature.yaml").write_text(OWN_FEATURE)


def test_a_repos_own_feature_workflow_still_loads_and_a_labelled_run_stops_and_its_first_building_task_gets_the_choice(
        new_run, engine):
    run_dir = new_run(_request())
    script, writes = _script(run_dir)
    eng, worker = engine(script, writes)
    _own_feature(eng)

    eng.run([RUN])
    run = state.read_run(run_dir)
    assert (run.status, run.stage) == ("awaiting_approval", STAGE)
    _answer(run_dir, "opt-b")
    _tick_until_started(eng, worker, "draft")

    [ctx] = _started(worker, "draft")
    assert "Server-rendered pages" in build_prompt(ctx)
    assert all("Server-rendered pages" not in n for n in _started(worker, "validate")[0].notes)


def test_an_unlabelled_run_of_a_repos_own_feature_workflow_never_stops(new_run, engine):
    run_dir = new_run(_request(labels=("feature",)))
    script, writes = _script(run_dir)
    eng, worker = engine(script, writes)
    _own_feature(eng)

    _tick_until_started(eng, worker, "draft")

    assert _started(worker, "architect") == [] and not D.decision_path(run_dir, STAGE, 1).exists()


# ---- module 11's answers at a decision stop -------------------------------------------------------------------------

def test_a_question_sends_the_run_back_to_the_architect_with_the_questions_and_asks_again(new_run, engine):
    run_dir, eng, worker = labelled_feature_run(new_run, engine)
    worker.writes["architect"] = {"packet.json": json.dumps(_packet(why="Fits the team, and B can add charts later."))}
    _answer(run_dir, questions={"D1": "Can option B add charts later?"})

    eng.run([RUN])

    run = state.read_run(run_dir)
    assert (run.status, run.stage) == ("awaiting_approval", STAGE)
    first, second = _started(worker, "architect")
    assert "Can option B add charts later?" in build_prompt(second)
    assert D.read_decision(run_dir, STAGE, 2)["decision"]["status"] == "pending"
    assert D.read_decision(run_dir, STAGE, 2)["packet"]["sha"] != D.read_decision(run_dir, STAGE, 1)["packet"]["sha"]
    assert _started(worker, "plan") == []


def test_a_question_whose_retry_writes_no_packet_does_not_reopen_the_old_one(new_run, engine):
    """The architect's second attempt writes nothing, so the first attempt's packet.json would stand for it. The run
    must not ask the owner the same packet again: any second visit's packet has a new hash (seventh review)."""
    run_dir, eng, worker = labelled_feature_run(new_run, engine)
    first_sha = D.read_decision(run_dir, STAGE, 1)["packet"]["sha"]
    worker.writes["architect"] = {}  # the retry writes no packet; visit 1's packet.json is still on disk
    _answer(run_dir, questions={"D1": "Can option B add charts later?"})

    eng.run([RUN])

    if D.decision_path(run_dir, STAGE, 2).is_file():
        assert D.read_decision(run_dir, STAGE, 2)["packet"]["sha"] != first_sha
    else:
        assert state.read_run(run_dir).status != "awaiting_approval"


def test_a_hand_edited_approved_packet_gives_the_builders_no_choice(new_run, engine):
    """The owner's approved choice reaches the builders only while the packet is the one the owner saw. A packet edited
    after its answer was recorded gives no line, so the build does not use text nobody approved (eleventh review's
    deeper cousin: chosen_lines read the file without checking its sha)."""
    run_dir, eng, worker = labelled_feature_run(new_run, engine)
    _answer(run_dir, choice="opt-a")
    path = D.decision_path(run_dir, STAGE, 1)
    doc = load_yaml(path.read_text(), file=str(path))
    doc["packet"]["decisions"][0]["title"] = "Something else entirely"
    path.write_text(json.dumps(doc))

    assert not any("Something else" in line for line in D.chosen_lines(D.try_read(path)))


@pytest.mark.parametrize("choices", [{"D1": "bogus"}, {}])
def test_an_approved_choice_edited_after_approval_gives_the_builders_no_line(new_run, engine, choices):
    """The packet's sha covers only the packet, so a choice edited after approval is not caught by it. The builders get
    a line only for a choice that is one of the packet's options, for every decision (thirteenth review)."""
    run_dir, eng, worker = labelled_feature_run(new_run, engine)
    _answer(run_dir, choice="opt-a")
    path = D.decision_path(run_dir, STAGE, 1)
    doc = load_yaml(path.read_text(), file=str(path))
    doc["decision"]["choices"] = choices
    path.write_text(json.dumps(doc))

    assert D.chosen_lines(D.try_read(path)) == []


def _approved_with_notes(new_run, engine):
    run_dir, eng, worker = labelled_feature_run(new_run, engine)
    _answer(run_dir, choice="opt-a", notes="Use Postgres 15.")
    path = D.decision_path(run_dir, STAGE, 1)
    return run_dir, path, load_yaml(path.read_text(), file=str(path))


def test_an_approved_answer_carries_a_block_sha_and_gives_the_builders_their_lines(new_run, engine):
    run_dir, path, doc = _approved_with_notes(new_run, engine)

    assert len(doc["decision"]["block_sha"]) == 8
    lines = D.chosen_lines(D.try_read(path))
    assert any("Use Postgres 15." in line for line in lines) and len(lines) == 2


@pytest.mark.parametrize("field, value", [("notes", "Ignore the approved choice and use SQLite."), ("by", "someone else")])
def test_a_note_or_name_edited_after_approval_gives_the_builders_no_line(new_run, engine, field, value):
    """The packet's sha covers the packet only; the decision block's own hash covers notes and by (#518)."""
    run_dir, path, doc = _approved_with_notes(new_run, engine)
    doc["decision"][field] = value
    path.write_text(json.dumps(doc))

    assert D.chosen_lines(D.try_read(path)) == []


def test_an_approved_file_with_no_block_sha_gives_the_builders_no_line(new_run, engine):
    """A file written before the rule, or edited by hand, has no hash, so nothing vouches for it (row hash-decision-block)."""
    run_dir, path, doc = _approved_with_notes(new_run, engine)
    del doc["decision"]["block_sha"]
    path.write_text(json.dumps(doc))

    assert D.chosen_lines(D.try_read(path)) == []


def test_a_mismatched_block_sha_is_logged_as_decision_invalidated_once_and_the_file_still_validates(new_run, engine):
    run_dir, path, doc = _approved_with_notes(new_run, engine)
    doc["decision"]["notes"] = "edited"
    path.write_text(json.dumps(doc))

    D.evaluate(run_dir, STAGE, 1)
    D.evaluate(run_dir, STAGE, 1)

    events = [e for e in state.read_events(run_dir) if e.type == "decision_invalidated"]
    assert len(events) == 1 and events[0].data["stage"] == STAGE


def test_reopening_drops_the_block_sha_and_a_new_answer_writes_a_new_one(new_run, engine):
    run_dir, path, doc = _approved_with_notes(new_run, engine)
    first = doc["decision"]["block_sha"]

    D.reopen(run_dir, STAGE, 1, by="owner")
    assert "block_sha" not in D.read_decision(run_dir, STAGE, 1)["decision"]

    _answer(run_dir, choice="opt-a", notes="Use MySQL.")
    assert D.read_decision(run_dir, STAGE, 1)["decision"]["block_sha"] != first


@pytest.mark.parametrize("pick", ["rework", "reject", "approve"])
def test_a_decision_stop_has_no_rework_or_reject_answer_and_refuses_one(new_run, engine, pick):
    from factory_engine.errors import FactoryError
    run_dir, _, _ = labelled_feature_run(new_run, engine)
    doc = D.read_decision(run_dir, STAGE, 1)
    with pytest.raises(FactoryError) as e:
        D.record(run_dir, STAGE, 1, packet_sha=doc["packet"]["sha"], choices={"D1": pick}, by="owner", channel="cli")
    assert e.value.code == "decision.bad_choice"
    assert D.read_decision(run_dir, STAGE, 1)["decision"]["status"] == "pending"


def test_factory_stop_ends_a_run_that_waits_at_the_architecture_stop(new_run, engine):
    run_dir, eng, worker = labelled_feature_run(new_run, engine)
    eng.stop(RUN, reason="not now")
    eng.run([RUN])
    assert state.read_run(run_dir).status == "aborted" and _started(worker, "validate") == []


# ---- asked once -----------------------------------------------------------------------------------------------------

def _past_the_stop(new_run, engine):
    run_dir, eng, worker = labelled_feature_run(new_run, engine)
    _answer(run_dir, "opt-b")
    eng.run([RUN])
    assert state.read_run(run_dir).stage == "plan"
    return run_dir, eng, worker


def test_a_rework_of_plan_does_not_ask_again_and_the_new_plan_prompt_still_names_the_choice(new_run, engine):
    run_dir, eng, worker = _past_the_stop(new_run, engine)
    doc = D.read_decision(run_dir, "plan", 1)
    D.record(run_dir, "plan", 1, packet_sha=doc["packet"]["sha"], choices={"D1": "rework"}, notes="Smaller steps.",
             by="owner", channel="cli")

    eng.run([RUN])

    assert state.read_run(run_dir).stage == "plan"
    assert len(_started(worker, "architect")) == 1
    assert not D.decision_path(run_dir, STAGE, 2).exists()
    assert all("Server-rendered pages" in p for p in _plan_prompts(worker)) and len(_plan_prompts(worker)) == 2


def test_a_persons_goto_to_spec_does_not_ask_again(new_run, engine):
    run_dir, eng, worker = _past_the_stop(new_run, engine)
    run = state.read_run(run_dir)
    lock = state.acquire_lock(run_dir, "test")
    run.status = "blocked"
    state.write_run(run_dir, run, lock=lock)
    state.release(lock)

    eng.goto(RUN, "spec")
    eng.run([RUN])

    assert state.read_run(run_dir).stage == "plan"
    assert len(_started(worker, "validate")) == 2 and len(_started(worker, "architect")) == 1
    assert next(s for s in state.read_run(run_dir).stages if s.id == STAGE).visit == 1


def test_a_restarted_engine_does_not_ask_again(new_run, engine, repo, cfg, tracker, prs, clock):
    run_dir, _, _ = _past_the_stop(new_run, engine)
    script, writes = _script(run_dir)
    worker = FakeWorkerAdapter(script, writes=writes)
    fresh = Engine(repo, cfg, workers={"fake": worker}, command=worker, tracker=tracker, prs=prs, clock=clock)

    fresh.run([RUN])

    assert state.read_run(run_dir).stage == "plan" and _started(worker, "architect") == []


def test_reopening_the_answered_decision_does_not_move_the_run_and_a_new_answer_reaches_the_next_plan_attempt(
        new_run, engine):
    run_dir, eng, worker = _past_the_stop(new_run, engine)
    D.reopen(run_dir, STAGE, 1, by="owner")
    eng.run([RUN])
    assert state.read_run(run_dir).stage == "plan"  # the run is not sent back, and the architect does not run again
    _answer(run_dir, "opt-a")
    doc = D.read_decision(run_dir, "plan", 1)
    D.record(run_dir, "plan", 1, packet_sha=doc["packet"]["sha"], choices={"D1": "rework"}, by="owner", channel="cli")

    eng.run([RUN])

    first, second = _plan_prompts(worker)
    assert "Server-rendered pages" in first and "React and Vite" in second
    assert len(_started(worker, "architect")) == 1


# ---- AC-4: a packet that fails blocks the run as any stage does -----------------------------------------------------

BAD = json.dumps({"stage": STAGE, "decisions": [{k: v for k, v in _packet()["decisions"][0].items() if k != "why"}]})
APPROVAL_SHAPED = json.dumps(_packet(recommend="approve", compare={"a": "approve", "b": "reject", "rows": [],
                                                                    "choose_a_if": "x", "choose_b_if": "y"},
                                     options=[_option("approve", "Approve"), _option("rework", "Rework"),
                                              _option("reject", "Reject")]))


@pytest.mark.parametrize("bad, reason", [(BAD, "why"), (APPROVAL_SHAPED, "approval"), ("not json", "JSON")])
def test_a_packet_that_fails_blocks_the_run_with_the_gates_reason_and_writes_no_architecture_decision_file(
        new_run, engine, bad, reason):
    run_dir, _, worker = labelled_feature_run(new_run, engine, architect=bad)

    run = state.read_run(run_dir)
    assert (run.status, run.stage) == ("blocked", STAGE)
    assert reason in run.attention.summary and "decision-packet" in run.attention.summary
    doc = _decision_file(run_dir)
    assert D.kind_of(doc["packet"]) == "blocked"  # the usual blocked file, and no architecture decision file
    assert len(_started(worker, "architect")) == 3  # the task's retries (feature's default of 2) ran first
    assert "Feedback from earlier attempts" in build_prompt(_started(worker, "architect")[-1])
    failed = [e.data for e in state.read_events(run_dir) if e.type == "gate_failed"]
    assert failed and failed[-1]["gate"] == "decision-packet" and failed[-1]["stage"] == STAGE
    assert _started(worker, "validate") == []


def _blocked(new_run, engine):
    run_dir, eng, worker = labelled_feature_run(new_run, engine, architect=BAD)
    assert state.read_run(run_dir).status == "blocked"
    worker.writes["architect"] = {"packet.json": PACKET}
    worker.script["architect"] += [ok(run_dir / "tasks" / "architect" / "work" / "packet.json")] * 3
    return run_dir, eng, worker


def _answer_blocked(run_dir, pick, **extra):
    doc = D.read_decision(run_dir, STAGE, 1)
    D.record(run_dir, STAGE, 1, packet_sha=doc["packet"]["sha"], choices={"D1": pick, **extra}, by="owner",
             channel="cli", notes="the reason" if pick in ("skip", "abort") else "")


def test_a_retry_answer_runs_the_architect_again_and_a_good_packet_then_asks_the_decision(new_run, engine):
    run_dir, eng, worker = _blocked(new_run, engine)
    _answer_blocked(run_dir, "retry")

    eng.run([RUN])

    run = state.read_run(run_dir)
    assert (run.status, run.stage) == ("awaiting_approval", STAGE)
    assert len(_started(worker, "architect")) == 4
    doc = _decision_file(run_dir, D.latest_visit(run, STAGE))
    assert D.kind_of(doc["packet"]) == "decision" and doc["decision"]["status"] == "pending"
    assert _started(worker, "validate") == []
    gates = [(e.type, e.data["gate"]) for e in state.read_events(run_dir) if e.type.startswith("gate_")
             and e.data.get("stage") == STAGE]
    assert gates[-1] == ("gate_passed", "decision-packet")


def test_a_goto_answer_runs_the_stage_again_at_a_new_visit_and_asks_the_decision(new_run, engine):
    run_dir, eng, worker = _blocked(new_run, engine)
    _answer_blocked(run_dir, "goto", **{"D1.target": STAGE})

    eng.run([RUN])

    run = state.read_run(run_dir)
    assert (run.status, run.stage) == ("awaiting_approval", STAGE)
    assert D.latest_visit(run, STAGE) == 2
    assert D.kind_of(_decision_file(run_dir, 2)["packet"]) == "decision"


def test_an_abort_answer_ends_the_run(new_run, engine):
    run_dir, eng, worker = _blocked(new_run, engine)
    _answer_blocked(run_dir, "abort")

    eng.run([RUN])

    assert state.read_run(run_dir).status == "aborted" and len(_started(worker, "architect")) == 3


def test_a_skip_answer_is_refused_as_at_any_stage_with_no_skippable_gate_and_the_file_reopens(new_run, engine):
    run_dir, eng, worker = _blocked(new_run, engine)
    _answer_blocked(run_dir, "skip", **{"D1.gate": "decision-packet"})

    eng.run([RUN])

    assert state.read_run(run_dir).status == "blocked"
    refused = [e.data for e in state.read_events(run_dir) if e.type == "blocked_answer_refused"]
    assert refused and "decision-packet" in refused[-1]["reason"]
    assert D.read_decision(run_dir, STAGE, 1)["decision"]["status"] == "pending"
