"""#424: the engine dies while it applies a blocked file's answer. `before unblock` dies inside the routine, at the one
run.json write that unblocks the run, so the run is still blocked. `after unblock` dies after that write and before
`blocked_answer_applied`. Either way the next engine applies the answer once and writes the event once."""

import pytest

from factory_engine import decisions, notes, state, usage
from factory_engine.adapters.worker.fake import FakeWorkerAdapter, failed, ok
from factory_engine.engine import Engine
from factory_engine.errors import FactoryError

from engine_helpers import TRIAGE_JSON
from test_verify_report import JUNIT_TWO_PASS

ANSWER_STARTED, ANSWER_APPLIED = "blocked_answer_started", "blocked_answer_applied"
ANSWERS = {
    "retry": ({"D1": "retry"}, "run_retried", "the test report path moved"),
    "goto": ({"D1": "goto", "D1.target": "verify"}, "run_routed", ""),
    "skip": ({"D1": "skip", "D1.gate": "no-test-results"}, "gate_skipped", "repo has no tests yet"),
    "abort": ({"D1": "abort"}, "run_aborted", "the request is out of date"),
}


class Crash(BaseException):
    """The engine process dies here. A BaseException, so nothing in the engine can catch it."""


VERIFY = """name: chore
type: chore
sink: pull_request
policy: {write: true, deny_paths: []}
defaults: {retries: 0, timeout_minutes: 5, checkpoint_every_minutes: 10, max_restarts: 0}
stages:
  - id: verify
    tasks: [{id: be, cmd: [make, test-api], out: be.junit.xml}]
    gate: [{schema: test-report}]
    on_fail: {goto: verify, max: 1}
"""


def _blocked_and_answered(new_run, repo, cfg, tracker, prs, clock, answer):
    """A one-task verify stage, blocked at verify. A retry's note needs a task that is not done, so the retry run is
    blocked by the task's own failure, and its next attempt passes; the others by the no-test-results block, which
    `skip` names, so they write an empty report."""
    run_dir = new_run()
    junit = run_dir / "tasks" / "be" / "work" / "be.junit.xml"
    be = [failed()] + [ok(junit)] * 3 if answer == "retry" else [ok(junit)] * 3
    command = FakeWorkerAdapter({"rules": [ok(run_dir / "tasks" / "rules" / "work" / "triage.json")], "be": be},
                                writes={"rules": {"triage.json": TRIAGE_JSON},
                                        "be": {"be.junit.xml": JUNIT_TWO_PASS if answer == "retry" else "<testsuite/>"}})
    eng = Engine(repo, cfg, workers={"claude": FakeWorkerAdapter({})}, command=command, tracker=tracker, prs=prs,
                 clock=clock)
    (repo / ".factory" / "config" / "workflows").mkdir(parents=True, exist_ok=True)
    (repo / ".factory" / "config" / "workflows" / "chore.yaml").write_text(VERIFY)
    eng.run(["bump-q1w2e"])
    assert state.read_run(run_dir).status == "blocked"
    choices, _, text = ANSWERS[answer]
    sha = decisions.read_decision(run_dir, "verify", 1)["packet"]["sha"]
    decisions.record(run_dir, "verify", 1, packet_sha=sha, choices=choices, notes=text, by="me", channel="cli")
    return run_dir, eng


def _die_once(monkeypatch, *, after: bool):
    """The first run.json write that takes the run out of `blocked` dies, before or after the file is written."""
    real, crashed = state.write_run, []

    def die(run_dir, run, *, lock):
        if crashed or run.status == "blocked" or state.read_run(run_dir).status != "blocked":
            return real(run_dir, run, lock=lock)
        crashed.append(run.status)
        if after:
            real(run_dir, run, lock=lock)
        raise Crash

    monkeypatch.setattr(state, "write_run", die)
    return crashed


def _events(run_dir, kind):
    return [e.data for e in state.read_events(run_dir) if e.type == kind]


@pytest.mark.parametrize("point", ["before unblock", "after unblock"])
@pytest.mark.parametrize("answer", sorted(ANSWERS))
def test_a_crash_while_a_blocked_answer_is_applied_converges_on_the_next_run(
        new_run, repo, cfg, tracker, prs, clock, monkeypatch, answer, point):
    run_dir, eng = _blocked_and_answered(new_run, repo, cfg, tracker, prs, clock, answer)
    crashed = _die_once(monkeypatch, after=point == "after unblock")

    with pytest.raises(Crash):
        eng.run(["bump-q1w2e"])
    assert crashed
    assert (state.read_run(run_dir).status == "blocked") is (point == "before unblock")
    assert _events(run_dir, ANSWER_APPLIED) == []

    fresh = Engine(repo, cfg, workers=eng.workers, command=eng.command, tracker=tracker, prs=prs, clock=clock)
    fresh.run(["bump-q1w2e"])

    _, routine_event, text = ANSWERS[answer]
    assert len(_events(run_dir, ANSWER_STARTED)) == 1
    applied = _events(run_dir, ANSWER_APPLIED)
    assert [(e["answer"], e["stage"]) for e in applied] == [(answer, "verify")]
    assert len(_events(run_dir, routine_event)) == 1
    if answer == "retry":
        assert [n.text for n in notes.pending_notes(run_dir, "be")] + notes.delivered_notes(run_dir, "be") == [text]
    if answer == "abort":
        assert state.read_run(run_dir).status == "aborted"
    else:
        assert state.read_run(run_dir).status != "aborted"

    fresh.run(["bump-q1w2e"])  # a later engine over the same bytes changes nothing
    assert len(_events(run_dir, ANSWER_APPLIED)) == 1 and len(_events(run_dir, routine_event)) == 1



