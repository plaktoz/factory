"""A rework's feedback write that fails partway is retried on the next tick (owner decision, 2026-11-24): a retry
leaves each task folder with exactly one copy of the record, and no record is written twice."""

import json
from unittest import mock

import pytest

from factory_engine import rework


def _tasks(tmp_path, names):
    for t in names:
        (tmp_path / "tasks" / t / "work").mkdir(parents=True)
    return tmp_path


def _records(run_dir, task):
    return sorted(p.name for p in (run_dir / "tasks" / task / "feedback").glob("*.json"))


def _fail_on_call(n, real):
    calls = {"n": 0}

    def write(path, doc):
        calls["n"] += 1
        if calls["n"] == n:
            raise OSError("disk full")
        return real(path, doc)

    return write


def test_a_retry_after_a_partial_write_leaves_one_record_per_task(tmp_path):
    run_dir = _tasks(tmp_path, ["a", "b"])
    real = rework.write_json_atomic
    args = dict(from_stage="propose", to_stage="root-cause", notes="tighten it", loop=1, max_loops=3, task_ids=["a", "b"])

    with mock.patch.object(rework, "write_json_atomic", _fail_on_call(2, real)):
        with pytest.raises(OSError):
            rework.build_human_feedback(run_dir, **args)
    rework.build_human_feedback(run_dir, **args)

    assert _records(run_dir, "a") == ["001-propose-to-root-cause.json"]
    assert _records(run_dir, "b") == ["001-propose-to-root-cause.json"]


def test_a_retry_rewrites_nothing_that_was_already_written(tmp_path):
    run_dir = _tasks(tmp_path, ["a", "b"])
    real = rework.write_json_atomic
    args = dict(from_stage="propose", to_stage="root-cause", notes="tighten it", loop=1, max_loops=3, task_ids=["a", "b"])
    with mock.patch.object(rework, "write_json_atomic", _fail_on_call(2, real)):
        with pytest.raises(OSError):
            rework.build_human_feedback(run_dir, **args)
    first = (run_dir / "tasks" / "a" / "feedback" / "001-propose-to-root-cause.json").read_bytes()
    rework.build_human_feedback(run_dir, **args)
    assert (run_dir / "tasks" / "a" / "feedback" / "001-propose-to-root-cause.json").read_bytes() == first


def test_a_rebuilt_human_answer_with_a_later_time_is_still_one_record(tmp_path):
    """A human rework saves no pending route, so its next pass builds the same answer again at a later time. The
    stored record differs only in `at`, and it adds nothing (ninth and eleventh reviews)."""
    from factory_engine import rework
    run_dir = tmp_path / "run"
    (run_dir / "tasks" / "plan").mkdir(parents=True)
    (run_dir / "events.jsonl").write_text("")
    first = rework.human_feedback_doc(from_stage="plan", to_stage="plan", notes="Smaller steps", loop=1, max_loops=3)
    later = {**first, "at": "2099-01-01T00:00:00+00:00"}
    rework._write_records(run_dir, first, ["plan"], max_loops=3)
    rework._write_records(run_dir, later, ["plan"], max_loops=3)
    assert len(list((run_dir / "tasks" / "plan" / "feedback").glob("*.json"))) == 1


def test_two_different_human_answers_at_the_same_route_and_loop_are_both_written(tmp_path):
    """The owner's rework at `plan` (loop 1) and, at the next plan stop, a question (also loop 1, gate `human`) have the
    same route, loop and gate. Only the notes differ, so both must be written (ninth review)."""
    from factory_engine import rework
    run_dir = tmp_path / "run"
    (run_dir / "tasks" / "plan").mkdir(parents=True)
    (run_dir / "events.jsonl").write_text("")
    rework_doc = rework.human_feedback_doc(from_stage="plan", to_stage="plan", notes="Smaller steps", loop=1, max_loops=3)
    question_doc = rework.human_feedback_doc(from_stage="plan", to_stage="plan", notes="Can it wait?", loop=1, max_loops=3)
    rework._write_records(run_dir, rework_doc, ["plan"], max_loops=3)
    rework._write_records(run_dir, question_doc, ["plan"], max_loops=3)
    notes = [json.loads(p.read_text()).get("notes") for p in sorted((run_dir / "tasks" / "plan" / "feedback").glob("*.json"))]
    assert notes == ["Smaller steps", "Can it wait?"]


def test_a_question_and_a_gate_retry_of_the_same_loop_are_both_written_to_the_architect(tmp_path):
    """Both are feedback to the architect's task at loop 1: a gate retry (`decision-packet`) and the owner's question
    (`human`). The dedupe must keep them apart, or the question is silently dropped (eighth review)."""
    from factory_engine import rework
    from factory_engine.types import GateResult
    run_dir = tmp_path / "run"
    (run_dir / "tasks" / "architect").mkdir(parents=True)
    (run_dir / "events.jsonl").write_text("")
    gate = GateResult(passed=False, gate="decision-packet", code="gate.packet", output_tail="why", details={})
    retry = rework.feedback_doc(from_stage="architecture", to_stage="architecture", result=gate, loop=1, max_loops=3)
    rework._write_records(run_dir, retry, ["architect"], max_loops=3)
    question = rework.human_feedback_doc(from_stage="architecture", to_stage="architecture",
                                         notes="Can option B add charts later?", loop=1, max_loops=3)
    rework._write_records(run_dir, question, ["architect"], max_loops=3)
    notes = [json.loads(p.read_text()).get("notes") for p in sorted((run_dir / "tasks" / "architect" / "feedback").glob("*.json"))]
    assert "Can option B add charts later?" in notes


def test_a_track_route_and_a_shared_route_at_the_same_loop_both_reach_the_track(tmp_path):
    """A failure owned by one track routes on its track key at loop 1; later, a failure owned by two tracks routes on
    the shared key at loop 1. The second has different failing tests, so the track must receive it (ninth review)."""
    from factory_engine import rework
    from factory_engine.types import GateResult
    run_dir = tmp_path / "run"
    (run_dir / "tasks" / "backend").mkdir(parents=True)
    (run_dir / "events.jsonl").write_text("")
    first = GateResult(passed=False, gate="test-python", code="gate.exit_code", output_tail="test_a fails",
                       details={"exit_code": 1})
    second = GateResult(passed=False, gate="test-python", code="gate.exit_code", output_tail="test_b fails",
                        details={"exit_code": 1})
    rework._write_records(run_dir, rework.feedback_doc(from_stage="verify", to_stage="implement", result=first, loop=1,
                                                       max_loops=2), ["backend"], max_loops=2)
    rework._write_records(run_dir, rework.feedback_doc(from_stage="verify", to_stage="implement", result=second, loop=1,
                                                       max_loops=2), ["backend"], max_loops=2)
    outputs = [json.loads(p.read_text()).get("output_tail") for p in
               sorted((run_dir / "tasks" / "backend" / "feedback").glob("*.json"))]
    assert outputs == ["test_a fails", "test_b fails"]