def test_a_retry_of_a_stage_whose_task_failed_starts_the_task_again_from_a_new_worktree(
        new_run, repo, cfg, tracker, prs, clock):
    """Found while building #424: a retry dropped the failed task's state and kept its worktree, so the next start found
    the path taken (`worktree path ... already exists`). The retry now deletes the task's worktree and branch too."""
    run_dir, eng = _blocked_and_answered(new_run, repo, cfg, tracker, prs, clock, "retry")

    eng.run(["bump-q1w2e"])

    assert [r.exit for r in usage.read_usage(run_dir, "be")] == ["failed", "ok"]
    assert state.read_task(run_dir, "be").status == "done"
    assert state.read_run(run_dir).status == "awaiting_approval"  # verify passed, and the run went on to its pull request


CLI_ACTIONS = {
    "retry": lambda eng: eng.retry(RUN, by="cli"),
    "goto": lambda eng: eng.goto(RUN, "verify", by="cli"),
    "skip": lambda eng: eng.skip(RUN, "no-test-results", reason="the owner skipped it", by="cli"),
    "abort": lambda eng: eng.stop(RUN, reason="the owner stopped it"),
}
RUN = "bump-q1w2e"



def test_a_cli_action_that_fails_part_way_reopens_the_file_it_replaced(new_run, repo, cfg, tracker, prs, clock,
                                                                      monkeypatch):
    """Third review of round 2: a command-line action that hits a file error after the open answer is closed reopens
    the decision file, so the run is still blocked with a question the owner can answer."""
    run_dir, eng = _blocked_and_answered(new_run, repo, cfg, tracker, prs, clock, "abort")
    real = Engine._log_once_per_block

    def die(run_dir_, event, **data):
        raise Crash

    monkeypatch.setattr(Engine, "_log_once_per_block", staticmethod(die))
    with pytest.raises(Crash):
        eng.run([RUN])
    monkeypatch.setattr(Engine, "_log_once_per_block", staticmethod(real))
    monkeypatch.setattr(Engine, "_unblock", lambda *a: (_ for _ in ()).throw(OSError(28, "No space left on device")))
    with pytest.raises(OSError):
        eng.goto(RUN, "verify", by="cli")
    assert decisions.read_decision(run_dir, "verify", 1)["decision"]["status"] == "pending"
    assert state.read_run(run_dir).status == "blocked" and _events(run_dir, ANSWER_APPLIED) == []

@pytest.mark.parametrize("answer", sorted(ANSWERS))
@pytest.mark.parametrize("action", sorted(CLI_ACTIONS))
def test_an_answer_cut_off_before_its_routine_logged_is_not_recorded_as_applied_after_a_cli_action(
        new_run, repo, cfg, tracker, prs, clock, monkeypatch, answer, action):
    """Review of round 2: the engine dies after `blocked_answer_started` and before the routine logs its event, so the
    answer never ran. The owner then acts from the command line, with the same action as the file or another one. The
    file's answer is refused, never recorded as applied, and only the command line's event is logged."""
    run_dir, eng = _blocked_and_answered(new_run, repo, cfg, tracker, prs, clock, answer)
    real = Engine._log_once_per_block

    def die(run_dir_, event, **data):
        raise Crash

    monkeypatch.setattr(Engine, "_log_once_per_block", staticmethod(die))
    with pytest.raises(Crash):
        eng.run([RUN])
    monkeypatch.setattr(Engine, "_log_once_per_block", staticmethod(real))
    assert state.read_run(run_dir).status == "blocked" and len(_events(run_dir, ANSWER_STARTED)) == 1
    if answer == "retry" and action == "skip":  # blocked by its task's failure, so `no-test-results` refuses
        with pytest.raises(FactoryError):
            CLI_ACTIONS[action](eng)
        assert decisions.read_decision(run_dir, "verify", 1)["decision"]["status"] == "pending"
        assert state.read_run(run_dir).status == "blocked" and _events(run_dir, ANSWER_APPLIED) == []
        return
    CLI_ACTIONS[action](eng)
    eng.run([RUN])
    assert _events(run_dir, ANSWER_APPLIED) == []
    assert len(_events(run_dir, "blocked_answer_refused")) == 1
    routine = ANSWERS[action][1]
    assert len(_events(run_dir, routine)) == 1
    assert all(e.get("by", "cli") == "cli" for e in _events(run_dir, routine))
