"""The engine loop (module 6B): drives runs through their workflows.

The engine is the only writer of run and task state. It takes a run's lock, starts tasks through the injected
WorkerAdapter in waves up to `concurrency`, checkpoints each task worktree, joins the task branches, runs the stage's
gates, and routes the outcome. It never calls an LLM. The tracker and pull requests are injected, so tests use fakes.

A pass (`tick`) does the ready work of one run. `run` repeats passes until every run is done, failed, aborted, blocked
or waiting on a person, then releases the locks and returns.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import threading
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from . import (decisions, delivery, gates, gitops, housekeeping, loadcfg, notes, notify, plugins, rework, shims,
               skills, state, summary, toolchains, triage)
from . import slots as machine_slots
from . import leftover
from . import usage as usage_mod
from . import workflow as wf_mod
from .tracks import tick_track_on_pass
from .adapters.worker.base import AttemptResult, HarnessConfig, TaskContext, WorkerAdapter
from .adapters.worker.command import CHECK_FAILED as SCRIPT_CHECK_FAILED, CommandAdapter, classify_exit
from .atomic import write_json_atomic
from .clock import SystemClock
from .config import Config
from .errors import FactoryError
from .lock import Lock
from .types import (AttentionItem, Clock, Event, GateContext, GateResult, GateSpec, HelperPolicy, McpServer, Request, Run, RunSpec, RunStatus, Stage,
                    StageState, TaskBranch, TaskSpec, TaskState, UsageRecord, Workflow)
from .workflow import expand_helpers

TRIAGE = "_triage"
LANGUAGES = "languages"  # the `tasks_from` source that builds a verify stage's test tasks from the run's changed files
LANGUAGES_FILE = "languages.json"  # the frozen list of those tasks, in the run folder (module 17A, verify wiring)
TRACKS = "tracks"  # the `tasks_from` source that builds one task per track of the approved tasks.md (E8, feature-openspec 5A)
TRACKS_FILE = "tracks.json"  # the frozen track list, in the run folder: the approved plan must not change under a running stage
NO_TEST_RESULTS = "no-test-results"  # the skip name of the T1 block, which is not a gate in the workflow
POLL_SECONDS = 0.05  # how often the main thread looks at running workers; a restart waits for the next checkpoint
# Run statuses that end a run, and those where the engine waits for a person or for infrastructure.
ENDED: frozenset[str] = frozenset({"done", "failed", "aborted"})
PARKED: frozenset[str] = frozenset({"awaiting_approval", "blocked", "retrying"})
# The delivery operations a retrying run can wait on (module 8: the name is the first words of infra_wait.last_error).
DELIVER, REVIEWERS = "deliver", "request reviewers"
CHECK_FAILED = "gate.exit_code"  # a `cmd` task's non-zero exit: a check failure (D2), the code cmd_gate_result gives it
FEEDBACK = "feedback write"  # a rework's feedback record could not be written to disk (module 8, "Errors")
# The same write for a red-CI rework: its route came from reading the pull request, so the next pass reads it again.
FEEDBACK_CI = "feedback write (red CI)"
FEEDBACK_OPERATIONS = frozenset({FEEDBACK, FEEDBACK_CI})  # the waits a saved route in pending-route.json belongs to
HOOK_DONE, HOOK_FAILED = "hook_done", "hook_failed"
HOOK_RECORDS = frozenset({HOOK_DONE, HOOK_FAILED})  # the record of each plugin hook run; no hook runs on one
HOOK_TIMEOUT_MINUTES = 10
# A blocked file's answer is logged when its routine starts and when it ends (module 11), so an engine that dies between the
# routine and its end record leaves a start the next engine can close.
ANSWER_STARTED, ANSWER_APPLIED, ANSWER_REFUSED = "blocked_answer_started", "blocked_answer_applied", "blocked_answer_refused"
# The event each blocked answer's routine logs before its one run.json write: its presence after a start proves it ran.
ROUTINE_EVENTS = {"retry": "run_retried", "goto": "run_routed", "skip": "gate_skipped", "abort": "run_aborted"}
ANSWER_ENDS = frozenset({ANSWER_APPLIED, ANSWER_REFUSED})


def _routes_checks(stage: Stage | None) -> bool:
    """A stage whose command task's exit is a check (D2): one with `on_fail`, or one that does not block (#475)."""
    return stage is not None and (stage.on_fail is not None or not stage.blocking)


def _last_blocking_stage(wf: Workflow) -> Stage:
    """The stage whose on_fail edge takes red CI and a failed pre-push hook (module 8). A `blocking: false` plugin stage
    has no on_fail, so one inserted after the last stage does not take that routing from it (#475)."""
    return next((s for s in reversed(wf.stages) if s.blocking), wf.stages[-1])


def _gates_for(gate_specs: list[GateSpec], task: TaskSpec) -> list[GateSpec]:
    """The gates as they run for one task: a `helpers-ledger` gate carries that task's helper policy in its args, which
    the workflow file leaves empty because one stage gate covers several tasks with different policies (#455)."""
    policy = {"mode": task.helpers.mode, "max": task.helpers.max}
    return [dataclasses.replace(g, args={**g.args, **policy}) if g.check == "helpers-ledger" else g for g in gate_specs]


def _combined_checks(failures: list[tuple[str, GateResult]]) -> GateResult:
    """Several failed `cmd` tasks of one stage (D2) as one check failure, for one feedback record: every failed test and
    changed file, each task's output tail under its task id, and the first task's exit code (the record has one)."""
    details = [check.details or {} for _, check in failures]
    return GateResult(
        passed=False, gate="; ".join(dict.fromkeys(check.gate for _, check in failures)), code=CHECK_FAILED,
        output_tail="\n".join(f"{t}:\n{check.output_tail}" for t, check in failures),
        details={"exit_code": details[0].get("exit_code"),
                 "failed_tests": [n for d in details for n in d.get("failed_tests", [])],
                 "changed_files": list(dict.fromkeys(f for d in details for f in d.get("changed_files", [])))})


@dataclass
class TickResult:
    started: list[str] = field(default_factory=list)
    finished: list[str] = field(default_factory=list)
    gates: list[GateResult] = field(default_factory=list)
    routed_to: str | None = None
    attention: AttentionItem | None = None


@dataclass
class EngineResult:
    runs: dict[str, RunStatus]
    exit_code: int


@dataclass
class _Running:
    """One worker the engine is supervising: its task, its handle, the thread waiting on it, and its result. `slots` are
    the machine slots it holds (module 3, max_workers). Only the engine's main thread takes or gives back slots, and it
    does so after the thread has ended, so a restart keeps them and no slot is released while its worker still runs."""

    spec: TaskSpec
    harness: str
    handle: object
    ts: TaskState
    slots: list[int] = field(default_factory=list)
    thread: threading.Thread = field(default=None)  # type: ignore[assignment]
    outcome: AttemptResult | None = None
    restart_for_note: bool = False


def _spec_to_doc(spec: TaskSpec) -> dict:
    """A TaskSpec as JSON, every field, so a frozen task list (languages.json, tracks.json) rebuilds the same spec
    (issue #350: a track lost its skill, model, when and gate in the round trip)."""
    return dataclasses.asdict(spec)


def _spec_from_doc(doc: dict) -> TaskSpec:
    """The TaskSpec `_spec_to_doc` wrote. A key an older engine did not write reads as its default."""
    h, r = doc["helpers"], doc.get("run")
    return TaskSpec(id=doc["id"], skill=doc.get("skill"), cmd=doc["cmd"], run=RunSpec(**r) if r else None, scope=doc["scope"],
                    deny=doc["deny"], needs=doc["needs"],
                    helpers=HelperPolicy(h["mode"], h["max"], h["split_hints"], h["timeout_minutes"]),
                    out=doc["out"], timeout_minutes=doc["timeout_minutes"], retries=doc["retries"], model=doc.get("model"),
                    when=doc.get("when"), max_interruptions=doc["max_interruptions"],
                    network_domains=list(doc.get("network_domains") or []),
                    network_mach=list(doc.get("network_mach") or []),
                    network_local_binding=bool(doc.get("network_local_binding", False)),
                    gate=[GateSpec(**g) for g in doc.get("gate") or []])


FROZEN_LISTS = {TRACKS: TRACKS_FILE, LANGUAGES: LANGUAGES_FILE}  # the task lists a stage freezes, by its tasks_from


class Engine:
    """One engine process. It holds a run's lock while it drives the run, and releases it when the run waits or ends."""

    def __init__(self, repo: Path, cfg: Config, *, workers: dict[str, WorkerAdapter], tracker, prs,
                 command: WorkerAdapter | None = None, clock: Clock = SystemClock(), owner: str | None = None):
        self.repo = repo
        self.cfg = cfg
        self.workers = workers
        self.command = command if command is not None else CommandAdapter()
        self.tracker = tracker
        self.prs = prs
        self.clock = clock
        self.owner = owner or "engine"
        self.home = state.factory_home()
        self.key = state.repo_key(repo, cfg)

    # ---- public --------------------------------------------------------------------------------------------------

    def run(self, run_ids: list[str] | None = None, *, poll_seconds: int = 5) -> EngineResult:
        """Drive the runs at the same time, one thread each, until each is done, failed, aborted, blocked or awaiting a
        human. Each run holds its own lock. A run that raises does not stop the others: they all end, then the first
        error (in the order the runs were named) is raised."""
        targets = list(dict.fromkeys(run_ids or [r.run_id for r in state.list_runs(self.home, key=self.key)]))
        found: dict[str, RunStatus] = {}
        errors: dict[str, BaseException] = {}

        def drive(rid: str) -> None:
            try:
                found[rid] = self._drive(rid)
            except BaseException as e:  # noqa: BLE001  re-raised below, once every run has ended
                errors[rid] = e

        threads = [threading.Thread(target=drive, args=(rid,), name=f"run-{rid}", daemon=True) for rid in targets]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        for rid in targets:
            if rid in errors:
                raise errors[rid]
        statuses = {rid: found[rid] for rid in targets}
        values = set(statuses.values())
        code = 4 if "blocked" in values else 3 if "awaiting_approval" in values else 1 if "failed" in values else 0
        return EngineResult(runs=statuses, exit_code=code)

    def tick(self, run_id: str) -> TickResult:
        """One pass over a run. Takes the run's lock for the pass and releases it before returning."""
        run_dir = self._run_dir(run_id)
        lock = state.acquire_lock(run_dir, self.owner)
        try:
            self._close_applied_answer(run_dir)
            return self._pass(run_dir, lock)
        finally:
            state.release(lock)

    def resume(self, run_id: str) -> None:
        """Continue a run whose lock is free (module 6B recovery). A live lock always refuses (decision
        `resume-has-no-force`).

        Open attempts are closed as interrupted, each interrupted task's worktree goes back to its last checkpoint, and
        the diff that was discarded is saved as `discarded-<n>.patch`."""
        run_dir = self._run_dir(run_id)
        if state.lock_status(run_dir) == "live":
            raise FactoryError("state.locked", f"run {run_id} is held by a live engine",
                               hint="wait for that engine, or stop it, then resume")
        lock = state.acquire_lock(run_dir, self.owner)
        try:
            if usage_mod.has_open_attempt(run_dir):  # recovery is for a killed attempt only; _drive does the rest
                self._recover(run_dir, lock)
        finally:
            state.release(lock)
        self._drive(run_id)

    def stop(self, run_id: str, *, reason: str) -> None:
        """Abort a run, close its open attempts and record why. A run that has ended is left alone."""
        with self._held(run_id) as (run_dir, lock), self._superseding_open_answer(run_dir):
            self._abort(run_dir, lock, reason)

    def _abort(self, run_dir: Path, lock: Lock, reason: str) -> None:
        run = state.read_run(run_dir)
        if run.status in ENDED:
            return
        usage_mod.close_open_attempts(run_dir)
        run.status, run.attention = "aborted", None
        self._log_once_per_block(run_dir, "run_aborted", reason=reason)
        state.write_run(run_dir, run, lock=lock)

    @contextmanager
    def _held(self, run_id: str):
        """The run's directory and lock for one action, taken here and released at the end."""
        run_dir = self._run_dir(run_id)
        lock = state.acquire_lock(run_dir, self.owner)
        try:
            yield run_dir, lock
        finally:
            state.release(lock)

    # ---- blocked-run actions (module 8, driven by module 16) -------------------------------------------------------

    def retry(self, run_id: str, *, stage: str | None = None, note: str | None = None, by: str = "cli") -> None:
        """Run a blocked stage once more. The note, if any, is queued on that stage's tasks and reaches the worker as
        feedback. Loop counters stay as they are: a retry is one more attempt, not another loop."""
        with self._held(run_id) as (run_dir, lock), self._superseding_open_answer(run_dir):
            self._retry(run_dir, lock, stage, note, by)

    def _retry(self, run_dir: Path, lock: Lock, stage: str | None, note: str | None, by: str) -> None:
        run, wf = self._blocked(run_dir)
        target = self._stage_of(wf, stage or run.stage)
        for spec in self._specs(target, run_dir, run):
            if (run_dir / "tasks" / spec.id / "task.json").is_file() and state.read_task(run_dir, spec.id).status == "failed":
                # A failed task starts again with a fresh state and from the run branch. Its old worktree and branch go
                # first, so a retry cut off between the two still finds the task failed and deletes them.
                if wf.name != TRIAGE:
                    gitops.delete_chained_branches(self.repo, self.run_id_of(run_dir), {spec.id: list(spec.needs)})
                (run_dir / "tasks" / spec.id / "task.json").unlink()
            if note and note.strip():
                self._task_state(run_dir, lock, target, spec)  # a fresh pending task can take the note
                # A retry cut off before it unblocked runs again: the note it already queued is not queued twice.
                if all(n.text != note.strip() for n in notes.pending_notes(run_dir, spec.id)):
                    notes.queue_note(run_dir, spec.id, note.strip(), by=by)
        self._log_once_per_block(run_dir, "run_retried", stage=target.id, by=by, note=bool(note and note.strip()))
        self._unblock(run, run_dir, lock, target.id)

    def goto(self, run_id: str, stage: str, *, by: str = "cli") -> None:
        """Send a blocked run to any earlier stage. That stage and every later one start again, with no loop limit,
        because a person chose the route."""
        with self._held(run_id) as (run_dir, lock), self._superseding_open_answer(run_dir):
            self._goto(run_dir, lock, stage, by)

    def _goto(self, run_dir: Path, lock: Lock, stage: str, by: str) -> None:
        run, wf = self._blocked(run_dir)
        target = self._stage_of(wf, stage)
        order = [s.id for s in wf.stages]
        if run.stage in order and order.index(target.id) > order.index(run.stage):
            raise FactoryError("config.invalid", f"{target.id!r} is after the blocked stage {run.stage!r}",
                               hint="goto sends a run back to this stage or an earlier one")
        reset = rework._reset_from(run, wf, target.id)
        self._reset_tasks(run, run_dir, wf, reset)
        self._log_once_per_block(run_dir, "run_routed", to_stage=target.id, reset=reset, by=by)
        self._unblock(run, run_dir, lock, target.id)

    def skip(self, run_id: str, gate: str, *, reason: str, by: str = "cli") -> None:
        """Pass a gate the workflow marks `skippable: true`, or the T1 block by its name `no-test-results`. The skip is
        logged with its reason, and the stage is marked skipped, which stops auto-merge (module 13). A gate that is not
        marked refuses, and so does `no-test-results` when the run is blocked for another reason."""
        if not reason or not reason.strip():
            raise FactoryError("config.invalid", "a skip needs a reason", hint='pass --reason "why this gate is passed"')
        with self._held(run_id) as (run_dir, lock), self._superseding_open_answer(run_dir):
            self._skip(run_dir, lock, gate, reason, by)

    def _skip(self, run_dir: Path, lock: Lock, gate: str, reason: str, by: str) -> None:
        run, wf = self._blocked(run_dir)
        stage = self._stage_of(wf, run.stage)
        spec = next((g for g in stage.gate if gates.gate_name(g) == gate), None)
        if gate == NO_TEST_RESULTS:
            blocks = [ev for ev in state.read_events(run_dir) if ev.type == "run_blocked"]
            if not blocks or blocks[-1].data.get("code") != "gate.no_test_results":
                raise FactoryError("config.invalid", f"run {run_dir.name} is not blocked by no test results",
                                   hint="`no-test-results` skips only that block; see factory status for this one")
        elif spec is None:
            names = ", ".join(gates.gate_name(g) for g in stage.gate) or "none"
            raise FactoryError("config.invalid", f"stage {stage.id!r} has no gate named {gate!r} (gates: {names})",
                               hint="copy the gate name from the blocked card or from a gate_failed event")
        elif not spec.skippable:
            raise FactoryError("config.invalid", f"gate {gate!r} is not marked skippable",
                               hint="add `skippable: true` to the gate in the workflow file")
        self._log_once_per_block(run_dir, "gate_skipped", stage=stage.id, gate=gate, reason=reason.strip(), by=by)
        self._set_stage(run, stage.id, "skipped").ended = self.clock.now().isoformat()
        self._unblock(run, run_dir, lock, self._next_stage_id(wf, stage.id))

    @staticmethod
    def _log_once_per_block(run_dir: Path, event: str, **data) -> None:
        """Log a blocked-run routine's event before its one run.json write, unless the same event is logged since the
        run's last `run_blocked`. A routine cut off before that write runs again on the next pass and logs nothing more;
        one cut off after it has its event already (module 11, "A blocked run's answer")."""
        seen = False
        for e in state.read_events(run_dir):
            if e.type == "run_blocked":
                seen = False
            elif e.type == event and e.data == data:
                seen = True
        if not seen:
            state.append_event(run_dir, event, **data)

    def _blocked(self, run_dir: Path):
        """Load a blocked run and its workflow. The caller holds the run's lock. Refuses a run that is not blocked."""
        run = state.read_run(run_dir)
        if run.status != "blocked":
            raise FactoryError("config.invalid", f"run {run_dir.name} is not blocked (it is {run.status})",
                               hint="retry, goto and skip apply to a blocked run")
        if run.workflow is None:
            raise FactoryError("config.invalid", f"run {run_dir.name} is blocked before a workflow was chosen",
                               hint="set the request type and retry from triage")
        return run, self._load(run.workflow, run)

    def tick_answered_blocked(self, run_id: str) -> None:
        with self._held(run_id) as (run_dir, lock):
            self._close_applied_answer(run_dir)
            self._answered_blocked(run_dir, lock)

    def _answered_blocked(self, run_dir: Path, lock: Lock) -> bool:
        """The routing step for a blocked run, called with the lock already held (`tick`, `_drive`). An answered blocked
        file calls the routine the command line uses: retry (the notes go to the stage as feedback), goto (`D1.target`),
        skip (`D1.gate`, the notes as the reason) or abort (the notes as the reason). Each answer is applied once, by
        the hash of the file. A routine that refuses (an unknown stage, a gate that is not skippable) logs
        `blocked_answer_refused` and reopens the file for a new answer, so a pass never raises and never reads the same
        answer twice. True when the run moved."""
        run = state.read_run(run_dir)
        if run.status != "blocked" or run.stage is None:
            return False
        visit = decisions.latest_visit(run, run.stage)
        path = decisions.decision_path(run_dir, run.stage, visit)
        doc = decisions.try_read(path)
        if doc is None:
            if path.is_file():  # a file that does not validate is logged as decision_rejected, and the run stays blocked
                decisions.evaluate(run_dir, run.stage, visit)
            return False
        if decisions.kind_of(doc["packet"]) != "blocked":
            return False
        content = hashlib.sha256(path.read_bytes()).hexdigest()
        if any(e.data.get("content") == content for e in state.read_events(run_dir) if e.type in ANSWER_ENDS):
            return False
        out = decisions.evaluate(run_dir, run.stage, visit)
        if out.status not in ("approved", "reject"):
            return False
        pick, by, text = out.choices["D1"], doc["decision"]["by"] or "file", out.notes.strip()
        started = self._open_answer(run_dir)
        if started is None or started.data.get("content") != content:  # a routine cut off before it unblocked runs again
            state.append_event(run_dir, ANSWER_STARTED, stage=run.stage, visit=visit, content=content, answer=pick, by=by)
        try:
            if pick == "retry":
                self._retry(run_dir, lock, None, text or None, by)
            elif pick == "goto":
                self._goto(run_dir, lock, out.choices["D1.target"], by)
            elif pick == "skip":
                self._skip(run_dir, lock, out.choices["D1.gate"], text or f"skipped by {by} in the decision file", by)
            else:
                self._abort(run_dir, lock, text or f"aborted by {by} in the decision file")
        except FactoryError as e:
            state.append_event(run_dir, ANSWER_REFUSED, stage=run.stage, visit=visit, content=content,
                               answer=pick, code=e.code, reason=e.message)
            decisions.reopen(run_dir, run.stage, visit, by="engine")
            return False
        state.append_event(run_dir, ANSWER_APPLIED, stage=run.stage, visit=visit, content=content, answer=pick, by=by)
        return True

    @staticmethod
    def _open_answer(run_dir: Path) -> Event | None:
        """The last `blocked_answer_started` record that no applied or refused record for the same file closes."""
        found = None
        for e in state.read_events(run_dir):
            if e.type == ANSWER_STARTED:
                found = e
            elif e.type in ANSWER_ENDS and found is not None and e.data.get("content") == found.data.get("content"):
                found = None
        return found

    def _close_applied_answer(self, run_dir: Path) -> None:
        """An engine that died after a blocked answer's routine and before its `blocked_answer_applied` record left a start
        with no end. Each routine unblocks the run in its one run.json write, so a run that is no longer blocked had its
        answer applied, but only if the routine's own event follows the start: a run unblocked by a command-line action
        while the start was open never ran this answer, so its start closes as refused. A run still blocked is left to
        `_answered_blocked`, which runs the routine again under the same start. The caller holds the run's lock."""
        started = self._open_answer(run_dir)
        if started is None or state.read_run(run_dir).status == "blocked":
            return
        routine = ROUTINE_EVENTS.get(started.data.get("answer"))
        ran = any(e.seq > started.seq and e.type == routine for e in state.read_events(run_dir))
        if ran:
            state.append_event(run_dir, ANSWER_APPLIED, **started.data)
        else:  # the run left `blocked` some other way (a command-line action) before this answer's routine ran
            state.append_event(run_dir, ANSWER_REFUSED, **started.data,
                               reason="the run was no longer blocked when the answer's routine was due to run")

    @contextmanager
    def _superseding_open_answer(self, run_dir: Path):
        """A command-line action replaces a file answer that a crash left open. An answer whose routine already ran is
        closed as applied first. One that never ran closes as refused before the command logs its own event, so a
        routine event that follows an open start is always the file's own. A command that refuses or fails reopens the
        file, so the question is not left without an answer to give. The caller holds the run's lock."""
        self._close_applied_answer(run_dir)
        started = self._open_answer(run_dir)
        if started is not None:
            state.append_event(run_dir, ANSWER_REFUSED, **started.data,
                               reason="a command-line action was given before the file's answer ran")
        try:
            yield
        except BaseException:  # a refusal, or a file error part way: the file can be answered again
            if started is not None:
                decisions.reopen(run_dir, started.data["stage"], started.data["visit"], by="engine")
            raise

    @staticmethod
    def _stage_of(wf: Workflow, stage_id: str | None) -> Stage:
        found = next((s for s in wf.stages if s.id == stage_id), None)
        if found is None:
            raise FactoryError("config.invalid", f"{stage_id!r} is not a stage of {wf.name}",
                               hint="stages: " + ", ".join(s.id for s in wf.stages))
        return found

    @staticmethod
    def _next_stage_id(wf: Workflow, stage_id: str) -> str | None:
        order = [s.id for s in wf.stages]
        i = order.index(stage_id) + 1
        return order[i] if i < len(order) else None

    def _unblock(self, run: Run, run_dir: Path, lock: Lock, stage_id: str | None) -> None:
        run.status, run.attention, run.stage = "running", None, stage_id
        run.infra_wait = None  # a person's retry is a fresh attempt, so an earlier outage's wait does not carry over
        state.write_run(run_dir, run, lock=lock)

    # ---- the loop ------------------------------------------------------------------------------------------------

    def _drive(self, run_id: str) -> RunStatus:
        """Pass after pass until the run ends or parks. The lock is held across the passes and released at the end."""
        run_dir = self._run_dir(run_id)
        lock = state.acquire_lock(run_dir, self.owner)
        worked = False  # this engine ran a pass that could have pushed, so a pull request read now may be stale
        try:
            # An engine that died left an attempt `started`: recover it before the passes (module 6, the tick's RESUME).
            if usage_mod.has_open_attempt(run_dir):
                self._recover(run_dir, lock)
            self._close_applied_answer(run_dir)
            for _ in range(10_000):  # a bound, so a routing bug cannot spin forever
                run = state.read_run(run_dir)
                if run.status == "retrying":  # a tick's engine repeats the waited-on operation (module 6, tick table)
                    pending = rework.read_pending_route(run_dir) if self._waiting_on(run) in FEEDBACK_OPERATIONS else None
                    if pending is not None:
                        # A saved route: write its record and apply it, with no check run again (module 8, "Errors").
                        self._resume_route(run, run_dir, lock, pending)
                        if state.read_run(run_dir).status == "retrying":
                            return "retrying"  # the write failed again: the next tick repeats it
                        continue
                    # Another operation's wait (delivery, reviewers) never applies a route saved for a feedback write.
                    rework.clear_pending_route(run_dir, lock=lock)
                    # A red-CI rework whose feedback write failed is repeated at the merge review: the route came from
                    # reading the pull request, so the next pass reads it again, and _finish would not read CI at all.
                    back_to_review = self._waiting_on(run) == FEEDBACK_CI
                    run.status = "awaiting_approval" if back_to_review else "running"
                    state.write_run(run_dir, run, lock=lock)
                    run = state.read_run(run_dir)
                if run.status in ENDED or run.status in PARKED:
                    if run.status == "blocked":
                        if self._answered_blocked(run_dir, lock):  # the file's answer moved it: read the run again
                            continue
                        return "blocked"
                    if run.status != "awaiting_approval":
                        return run.status
                    if worked and delivery.at_merge_review(run):
                        return "awaiting_approval"  # the next tick reads the pull request after GitHub has seen the push
                    self._pass(run_dir, lock)  # an answered stop moves on; an unanswered one stays parked
                    after = state.read_run(run_dir).status
                    if after in ("awaiting_approval", "retrying"):
                        return after
                    continue
                self._pass(run_dir, lock)
                run = state.read_run(run_dir)
                if run.status == "retrying":
                    return "retrying"  # the pass tried three times and failed: the next tick tries again
                if run.infra_wait is not None and run.status != "blocked":
                    # The pass got through without waiting again, so an earlier wait is over: clear it, as a recovery does.
                    operation = self._waiting_on(run)
                    rework.infra_recovered(run)
                    state.write_run(run_dir, run, lock=lock)
                    state.append_event(run_dir, "infra_recovered", operation=operation)
                worked = True
            raise FactoryError("config.invalid", f"run {run_id} made no progress in 10000 passes",
                               hint="a routing loop is not reaching a stop; check the workflow's on_fail edges")
        finally:
            state.release(lock)

    def _pass(self, run_dir: Path, lock: Lock) -> TickResult:
        result = self._pass_once(run_dir, lock)
        self._tell_source(run_dir)
        self._run_hooks(run_dir)
        return result

    # ---- plugin hooks ----------------------------------------------------------------------------------------------

    def _run_hooks(self, run_dir: Path) -> None:
        """Each hook of each plugin on for the run's workflow runs once for each event its `on` names, after the event
        (module 5). A `hook_done` or `hook_failed` event records the run, so a later pass skips it. A hook only adds
        those events: it never writes run.json or task.json, and a failure never stops or changes the run."""
        run = state.read_run(run_dir)
        if run.workflow is None or run.workflow == TRIAGE:
            return
        events = state.read_events(run_dir)
        ran = {(e.data.get("plugin"), e.data.get("hook"), e.data.get("event_seq"))
               for e in events if e.type in HOOK_RECORDS}
        for entry in plugins.applied_to(self.repo, self.cfg, run.workflow):
            for index, hook in enumerate(entry["manifest"].get("hooks") or []):
                for event in events:
                    if (event.type in hook["on"] and event.type not in HOOK_RECORDS
                            and (entry["name"], index, event.seq) not in ran):
                        self._run_hook(run, run_dir, entry["name"], index, hook, event)

    def _run_hook(self, run: Run, run_dir: Path, plugin: str, index: int, hook: dict, event: Event) -> None:
        """One hook run under srt through the command adapter, with the event as JSON on stdin. Its own folder is both its
        worktree and its task folder, so srt lets it write nowhere the run reads: a hook cannot change the run. It is
        killed at `hook_timeout_minutes`. Anything short of exit 0 is a `hook_failed` event."""
        hook_id = f"hook-{plugin}-{index}"
        folder = run_dir / "hooks" / f"{event.seq}-{hook_id}"
        task_dir = folder / "work"
        record = {"plugin": plugin, "hook": index, "event_seq": event.seq, "on": event.type}
        try:
            task_dir.mkdir(parents=True, exist_ok=True)
            # Built inside the try: the schema lets a hook's `run` name neither script nor python, and that is the hook's
            # failure, not the run's.
            run_spec = RunSpec(script=hook["run"].get("script"), python=hook["run"].get("python"),
                               args=list(hook["run"].get("args") or []))
            ctx = TaskContext(
                run_id=run.run_id, task_id=hook_id, stage=run.stage or "", attempt=1, skill=None, request=run.request,
                worktree=task_dir, task_dir=task_dir, scope=[], deny=[],
                helpers=HelperPolicy("off", 0, [], None), feedback=[], notes=[], progress=None, output_schema=None,
                model=None, mcp=[], practices=[], run=run_spec, plugin_dir=plugins.plugin_dir(self.repo, plugin),
                stdin=json.dumps(dataclasses.asdict(event)))
            timeout_s = int(self._hook_timeout_minutes() * 60)  # read first: a bad value starts no process
            handle = self.command.start(ctx, HarnessConfig(self.command.name, None, [], {}), folder / "hook.log")
            outcome = self.command.wait(handle, timeout_s)
        except FactoryError as e:  # srt missing, a bad timeout, a bad `run`, a script not in the plugin
            state.append_event(run_dir, HOOK_FAILED, **record, reason=e.message, exit_code=None)
            return
        except OSError as e:  # a full disk or a permission error while its folder is made or it starts: the hook's failure
            state.append_event(run_dir, HOOK_FAILED, **record, reason=str(e), exit_code=None)
            return
        if outcome.exit == "ok":
            state.append_event(run_dir, HOOK_DONE, **record)
        else:
            state.append_event(run_dir, HOOK_FAILED, **record, reason=outcome.exit, exit_code=outcome.exit_code)

    def _hook_timeout_minutes(self) -> float:
        """`hook_timeout_minutes` from the machine file, 10 when it is unset. The machine file has no schema, so the
        value is checked here, where it is read (module 3)."""
        value = (self.cfg.machine or {}).get("hook_timeout_minutes", HOOK_TIMEOUT_MINUTES)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise FactoryError("config.invalid", f"hook_timeout_minutes is {value!r}; it must be a number above 0",
                               hint="set hook_timeout_minutes: 10 in the machine file, or remove it for the default")
        return float(value)

    def _tell_source(self, run_dir: Path) -> None:
        """Tell a GitHub issue where its run is now (module 4, module 11). A stop or a block goes through `notify`,
        which also sends the desktop and webhook channels; running, done and failed move the label. What was last
        told is the `source_told` event, so a poll that finds nothing new says nothing. Never raises."""
        run = state.read_run(run_dir)
        if self.tracker is None or run.request.source.type != "github":
            return
        item = run.attention
        stop = run.status in ("awaiting_approval", "blocked") and item is not None
        label = {"running": "factory:running", "done": "factory:done", "failed": "factory:failed"}.get(run.status)
        if stop:
            key = f"{item.kind}:{item.stage}:{item.since}"
        elif label is not None and (run.status != "done" or run.pr is not None):  # a comment sink set done itself
            key = label
        else:
            return
        told = [e.data.get("key") for e in state.read_events(run_dir) if e.type == "source_told"]
        if told and told[-1] == key:
            return
        if stop:
            if "tracker" not in notify.notify(item, self.cfg, self.tracker).failed:
                state.append_event(run_dir, "source_told", key=key)  # a failed tell writes none, so the next pass tries again
            return
        body = f"Run `{run.run_id}` is {run.status}." + (f" Pull request: {run.pr.url}" if run.pr else "")
        try:
            self.tracker.set_status(run.request.source.ref, label, comment=body if run.status != "running" else None)
        except Exception as e:  # noqa: BLE001  a tracker outage must not stop the run
            state.append_event(run_dir, "source_tell_failed", status=label, error=str(e))
        else:
            state.append_event(run_dir, "source_told", key=key)

    def _pass_once(self, run_dir: Path, lock: Lock) -> TickResult:
        run = state.read_run(run_dir)
        result = TickResult()
        if run.status == "awaiting_approval":
            return self._answered_stop(run, run_dir, lock, result)
        if run.status == "blocked":
            self._answered_blocked(run_dir, lock)  # an answer in the decision file moves it; the next pass does the work
            return result
        if run.status in ENDED or run.status in PARKED:
            return result
        if run.workflow is None:
            return self._triage(run, run_dir, lock, result)
        wf = self._load(run.workflow, run)
        stage = self._current_stage(run, wf)
        if stage is None:
            return self._finish(run, run_dir, lock, result)
        if not self._stage_ready(run, stage):
            return result
        return self._run_stage(run, run_dir, lock, wf, stage, result)

    def _answered_stop(self, run: Run, run_dir: Path, lock: Lock, result: TickResult) -> TickResult:
        """A run waiting on a person. An answer already in the decision file moves it on (module 6, lifecycle step 4):
        a triage answer continues the triage stage, an approval answer goes through the stage's human stop. An
        unanswered stop stays parked, and nothing is written. A run waiting on its pull request is read from GitHub."""
        if delivery.at_merge_review(run):
            return self._merge_review(run, run_dir, lock, result)
        stage_id = next((s.id for s in run.stages if s.status == "awaiting_approval"), run.stage)
        visit = decisions.latest_visit(run, stage_id)
        # A file that does not validate, or whose packet was edited, is no answer: evaluate logs it, the run stays parked.
        if decisions.evaluate(run_dir, stage_id, visit).status in ("pending", "rejected"):
            return result
        run.status = "running"
        self._set_stage(run, stage_id, "running")
        run.attention = None
        state.write_run(run_dir, run, lock=lock)
        if stage_id == "triage":
            return self._triage(run, run_dir, lock, result)
        wf = self._load(run.workflow, run)
        stage = next(s for s in wf.stages if s.id == stage_id)
        return self._human_stop(run, run_dir, lock, wf, stage, result)

    # ---- triage ----------------------------------------------------------------------------------------------------

    def _triage(self, run: Run, run_dir: Path, lock: Lock, result: TickResult) -> TickResult:
        """Run `_triage`. Its gate must name a type and a workflow; then the chosen workflow's stages are appended."""
        wf = self._load(TRIAGE)
        stage = wf.stages[0]
        self._stage_running(run, run_dir, lock, stage.id)
        self._execute_tasks(run, run_dir, lock, wf, stage, result)
        if not self._stage_finished(run, run_dir, stage):
            return self._after_tasks(run, run_dir, lock, wf, stage, result)
        artifact = self._triage_artifact(run_dir, run.request)
        self._apply_triage_answer(run, run_dir, artifact)
        ctx = GateContext(run=run, stage=stage.id, task_id=None, worktree=run.worktree, task_dir=artifact.parent,
                          artifact=artifact, task_base=None, scope=[], deny=[], cfg=self.cfg)
        results = gates.run_gates(stage.gate, ctx)
        gates.record_gates(run_dir, results, stage=stage.id, task_id=None)
        result.gates.extend(results)
        if any(not g.passed for g in results):
            return self._triage_stop(run, run_dir, lock, result)
        doc = json.loads(artifact.read_text())
        run.workflow = doc["workflow"]
        run.request = Request(**{**vars(run.request), "type": doc["type"], "type_source": doc["type_source"]})
        self._create_run_worktree(run, run_dir, self._load(run.workflow, run))
        self._set_stage(run, stage.id, "done").ended = self.clock.now().isoformat()
        state.append_event(run_dir, "stage_done", stage=stage.id, workflow=run.workflow)
        state.write_run(run_dir, run, lock=lock)
        result.finished.append(stage.id)
        return result

    def _apply_triage_answer(self, run: Run, run_dir: Path, artifact: Path) -> None:
        """A person chose the workflow at the triage stop: write the choice into triage.json, so the type-resolved gate
        passes on it and the file records who decided. The answer is a workflow id from the packet's options."""
        visit = decisions.latest_visit(run, "triage")
        if not decisions.decision_path(run_dir, "triage", visit).is_file():
            return
        outcome = decisions.evaluate(run_dir, "triage", visit)
        picked = outcome.choices.get("D1") if outcome.status == "approved" else None
        if picked is None:
            return
        rtype = triage.type_for_workflow(picked)
        if rtype is None:
            return
        doc = json.loads(artifact.read_text()) if artifact.is_file() else {"schema_version": 1}
        doc.update(type=rtype, workflow=picked, confidence=1.0, type_source="explicit")
        artifact.write_text(json.dumps(doc, indent=2))
        state.append_event(run_dir, "triage_answered", workflow=picked)

    def _triage_artifact(self, run_dir: Path, request: Request) -> Path:
        """The triage.json the gate reads: the `classify` task's when it ran and gave an answer the engine can trust,
        else the rules'. Classify runs only when the rules' confidence was low, so its file is the later answer (#509).

        The model writes that file, so the engine takes only its type (`triage.trusted_classify_answer`), derives the
        workflow and records `type_source: llm`, so a model cannot claim a rule's provenance and pass
        `auto.type_source`. An answer it refuses leaves the rules' unresolved file, whose gate fails, so a person picks
        the workflow at the triage stop. The stage has finished, so every triage task is done here."""
        path = run_dir / "tasks" / "classify" / "work" / "triage.json"
        doc = triage.trusted_classify_answer(path, request, self._loads)
        if doc is None:
            return self._rules_artifact(run_dir)
        path.write_text(json.dumps(doc, indent=2))
        return path

    @staticmethod
    def _rules_artifact(run_dir: Path) -> Path:
        return run_dir / "tasks" / "rules" / "work" / "triage.json"

    def _triage_stop(self, run: Run, run_dir: Path, lock: Lock, result: TickResult) -> TickResult:
        """The rules and classify could not pick a workflow: a person chooses (module 4). The options are only the
        workflows that load. With fewer than two there is nothing to choose between, so the run is blocked."""
        candidates = triage.triage_candidates(run.request, self._loads)
        if len(candidates) < 2:
            names = ", ".join(c[0] for c in candidates) or "none"
            routing = rework.route(run, self._load(TRIAGE), self._load(TRIAGE).stages[0], "human")
            routing.reason = run.attention.summary = (
                f"triage could not pick a workflow and only {len(candidates)} loads ({names}); set the request type")
            run.stage = "triage"
            rework.record_blocked(run_dir, run, routing)
            result.attention = run.attention
            state.write_run(run_dir, run, lock=lock)
            return result
        visit = decisions.latest_visit(run, "triage")
        decisions.request(run_dir, "triage", visit, kind="triage", packet=decisions.triage_packet(candidates))
        run.status, run.stage = "awaiting_approval", "triage"
        self._set_stage(run, "triage", "awaiting_approval")
        result.attention = run.attention = notify.attention_for(run, now=self.clock.now().isoformat())
        state.write_run(run_dir, run, lock=lock)
        return result

    def _loads(self, workflow_id: str) -> bool:
        """Whether a workflow loads (module 5). Module 4 asks through this, because it may not import module 5."""
        try:
            self._load(workflow_id)
            return True
        except FactoryError:
            return False

    def _create_run_worktree(self, run: Run, run_dir: Path, chosen: Workflow) -> None:
        """Triage ended: the chosen workflow's policy.write decides between a branch and a detached worktree (module 4)."""
        base = (self.cfg.repo or {}).get("base_branch", "main")
        detached = not chosen.policy.write
        run.worktree = gitops.create_run_worktree(self.repo, self.cfg, run.run_id, base=base, detached=detached)
        run.branch = None if detached else run.run_id
        run.paths["worktree"] = str(run.worktree)
        gitops.mark_run(run.worktree, run_dir, run.run_id, run.repo_key)
        wanted = [spec.skill for st in chosen.stages for spec in st.tasks if spec.skill]
        refs = [skills.resolve_skill(name, self.repo, self.cfg) for name in dict.fromkeys(wanted)]
        shims.generate_shims(run.worktree, ["claude"], refs)

    # ---- stages ----------------------------------------------------------------------------------------------------

    def _current_stage(self, run: Run, wf: Workflow) -> Stage | None:
        done = {s.id for s in run.stages if s.status in ("done", "skipped")}
        return next((s for s in wf.stages if s.id not in done), None)

    def _stage_ready(self, run: Run, stage: Stage) -> bool:
        done = {s.id for s in run.stages if s.status in ("done", "skipped")}
        return all(n in done for n in stage.needs)

    def _stage_running(self, run: Run, run_dir: Path, lock: Lock, stage_id: str, *, source: str = "workflow") -> None:
        st = self._set_stage(run, stage_id, "running", source=source)
        if st.started is None:
            st.started = self.clock.now().isoformat()
            state.append_event(run_dir, "stage_started", stage=stage_id)
        run.stage, run.status = stage_id, "running"
        state.write_run(run_dir, run, lock=lock)

    def _set_stage(self, run: Run, stage_id: str, status: str, *, source: str | None = None) -> StageState:
        """The stage's state with its new status. `source` (workflow or plugin:<name>, #475) is recorded when given;
        a stage first met here without one is a workflow stage."""
        st = next((s for s in run.stages if s.id == stage_id), None)
        if st is None:
            st = StageState(id=stage_id, visit=1, status="pending", tasks=[], started=None, ended=None)
            run.stages.append(st)
        st.status = status
        if source is not None:
            st.source = source
        return st

    def _run_stage(self, run: Run, run_dir: Path, lock: Lock, wf: Workflow, stage: Stage, result: TickResult) -> TickResult:
        self._stage_running(run, run_dir, lock, stage.id, source=stage.source)
        self._execute_tasks(run, run_dir, lock, wf, stage, result)
        if not self._stage_finished(run, run_dir, stage):
            return self._after_tasks(run, run_dir, lock, wf, stage, result)
        # E1 (feature-openspec section 6): an approval stage with gates joins and gates before the owner is asked. A
        # failed gate routes back as any stage does, so the owner never approves work that breaks a check. An approval
        # stage with no gate keeps its old path: the owner is asked straight away (bug-fix and feature, section 6).
        if stage.approval == "human" and not stage.gate:
            return self._human_stop(run, run_dir, lock, wf, stage, result)
        return self._join_and_gate(run, run_dir, lock, wf, stage, result)

    def _specs(self, stage: Stage, run_dir: Path | None = None, run: Run | None = None) -> list[TaskSpec]:
        if stage.tasks_from == LANGUAGES:
            if run is None or run_dir is None:
                return []  # no run to read the changed files from (the blocked-run actions build an engine with no run)
            return self._language_specs(run, run_dir, stage)
        if stage.tasks_from == TRACKS:
            if run is None or run_dir is None:
                return []
            return self._track_specs(run, run_dir, stage)
        if stage.tasks_from and run_dir is not None:
            return wf_mod.expand_tasks_from(stage, self._tasks_from_artifact(run_dir, stage))
        first = next(iter(self.workers.values()), None)  # the blocked-run actions build an engine with no worker
        native = first.capabilities.subagents if first is not None else False
        out: list[TaskSpec] = []
        for spec in stage.tasks:
            out.extend(expand_helpers(spec, native))
        return out

    def _track_specs(self, run: Run, run_dir: Path, stage: Stage) -> list[TaskSpec]:
        """E8, the engine step: one task per track of the approved tasks.md the request's change names. The list is frozen
        the first time the stage is read, so a later tick reads the same plan (the approved plan must not change under a
        running stage)."""
        path = run_dir / TRACKS_FILE
        if not path.is_file():
            if not run.request.change:
                raise FactoryError("config.invalid", f"stage {stage.id}: tasks_from tracks needs the request to name its change",
                                   hint="add change: <id> to the request, the folder under openspec/changes/")
            plan = run.worktree / "openspec" / "changes" / run.request.change / "tasks.md"
            if not plan.is_file():
                # No approved plan yet: the stage has no tasks yet. The engine asks for a stage's tasks in several places,
                # including while the stage is not ready, so absence is not an error here. An invalid plan is.
                return []
            specs = wf_mod.expand_tracks(self.repo, self.cfg, plan.read_text(encoding="utf-8"))
            write_json_atomic(path, [_spec_to_doc(s) for s in specs])
            return specs
        docs = json.loads(path.read_text())
        if any("skill" not in d for d in docs):
            # Frozen by an older engine, which dropped each track's skill, model, when and gate (#350). Running it would
            # start tracks with no brief; re-reading the plan here would change the list under a running stage.
            raise FactoryError("config.invalid", f"stage {stage.id}: {path} was frozen by an older engine without each "
                               "track's skill, model, when and gate",
                               hint=f"delete {path}; the next tick builds the tracks again from the approved plan")
        return [_spec_from_doc(doc) for doc in docs]

    def _language_specs(self, run: Run, run_dir: Path, stage: Stage) -> list[TaskSpec]:
        """Module 17A, verify wiring: one test task per language the run changed. The list is decided once, when the
        stage first starts (`_freeze_languages`), and read back from the run folder on every later tick, so a worker
        that changes a file between ticks cannot change the stage's tasks."""
        path = run_dir / LANGUAGES_FILE
        if not path.is_file():
            self._freeze_languages(run, run_dir, stage)
        return [_spec_from_doc(doc) for doc in json.loads(path.read_text())]

    def _freeze_languages(self, run: Run, run_dir: Path, stage: Stage) -> None:
        base = (self.cfg.repo or {}).get("base_branch", "main")
        changed = gitops.changed_files(run.worktree, gitops.base_ref(run.worktree, base))
        specs = toolchains.language_tasks(run.worktree, self.cfg, "test", changed)
        uncovered = toolchains.uncovered_files(run.worktree, self.cfg, "test", changed)
        write_json_atomic(run_dir / LANGUAGES_FILE, [_spec_to_doc(s) for s in specs])
        state.append_event(run_dir, "verify_languages", stage=stage.id, tasks=[s.id for s in specs], uncovered=uncovered)

    def _stage_finished(self, run: Run, run_dir: Path, stage: Stage) -> bool:
        """Every task of the stage has a state and is done."""
        return all(self._status_of(run_dir, s.id) == "done" for s in self._specs(stage, run_dir, run))

    def _after_tasks(self, run: Run, run_dir: Path, lock: Lock, wf: Workflow, stage: Stage, result: TickResult) -> TickResult:
        """A task that failed for good blocks the run: when retries run out the run is blocked (module 8). A `cmd` task
        that failed its check (D2) instead routes through the stage's `on_fail`, as a failed gate does, when every failed
        task of the stage is such a check. Every one of them is routed together, so a second failed language task is
        not dropped."""
        failed = [s for s in self._specs(stage, run_dir, run) if self._status_of(run_dir, s.id) == "failed"]
        if not failed:
            return result
        checks = [(s.id, self._failed_check(run, run_dir, stage, s)) for s in failed]
        if stage.on_fail is not None and all(check is not None for _, check in checks):
            return self._route_gate_failure(run, run_dir, lock, wf, stage, checks, result)
        return self._apply(run, run_dir, lock, wf, stage, rework.route(run, wf, stage, "human"), result)

    def _failed_check(self, run: Run, run_dir: Path, stage: Stage, spec: TaskSpec) -> GateResult | None:
        """The check failure of a failed deterministic task's last attempt, rebuilt by `gates.cmd_gate_result` from the exit
        code its `task_gate_failed` event holds, its worker.log and its JUnit file, so `failed_tests` and `classnames`
        are filled. None when the attempt failed as a worker error."""
        ts = state.read_task(run_dir, spec.id)
        event = self._check_failure_event(run_dir, spec.id, ts.attempt)
        if event is None or not self._is_deterministic(spec):
            return None
        log = run_dir / "tasks" / spec.id / "worker.log"
        artifact = run_dir / "tasks" / spec.id / "work" / (spec.out or "artifact.json")
        ctx = GateContext(run=run, stage=stage.id, task_id=spec.id, worktree=ts.worktree or run.worktree,
                          task_dir=artifact.parent, artifact=artifact if artifact.is_file() else None,
                          task_base=ts.task_base, scope=list(spec.scope), deny=list(spec.deny), cfg=self.cfg)
        return gates.cmd_gate_result(self._command_of(spec), event.data["exit_code"],
                                     log.read_text(errors="replace") if log.is_file() else "", ctx)

    # ---- tasks -----------------------------------------------------------------------------------------------------

    def _concurrency(self) -> int:
        return int((self.cfg.repo or {}).get("concurrency", 4))

    def _slots(self, spec: TaskSpec) -> int:
        """A task with a helper maximum of 2 reserves 3 slots: itself and its helpers (module 6B scheduler)."""
        return 1 + (spec.helpers.max if spec.helpers.mode != "off" else 0)

    def _status_of(self, run_dir: Path, task_id: str) -> str:
        path = run_dir / "tasks" / task_id / "task.json"
        return state.read_task(run_dir, task_id).status if path.is_file() else "none"

    def _execute_tasks(self, run: Run, run_dir: Path, lock: Lock, wf: Workflow, stage: Stage, result: TickResult) -> None:
        """Run the stage's tasks, up to the concurrency limit at once. A task starts as soon as its `needs` are done and
        its slots are free, not when the whole batch before it ends. A task that failed for good starts nothing new;
        the tasks already running finish. A failed check (D2) is the exception: it routes through the stage's `on_fail`
        with every other failed check, so the pending tasks still run and all their failures go back in one loop
        (#413). Each worker's `wait` runs in its own thread, because `wait` kills the worker
        at its timeout and cannot be polled. This thread owns the lock and does every state write: it records results,
        checkpoints, and restarts a worker when a note is queued (module 12). The threads only call `wait`."""
        specs = self._specs(stage, run_dir, run)
        running: dict[str, _Running] = {}
        ended = threading.Event()
        try:
            while True:
                ended.clear()
                statuses = {s.id: self._status_of(run_dir, s.id) for s in specs}
                waiting = False
                failed = [t for t, st in statuses.items() if st == "failed"]
                if all(self._check_failure_event(run_dir, t, state.read_task(run_dir, t).attempt) for t in failed):
                    waiting = self._start_ready(run, run_dir, lock, wf, stage, specs, statuses, running, ended)
                if not running and not waiting:
                    return
                for task_id in list(running):
                    job = running[task_id]
                    if job.thread.is_alive():
                        self._maybe_restart(run_dir, lock, job)
                        continue
                    job.thread.join()
                    del running[task_id]
                    self._record_result(run_dir, lock, job, result)
                    if job.restart_for_note and job.outcome is not None:
                        running[task_id] = self._launch(run, run_dir, lock, wf, stage, job.spec, slots=job.slots,
                                                        ended=ended)
                    else:
                        self._give_back(job)
                # Wall time even under a FakeClock: the workers are real threads, and a fake sleep returns at once, which
                # spun this loop on a core and starved them. A worker that ends wakes it before the interval is up.
                ended.wait(POLL_SECONDS)
                if hasattr(self.clock, "advance"):
                    self.clock.sleep(POLL_SECONDS)
        finally:
            # The loop can end with workers still in `running` (a failed state write). No restart follows, so their
            # machine slots go back once each worker has ended, on a thread that only waits for it.
            for job in running.values():
                threading.Thread(target=self._release_when_ended, args=(job,), daemon=True).start()

    @staticmethod
    def _check_failure_event(run_dir: Path, task_id: str, attempt: int) -> Event | None:
        """The `task_gate_failed` event `_after_failed_attempt` logs when this attempt failed its check on a stage with
        `on_fail`, or None."""
        return next((e for e in reversed(state.read_events(run_dir)) if e.type == "task_gate_failed"
                     and e.data.get("task_id") == task_id and e.data.get("attempt") == attempt
                     and e.data.get("code") == CHECK_FAILED), None)

    @staticmethod
    def _release_when_ended(job: "_Running") -> None:
        job.thread.join()
        Engine._give_back(job)

    def _start_ready(self, run: Run, run_dir: Path, lock: Lock, wf: Workflow, stage: Stage, specs: list[TaskSpec],
                     statuses: dict[str, str], running: dict[str, "_Running"], ended: threading.Event) -> bool:
        """Launch every task whose needs are done while slots remain. A task that does not hold (`when`) is skipped,
        which can make its dependents ready, so this repeats until nothing more can start. A task takes its machine
        slots (module 3, `max_workers`) all at once or waits. True when a ready task waits for machine slots."""
        while True:
            done = {t for t, st in statuses.items() if st == "done"}
            ready = [s for s in specs if statuses[s.id] in ("none", "pending", "interrupted")
                     and s.id not in running and all(n in done for n in s.needs)]
            skipped = [s for s in ready if not self._when_holds(s, run_dir)]
            for spec in skipped:
                self._skip_task(run_dir, lock, stage, spec)
                statuses[spec.id] = "done"
            if skipped:
                continue
            for spec in ready:
                held = self._take_slots(self._slots(spec))
                if held is None:
                    return True  # the repo or the machine has no free slot: wait for one to end
                running[spec.id] = self._launch(run, run_dir, lock, wf, stage, spec, slots=held, ended=ended)
            return False

    def _take_slots(self, count: int) -> list[int] | None:
        """Take `count` slots from this repo's pool (`concurrency`) and from the machine pool (`max_workers`), all or none.
        A task that reserves more slots than a pool holds takes the whole pool, so a helper task still runs when the cap
        is small. Returns the descriptors of both pools, which `_give_back` releases."""
        repo_limit = self._concurrency()
        machine_limit = self._max_workers()
        if repo_limit < 1 or machine_limit < 1:
            return None  # a cap of 0 means no worker may start; it must not read as "no cap"
        repo = machine_slots.acquire(machine_slots.repo_pool(self.home, self.key), repo_limit, min(count, repo_limit))
        if repo is None:
            return None
        machine = machine_slots.acquire(machine_slots.machine_pool(self.home), machine_limit, min(count, machine_limit))
        if machine is None:
            machine_slots.release_all(repo)
            return None
        return repo + machine

    def _when_holds(self, spec: TaskSpec, run_dir: Path) -> bool:
        """The task's `when` condition (module 5). `confidence_below` reads triage.json; other forms always hold here."""
        when = spec.when
        if not when or "confidence_below" not in when:
            return True
        artifact = self._rules_artifact(run_dir)  # whether classify runs is the rules' confidence
        if not artifact.is_file():
            return True
        return float(json.loads(artifact.read_text()).get("confidence", 0.0)) < float(when["confidence_below"])

    def _skip_task(self, run_dir: Path, lock: Lock, stage: Stage, spec: TaskSpec) -> None:
        ts = TaskState(task_id=spec.id, stage=stage.id, status="done", attempt=0, restarts=0,
                       task_base=None, worktree=None, checkpoints=0)
        state.task_dir(run_dir, spec.id)
        state.write_task(run_dir, ts, lock=lock)
        state.append_event(run_dir, "task_created", task_id=spec.id, stage=stage.id, skipped=True)

    def _has_no_branch(self, run_dir: Path, task_id: str) -> bool:
        """A task that is `done` with no worktree has no branch to join: it was skipped (`_skip_task`), or its work is
        already on the run branch (`_reset_owners`). Every other task that ran has one."""
        ts = state.read_task(run_dir, task_id) if (run_dir / "tasks" / task_id / "task.json").is_file() else None
        return ts is not None and ts.status == "done" and ts.worktree is None

    def _base_branches(self, run: Run, run_dir: Path, stage: Stage, spec: TaskSpec) -> list[str]:
        """The branches a task starts from (module 7): its dependencies' branches, or the run branch when it has none.
        A dependency that was skipped made no branch, so the branches it would have built on stand in for it."""
        by_id = {s.id: s for s in self._specs(stage, run_dir, run)}
        out: list[str] = []
        for n in spec.needs:
            found = ([f"{run.run_id}--{n}"] if not self._has_no_branch(run_dir, n)
                     else self._base_branches(run, run_dir, stage, by_id[n]) if n in by_id and by_id[n].needs else [])
            out += [b for b in found if b not in out]
        return out or [self._run_ref(run)]

    @staticmethod
    def _run_ref(run: Run) -> str:
        """What a task with no dependency starts from: the run branch, or for a read-only run (detached, module 7) the
        commit the run worktree is at, since no branch named after the run exists until delivery."""
        if run.branch:
            return run.run_id
        return gitops.git(run.worktree, "rev-parse", "HEAD").stdout.strip()

    def _task_state(self, run_dir: Path, lock: Lock, stage: Stage, spec: TaskSpec) -> TaskState:
        if (run_dir / "tasks" / spec.id / "task.json").is_file():
            return state.read_task(run_dir, spec.id)
        state.task_dir(run_dir, spec.id)
        ts = TaskState(task_id=spec.id, stage=stage.id, status="pending", attempt=0, restarts=0,
                       task_base=None, worktree=None, checkpoints=0)
        state.write_task(run_dir, ts, lock=lock)
        state.append_event(run_dir, "task_created", task_id=spec.id, stage=stage.id)
        return ts

    def _start_task(self, run: Run, run_dir: Path, lock: Lock, wf: Workflow, stage: Stage, spec: TaskSpec):
        """Write the attempt's usage record, then start the worker. The record comes first (write-ahead, module 14)."""
        harness = self._harness_of(spec)
        conf = self._harness_conf(harness, stage, spec)  # first: a ${VAR:?...} that is unset stops before any state is written
        mcp = [] if self._is_deterministic(spec) else loadcfg.mcp_servers(self.cfg, stage.id)  # an undefined server, too
        ts = self._task_state(run_dir, lock, stage, spec)
        if wf.name == TRIAGE:
            worktree = state.task_dir(run_dir, spec.id) / "work"  # triage has no repo (module 4)
            worktree.mkdir(parents=True, exist_ok=True)
        else:
            bases = self._base_branches(run, run_dir, stage, spec)
            if ts.worktree is None:
                worktree = gitops.create_task_worktree(self.repo, self.cfg, run.run_id, spec.id, base_branches=bases)
                gitops.mark_run(worktree, run_dir, run.run_id, run.repo_key)  # module 7: every worktree the engine creates
            else:
                worktree = ts.worktree
            ts.task_base = bases[0]
            if spec.skill:
                # The worker runs in the task worktree, not the run worktree, and the factory-* links are git-excluded,
                # so a link made only in the run worktree never reaches it (a live run, 2026-11-29: SKILL.md missing).
                shims.generate_shims(worktree, ["claude"], [skills.resolve_skill(spec.skill, self.repo, self.cfg)])
        ts.worktree = worktree
        attempt = usage_mod.start_attempt(run_dir, run, spec.id, stage=stage.id, harness=harness, model_requested=conf.model)
        ts.attempt, ts.status = attempt, "running"
        state.write_task(run_dir, ts, lock=lock)
        stage_state = next(s for s in run.stages if s.id == stage.id)
        if spec.id not in stage_state.tasks:
            stage_state.tasks.append(spec.id)
        state.write_run(run_dir, run, lock=lock)
        self._deliver_notes(run_dir, spec, attempt)
        if self._request_copy_for(run_dir, spec):
            self._copy_request(run_dir, spec)
        if (self._is_deterministic(spec) or spec.id == wf_mod.ARCHITECT_TASK) and spec.out:
            # A command writes its own `out`, and so does the architect (#476): a file left from an earlier visit must
            # not stand for this attempt's. A question sends the architect back, and its retry must write a new packet.
            (run_dir / "tasks" / spec.id / "work" / spec.out).unlink(missing_ok=True)
        ctx = self._context(run, run_dir, wf, stage, spec, attempt, worktree, mcp)
        handle = self._worker_for(spec).start(ctx, conf, run_dir / "tasks" / spec.id / "worker.log")
        # The worker runs in its own session (start_new_session), so its process group id is its pid. A fake has no proc.
        proc = handle.data.get("proc")
        ts.worker_pgid = proc.pid if proc is not None else None
        state.write_task(run_dir, ts, lock=lock)
        return spec, (harness, handle), ts

    def _request_copy_for(self, run_dir: Path, spec: TaskSpec) -> bool:
        """A deterministic task gets a copy of the run's request.json in its work folder: the sandbox denies reads of the
        factory home, where the request lives (ADR 2026-11-17-factory-triage-reads-its-request-from-the-task-folder)."""
        return self._is_deterministic(spec) and (run_dir / "request.json").is_file()

    @staticmethod
    def _copy_request(run_dir: Path, spec: TaskSpec) -> None:
        import shutil
        work = run_dir / "tasks" / spec.id / "work"
        work.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(run_dir / "request.json", work / "request.json")

    def _worker_for(self, spec: TaskSpec) -> WorkerAdapter:
        """A deterministic task (cmd, script or python) runs through CommandAdapter; a skill task goes to the worker
        registered for the configured harness (module 9, Deterministic tasks)."""
        return self.command if self._is_deterministic(spec) else self.workers[self._harness_of(spec)]

    def _harness_conf(self, harness: str, stage: Stage, spec: TaskSpec) -> HarnessConfig:
        """The machine file's `harnesses.<harness>` entry, resolved when the attempt starts (module 9, Connecting to the
        LLMs; issue #355). The model is the task's, then the stage routing entry's when it names this harness, then the
        harness default, then None, which sends no model flag. A harness the machine file does not name, such as the
        command adapter, gets its name as the command and nothing else."""
        route = (((self.cfg.repo or {}).get("routing") or {}).get("stages") or {}).get(stage.id) or {}
        stage_model = route.get("model") if route.get("harness") == harness else None
        if harness not in (self.cfg.machine.get("harnesses") or {}) or self._is_deterministic(spec):
            return HarnessConfig(harness, spec.model or stage_model, [], {})
        return loadcfg.resolve_harness(self.cfg, harness, stage_model=stage_model, task_model=spec.model)

    def _harness_of(self, spec: TaskSpec) -> str:
        return self.command.name if self._is_deterministic(spec) else next(iter(self.workers))

    @staticmethod
    def _is_deterministic(spec: TaskSpec) -> bool:
        return spec.cmd is not None or spec.run is not None

    def _adapter_named(self, harness: str) -> WorkerAdapter:
        return self.command if harness == self.command.name else self.workers[harness]

    def _deliver_notes(self, run_dir: Path, spec: TaskSpec, attempt: int) -> None:
        pending = notes.pending_notes(run_dir, spec.id)
        if pending:
            notes.mark_delivered(run_dir, spec.id, [n.id for n in pending], attempt=attempt)  # logs note_delivered

    def _context(self, run: Run, run_dir: Path, wf: Workflow, stage: Stage, spec: TaskSpec, attempt: int,
                 worktree: Path, mcp: list[McpServer]) -> TaskContext:
        task_dir = run_dir / "tasks" / spec.id / "work"
        task_dir.mkdir(parents=True, exist_ok=True)
        skill = skills.resolve_skill(spec.skill, self.repo, self.cfg) if spec.skill else None
        return TaskContext(
            run_id=run.run_id, task_id=spec.id, stage=stage.id, attempt=attempt, skill=skill, request=run.request,
            worktree=worktree, task_dir=task_dir, scope=list(spec.scope), deny=list(spec.deny), helpers=spec.helpers,
            feedback=sorted((run_dir / "tasks" / spec.id / "feedback").glob("*.json")),
            notes=[*notes.delivered_notes(run_dir, spec.id), *self._architecture_notes(run, run_dir, wf, stage, spec)],
            progress=None,
            output_schema=next((g.schema for g in stage.gate if g.kind == "schema" and spec.skill), None), model=spec.model,
            mcp=mcp, practices=self._practices(run, stage, spec), artifact_name=spec.out or "artifact.json", bash=[],
            cmd=list(spec.cmd) if spec.cmd else None, run=spec.run, plugin_dir=self._plugin_dir(stage),
            question=self._question_of(run_dir, stage, spec), network_domains=list(spec.network_domains),
            network_mach=list(spec.network_mach), network_local_binding=spec.network_local_binding)

    @staticmethod
    def _architecture_notes(run: Run, run_dir: Path, wf: Workflow, stage: Stage, spec: TaskSpec) -> list[str]:
        """The owner's architecture choice, for each skill task of the first building stage after the stop (#476). It is
        read from the stop's open visit at each attempt, so an answer changed through `factory reopen` reaches the next
        attempt, and a reopened decision with no new answer gives none."""
        if not spec.skill or stage.id != wf_mod.first_building_stage(wf):
            return []
        visit = decisions.latest_visit(run, wf_mod.ARCHITECTURE_STAGE)
        return decisions.chosen_lines(decisions.try_read(decisions.decision_path(run_dir, wf_mod.ARCHITECTURE_STAGE, visit)))

    def _plugin_dir(self, stage: Stage) -> Path | None:
        """The folder of the plugin whose `insert` made this stage, or None for a workflow's own stage (module 5). It is
        the repo's folder, the one whose hash the load checked: the kit snapshot's copy is under the factory home, which
        srt denies reading."""
        if not stage.source.startswith("plugin:"):
            return None
        return plugins.plugin_dir(self.repo, stage.source.removeprefix("plugin:"))

    def _practices(self, run: Run, stage: Stage, spec: TaskSpec) -> list[skills.SkillRef]:
        """Module 10: a skill task gets the practice pack of each language the run has changed so far. The languages are
        17A's verify computation (`toolchains.language_tasks`: a detected profile whose files the run branch's diff
        against its base matches), so there is one detector. A command task gets none, and a run that changed no
        detected language gets none."""
        if spec.skill is None or not run.worktree.is_dir():  # triage runs before the run worktree exists: nothing changed yet
            return []
        base = (self.cfg.repo or {}).get("base_branch", "main")
        changed = gitops.changed_files(run.worktree, gitops.base_ref(run.worktree, base))
        languages = [t.id.removeprefix("test-") for t in toolchains.language_tasks(run.worktree, self.cfg, "test", changed)]
        return skills.practice_packs(languages, spec.skill, self.repo, self.cfg)

    @staticmethod
    def _question_of(run_dir: Path, stage: Stage, spec: TaskSpec) -> str | None:
        """The question a task built from a templated `tasks_from` artifact answers (owner decision D2)."""
        if stage.task_template is None or not stage.tasks_from or stage.tasks_from == TRACKS:
            return None   # a track has no question: its work comes from its runbook and the approved plan
        return wf_mod.questions_of(Engine._tasks_from_artifact(run_dir, stage)).get(spec.id)

    @staticmethod
    def _tasks_from_artifact(run_dir: Path, stage: Stage) -> Path:
        """The file `tasks_from` names: the artifact (`out`) an earlier task wrote, in that task's work folder."""
        found = sorted((run_dir / "tasks").glob(f"*/work/{stage.tasks_from}"))
        if len(found) != 1:
            raise FactoryError("config.invalid", f"stage {stage.id}: tasks_from {stage.tasks_from!r} matches "
                               f"{len(found)} task artifacts, and it needs exactly one",
                               hint="name the artifact an earlier task writes with `out`, and give it a unique name")
        return found[0]

    def _launch(self, run: Run, run_dir: Path, lock: Lock, wf: Workflow, stage: Stage, spec: TaskSpec, *,
                slots: list[int], ended: threading.Event) -> "_Running":
        """Start the task's worker and its waiting thread. `slots` are the machine slots the task holds; they are given
        back if the start fails, and otherwise by `_give_back` once the worker has ended."""
        try:
            spec_, (harness, handle), ts = self._start_task(run, run_dir, lock, wf, stage, spec)
        except BaseException:
            machine_slots.release_all(slots)
            raise
        job = _Running(spec=spec_, harness=harness, handle=handle, ts=ts, slots=slots)

        def wait() -> None:
            try:
                job.outcome = self._adapter_named(harness).wait(handle, spec_.timeout_minutes * 60)
            finally:
                ended.set()

        job.thread = threading.Thread(target=wait, name=f"worker-{spec_.id}", daemon=True)
        job.thread.start()
        return job

    @staticmethod
    def _give_back(job: "_Running") -> None:
        """Release the machine slots of a worker that has ended. A slot of a worker still running stays held."""
        if job.slots and not job.thread.is_alive():
            machine_slots.release_all(job.slots)
            job.slots = []

    def _max_workers(self) -> int:
        """The machine-wide cap on running workers (module 3): `max_workers` in the machine file, 6 by default."""
        return int((self.cfg.machine or {}).get("max_workers", loadcfg.MACHINE_DEFAULTS["max_workers"]))

    def _maybe_restart(self, run_dir: Path, lock: Lock, job: "_Running") -> None:
        """A note is queued for a running task: at a checkpoint the engine stops the worker so it restarts with the note
        (module 12). Each restart counts toward max_restarts; at the cap the note stays queued."""
        if job.restart_for_note or not notes.pending_notes(run_dir, job.spec.id):
            return
        if job.ts.restarts >= self._max_restarts():
            return
        self._checkpoint(job.ts, job.spec)
        job.ts.restarts += 1
        job.ts.status = "restarting"
        state.write_task(run_dir, job.ts, lock=lock)
        state.append_event(run_dir, "worker_restarted", task_id=job.spec.id, restarts=job.ts.restarts)
        job.restart_for_note = True
        self._adapter_named(job.harness).stop(job.handle)

    def _max_restarts(self) -> int:
        return int((self.cfg.repo or {}).get("max_restarts", 3))

    def _record_result(self, run_dir: Path, lock: Lock, job: "_Running", result: TickResult) -> None:
        outcome, ts, spec = job.outcome, job.ts, job.spec
        if outcome is None:  # the thread died without a result: treat it as a crash
            outcome = AttemptResult("failed", None, None, None, None, [], "crash")
        elif outcome.exit == "ok" and outcome.artifact is not None:
            outcome = self._format_after_worker(run_dir, job, outcome)
            outcome = self._task_gate_after_worker(run_dir, job, outcome)
        ok = outcome.exit == "ok" and outcome.artifact is not None
        exit_ = "ok" if ok else "interrupted" if (outcome.exit == "killed" or job.restart_for_note) else "failed"
        usage_mod.finish_attempt(run_dir, spec.id, ts.attempt, exit=exit_, input_tokens=outcome.input_tokens,
                                 output_tokens=outcome.output_tokens, models=outcome.models_observed)
        ts.worker_pgid = None  # the worker has ended, so its group is no longer one to end (module 6, recovery)
        if job.restart_for_note and not ok:
            self._reset_to_checkpoint(run_dir, ts, spec.id)
            ts.status = "pending"
        elif ok:
            self._checkpoint(ts, spec)
            ts.status = "done"
            if self._is_deterministic(spec) and _routes_checks(self._stage_def(run_dir, ts.stage)):
                # On a stage where a check's failure is a gate result, so is its pass: it clears this task's earlier
                # failure in the same stage visit, such as after `factory retry` (#475). Elsewhere a command task is
                # not a gate and logs none.
                state.append_event(run_dir, "gate_passed", gate=self._check_name(spec), code="ok", exit_code=0,
                                   stage=ts.stage, task_id=spec.id)
        else:
            self._after_failed_attempt(run_dir, ts, spec, outcome)
        state.write_task(run_dir, ts, lock=lock)
        result.started.append(spec.id)

    def _task_gate_after_worker(self, run_dir: Path, job: "_Running", outcome: AttemptResult) -> AttemptResult:
        """E11: the task's own gates run in its worktree once the worker has stopped and its files are formatted, and
        before the task is marked done. A failed gate fails this attempt, so the task retries from its checkpoint up to
        `retries` (E12) and the bad change never reaches the join. A task with no gate is not touched."""
        ts, spec = job.ts, job.spec
        if not spec.gate or outcome.exit != "ok" or outcome.artifact is None or ts.worktree is None:
            return outcome
        # The worker's files must be committed before a gate can read them as the task's diff. The commit is the same
        # checkpoint the task would make anyway, so the recovery path and the checkpoint count are unchanged.
        self._checkpoint(ts, spec)
        run = state.read_run(run_dir)
        # E5: the repo's check script and test config are denied with the policy's paths; the stage gate judges by the same list.
        policy_deny = [*self._load(run.workflow, run).policy.deny_paths, *self._load(run.workflow, run).policy.checks]
        ctx = GateContext(run=run, stage=ts.stage, task_id=spec.id, worktree=ts.worktree,
                          task_dir=run_dir / "tasks" / spec.id / "work", artifact=outcome.artifact, task_base=ts.task_base,
                          scope=list(spec.scope), deny=[*spec.deny, *policy_deny, *notes.delivered_deny(run_dir, spec.id)],
                          cfg=self.cfg)
        results = gates.run_gates(_gates_for(spec.gate, spec), ctx)
        gates.record_gates(run_dir, results, stage=ts.stage, task_id=spec.id)
        failed = next((g for g in results if not g.passed), None)
        if failed is None:
            return outcome
        state.append_event(run_dir, "task_gate_failed", task_id=spec.id, gate=failed.gate, attempt=ts.attempt,
                           output_tail=failed.output_tail[-500:], stage=ts.stage)
        return AttemptResult("failed", None, None, outcome.input_tokens, outcome.output_tokens,
                             outcome.models_observed, "crash")

    def _format_after_worker(self, run_dir: Path, job: "_Running", outcome: AttemptResult) -> AttemptResult:
        """Module 17A, step 1: the worker has stopped, so format the task's changed files before the final commit. A skill
        task only: a `cmd` task's files are what its command made. A formatter that exits non-zero fails the attempt as a
        worker crash (retried from the checkpoint); a missing formatter is `binary_missing`, a stop for a person."""
        ts, spec = job.ts, job.spec
        if self._is_deterministic(spec) or ts.worktree is None or not (ts.worktree / ".git").exists():
            return outcome
        files = gitops.task_changed_files(ts.worktree, ts.task_base)
        try:
            steps = toolchains.format_changed_files(ts.worktree, self.cfg, files, log_dir=run_dir / "tasks" / spec.id)
        except FactoryError as e:
            state.append_event(run_dir, "task_format_failed", task_id=spec.id, error=e.message)
            return AttemptResult("failed", None, None, outcome.input_tokens, outcome.output_tokens, outcome.models_observed,
                                 "binary_missing")
        bad = [r for r in steps if not r.ok]
        if bad:
            state.append_event(run_dir, "task_format_failed", task_id=spec.id, step=bad[0].step, exit_code=bad[0].exit_code,
                               output_tail=bad[0].output_tail[-500:])
            return AttemptResult("failed", bad[0].exit_code, None, outcome.input_tokens, outcome.output_tokens,
                                 outcome.models_observed, "crash")
        if steps:
            state.append_event(run_dir, "task_formatted", task_id=spec.id,
                               files=sorted({f for r in steps for f in r.files}))
        return outcome

    def _checkpoint(self, ts: TaskState, spec: TaskSpec) -> None:
        """Commit the task worktree's changes as a checkpoint. A triage task has no repo, so it has none."""
        if ts.worktree is not None and (ts.worktree / ".git").exists():
            if gitops.checkpoint(ts.worktree, spec.id, ts.checkpoints + 1):
                ts.checkpoints += 1

    def _after_failed_attempt(self, run_dir: Path, ts: TaskState, spec: TaskSpec, outcome: AttemptResult) -> None:
        """A worker error starts a new attempt from the last checkpoint, up to `retries` (module 8). A `cmd` task that
        exited non-zero on a stage with `on_fail` failed its check (D2): it is not retried, and `_after_tasks` routes it.
        On a stage that does not block (a plugin's `blocking: false`, #475) the failed check is reported, and the task
        ends done, so the stage joins and the next stage starts."""
        self._reset_to_checkpoint(run_dir, ts, spec.id)
        stage = self._stage_def(run_dir, ts.stage)
        if self._is_check_failure(run_dir, spec, outcome) and _routes_checks(stage):
            ts.status = "failed" if stage.blocking else "done"
            state.append_event(run_dir, "task_gate_failed", task_id=spec.id, attempt=ts.attempt, code=CHECK_FAILED,
                               exit_code=outcome.exit_code, gate=self._check_name(spec), stage=ts.stage)
        elif rework.classify(outcome) == "task_retry" and rework.may_retry(self._visit_attempt(run_dir, ts), spec.retries):
            ts.status = "pending"
        else:
            ts.status = "failed"

    @staticmethod
    def _visit_attempt(run_dir: Path, ts: TaskState) -> int:
        """The number of the task's current attempt within this visit: 1 for the first attempt since the task was
        (re)created. `ts.attempt` counts every attempt of the run, because a question or rework resets the task and the
        usage ledger keeps counting, so the retry limit and the feedback record's `loop` use this number (#513). The
        visit's first attempt is the first `attempt_started` event after the task's last `task_created` event."""
        first = None
        for e in state.read_events(run_dir):
            if e.data.get("task_id") != ts.task_id:
                continue
            if e.type == "task_created":
                first = None
            elif e.type == "attempt_started" and first is None:
                first = e.data.get("attempt")
        return ts.attempt - first + 1 if isinstance(first, int) and first <= ts.attempt else ts.attempt

    def _check_name(self, spec: TaskSpec) -> str:
        return gates.gate_name(GateSpec("cmd", self._command_of(spec), None, None, {}))

    def _stage_def(self, run_dir: Path, stage_id: str) -> Stage | None:
        run = state.read_run(run_dir)
        return next((s for s in self._load(run.workflow or TRIAGE, run).stages if s.id == stage_id), None)

    @staticmethod
    def _command_of(spec: TaskSpec) -> list[str]:
        """What a deterministic task runs, as its gate name shows it: the `cmd` list, or a plugin's script or function
        with its args."""
        if spec.cmd is not None:
            return list(spec.cmd)
        return [spec.run.script or spec.run.python or "", *spec.run.args] if spec.run else []

    @staticmethod
    def _is_check_failure(run_dir: Path, spec: TaskSpec, outcome: AttemptResult) -> bool:
        """D2: a `cmd` task's non-zero exit is a check failure. A missing binary, a timeout or a kill is not: the command
        did not run to a result. srt starts the command through a shell, so a missing program is exit 127 with "command
        not found", as `gates._adapter_runner` reads it. A test task that wrote no JUnit file is not either: no test ran
        (pytest missing, a collection crash, an srt denial), so rerunning implement cannot fix it. A plugin script or
        function is written to the module 5 contract: only its exit 1 is a check failure, and 2 or more is a task error."""
        if outcome.exit != "failed" or outcome.error_kind is not None or not outcome.exit_code:
            return False
        if spec.run is not None:
            return classify_exit("script", outcome.exit_code) == SCRIPT_CHECK_FAILED
        if spec.cmd is None:
            return False
        if spec.out and spec.out.endswith(".junit.xml") and not (run_dir / "tasks" / spec.id / "work" / spec.out).is_file():
            return False
        log = run_dir / "tasks" / spec.id / "worker.log"
        return not (outcome.exit_code == 127 and log.is_file() and "command not found" in log.read_text(errors="replace"))

    def _reset_to_checkpoint(self, run_dir: Path, ts: TaskState, task_id: str) -> None:
        """Put the task worktree back at its last checkpoint. The discarded diff is saved first (module 6B recovery)."""
        wt = ts.worktree
        if wt is None or not (wt / ".git").exists():
            return
        # `git diff` ignores a file the worker just created, so mark new files with intent-to-add first. The marker
        # file and the shims are not the worker's work and stay out (module 7: never committed).
        gitops.git(wt, "add", "-N", "--all", check=False)
        for path in gitops.NEVER_COMMITTED:
            gitops.git(wt, "reset", "-q", "--", path, check=False)
        diff = gitops.git(wt, "diff", "HEAD", check=False).stdout
        if diff.strip():
            n = len(list((run_dir / "tasks" / task_id).glob("discarded-*.patch"))) + 1
            (run_dir / "tasks" / task_id / f"discarded-{n}.patch").write_text(diff)
        gitops.git(wt, "reset", "--hard", check=False)
        gitops.git(wt, "clean", "-fd", "-e", ".factory-run.json", "-e", ".claude/skills/factory-*", check=False)

    # ---- recovery --------------------------------------------------------------------------------------------------

    def _recover(self, run_dir: Path, lock: Lock) -> None:
        """After a crash: close open attempts as interrupted, reset those tasks to their last checkpoint, and let them
        run again as new attempts. A task interrupted too often is failed (module 8: max_interruptions)."""
        started = {task_id: rec.start for task_id, rec in self._open_starts(run_dir)}
        closed = usage_mod.close_open_attempts(run_dir)
        run = state.read_run(run_dir)
        for task_id, _attempt in closed:
            ts = state.read_task(run_dir, task_id)
            self._end_left_over_worker(run_dir, ts, started.get(task_id))
            self._reset_to_checkpoint(run_dir, ts, task_id)
            interruptions = sum(1 for r in usage_mod.read_usage(run_dir, task_id) if r.exit == "interrupted")
            ts.status = "failed" if interruptions >= self._max_interruptions(run, run_dir, ts) else "interrupted"
            state.write_task(run_dir, ts, lock=lock)
            state.append_event(run_dir, "task_interrupted", task_id=task_id, attempt=ts.attempt)
        run.status = "running"
        state.write_run(run_dir, run, lock=lock)
        state.append_event(run_dir, "run_resumed")

    @staticmethod
    def _open_starts(run_dir: Path) -> list[tuple[str, UsageRecord]]:
        """Each task's open attempt (exit `started`) with its write-ahead record. Reads only."""
        out = []
        tasks = run_dir / "tasks"
        for tdir in sorted(tasks.iterdir()) if tasks.is_dir() else []:
            for rec in usage_mod.read_usage(run_dir, tdir.name):
                if rec.exit == "started":
                    out.append((tdir.name, rec))
        return out

    @staticmethod
    def _end_left_over_worker(run_dir: Path, ts: TaskState, started: str | None) -> None:
        """Kill the worker group a crashed engine recorded for this task, if it is still the worker (module 6, item 63).

        Killed only when the group leader started at or after the attempt's `started` record: a worker starts after that
        record, so an older process with the same pid is not the worker. A recorded group that is gone is not an event."""
        pgid = ts.worker_pgid
        if pgid is None or started is None:
            return
        if leftover.is_worker_group(pgid, datetime.fromisoformat(started)):
            leftover.kill_group(pgid)
            state.append_event(run_dir, "worker_killed", task_id=ts.task_id, pgid=pgid)
        ts.worker_pgid = None

    def _max_interruptions(self, run: Run, run_dir: Path, ts: TaskState) -> int:
        """The task's own `max_interruptions` (module 8). Only the task's stage is expanded, because a later stage's
        `tasks_from` artifact may not exist yet."""
        wf = self._load(run.workflow or TRIAGE, run)
        stage = next((s for s in wf.stages if s.id == ts.stage), None)
        specs = [] if stage is None else self._specs(stage, run_dir, run)
        spec = next((s for s in specs if s.id == ts.task_id), None)
        if spec is None:
            raise FactoryError("config.invalid", f"task {ts.task_id} is not in stage {ts.stage} of the workflow",
                               hint="restore the workflow file the run started with, or abort the run")
        return spec.max_interruptions

    # ---- join, gates, routing --------------------------------------------------------------------------------------

    def _join_and_gate(self, run: Run, run_dir: Path, lock: Lock, wf: Workflow, stage: Stage, result: TickResult) -> TickResult:
        specs = self._specs(stage, run_dir, run)
        branches = [TaskBranch(s.id, f"{run.run_id}--{s.id}", state.read_task(run_dir, s.id).task_base or run.run_id)
                    for s in specs if not self._has_no_branch(run_dir, s.id)]
        pre_join = gitops.git(run.worktree, "rev-parse", "HEAD").stdout.strip()
        join = gitops.join(run.worktree, branches, regenerate=wf.regenerate_at_join, join_cmd=wf.join_cmd)
        if join.commits:  # a join repeated after a crash returns the commits it had made; undo goes back before them
            pre_join = gitops.git(run.worktree, "rev-parse", f"{join.commits[0]}^").stdout.strip()
        if not join.ok:
            routing = rework.route_conflict(run, wf, stage) if join.conflict_files else rework.route(run, wf, stage, rework.classify(join))
            if routing.action == "wait":
                # A join hook that failed on the network or a missing tool is transient (module 8): the run waits, the
                # next pass repeats the join, and run.json names the hook's last line. gitops.join reset the run branch.
                error = FactoryError("git.network", f"the repo hook on the join commit failed: {join.hook_output.splitlines()[-1]}")
                return self._wait_for_infra(run, run_dir, lock, stage.id, error, result)
            return self._route_back(run, run_dir, lock, wf, stage, routing, result, lambda: rework.feedback_doc(
                from_stage=stage.id, to_stage=routing.goto, result=join, loop=routing.loop, max_loops=routing.max))
        base = (self.cfg.repo or {}).get("base_branch", "main")
        run.signals = gitops.conflict_signals(self.repo, run, self._other_runs(run), base)
        report = None
        if any(g.kind == "schema" and g.schema == "test-report" for g in stage.gate):
            report = self._test_report_for_stage(run_dir, [s.id for s in specs])
            if json.loads(report.read_text()).get("total", 0) == 0:
                return self._no_test_results(run, run_dir, lock, wf, stage, specs, result)
        gated = self._run_stage_gates(run, run_dir, wf, stage, specs, result, report=report)
        # A stage that does not block (#475) keeps its join when a gate fails as a rework would: the gate_failed event
        # reports it, and the stage ends as a passed one does. A failed artifact (a worker error) is retried as anywhere.
        if gated is not None and (stage.blocking or rework.classify(gated[1]) != "rework"):
            task_id, failed = gated
            # A failed gate undoes the join: the run branch goes back to where it was, so the rework starts clean.
            # Unspecified in modules 6 to 8; recorded as a decision in the module 6 file.
            gitops.git(run.worktree, "reset", "--hard", pre_join, check=False)
            return self._route_gate_failure(run, run_dir, lock, wf, stage, [(task_id, failed)], result)
        if stage.approval == "human":
            # The join and the gates passed. The owner now decides, through the stage's human stop (E1).
            self._human_stop(run, run_dir, lock, wf, stage, result)
        else:
            if stage.tasks_from == TRACKS:
                self._tick_passed_tracks(run, run_dir, specs)
            self._set_stage(run, stage.id, "done").ended = self.clock.now().isoformat()
            state.append_event(run_dir, "stage_done", stage=stage.id)
            state.write_run(run_dir, run, lock=lock)
            result.finished.append(stage.id)
        # After run.json moved the stage on: a crash before that write reruns the gates, which read the task worktrees
        # (#431). A crash between the write and here leaves the worktrees to gc once the run ends.
        housekeeping.cleanup_after_join(self.repo, self.cfg, run, [s.id for s in specs])
        return result

    def _route_gate_failure(self, run: Run, run_dir: Path, lock: Lock, wf: Workflow, stage: Stage,
                            failures: list[tuple[str, GateResult]], result: TickResult) -> TickResult:
        """Route the failed checks of a stage as one rework: a stage gate (one), or the non-zero exits of its `cmd`
        tasks (D2, one or more). On an owning-tracks edge the owners are the union of each check's owners, and anything
        one check leaves unowned blocks the run. The feedback record holds every check's failure."""
        owners = None
        task_id, failed = failures[0] if len(failures) == 1 else ("", _combined_checks(failures))
        kind = rework.classify(failed)
        # Only a rework has an owner: an artifact gate's failure (`task_retry`) is the failing task's own, retried below.
        if kind == "rework" and stage.on_fail and stage.on_fail.route == "owning-tracks":
            # Each check is placed on its own: the language step reads which task failed, and two tasks' tests may
            # share a name with different classnames.
            placed = [self._owners(run, run_dir, wf, stage, t, check) for t, check in failures]
            owners = list(dict.fromkeys(o for found, _ in placed for o in found))
            unowned = list(dict.fromkeys(u for _, missing in placed for u in missing))
            # G4 runs before routing: a file or test no track owns blocks the run for the owner, with it named, and
            # counts no loop. No track can fix it, so it is never routed back to a stage.
            if unowned:
                return self._block_for_owner(run, run_dir, lock, wf, stage, unowned, result)
        # G6: a failure with one owning track counts that track's loops. A failure shared by several owners keeps the edge's loop.
        one_owner = owners[0] if owners and len(owners) == 1 else None
        routing = rework.route(run, wf, stage, kind, track=one_owner)
        if routing.action == "retry_task":
            return self._retry_after_gate(run, run_dir, lock, wf, stage, task_id, failed, result)
        return self._route_back(run, run_dir, lock, wf, stage, routing, result, lambda: rework.feedback_doc(
            from_stage=stage.id, to_stage=routing.goto, result=failed, loop=routing.loop, max_loops=routing.max),
            owners=owners)

    def _tick_passed_tracks(self, run: Run, run_dir: Path, specs: list[TaskSpec]) -> None:
        """E13's engine call (Q23): the join of a tracks stage has passed, so each track's lines are ticked in the approved
        tasks.md of the run's worktree. Only the engine writes tasks.md; a worker never does."""
        if not run.request.change:
            return
        plan = run.worktree / "openspec" / "changes" / run.request.change / "tasks.md"
        if not plan.is_file():
            return
        for spec in specs:
            if self._has_no_branch(run_dir, spec.id):
                continue
            tick_track_on_pass(plan, spec.id)
        state.append_event(run_dir, "tracks_ticked", tracks=[s.id for s in specs])

    def _no_test_results(self, run: Run, run_dir: Path, lock: Lock, wf: Workflow, stage: Stage, specs: list[TaskSpec],
                         result: TickResult) -> TickResult:
        """T1: a verify stage whose tasks report 0 test cases blocks the run, with a reason that names each JUnit file the
        stage expected and did not find or that holds no test case. No pull request opens (module 8)."""
        missing = [s.out for s in specs if s.out and s.out.endswith(".junit.xml")]
        reason = ("no test results: the verify stage reported 0 test cases; expected "
                  + ", ".join(missing or ["a JUnit file"]) + " with at least one test case")
        state.append_event(run_dir, "gate_failed", gate=NO_TEST_RESULTS, code="gate.no_test_results", stage=stage.id)
        skip = f'factory skip {run.run_id} --gate {NO_TEST_RESULTS} --reason "..."'
        routing = rework.block(run, stage.id, reason, self.clock.now(), code="gate.no_test_results", command=skip)
        return self._apply(run, run_dir, lock, wf, stage, routing, result)

    def _test_report_for_stage(self, run_dir: Path, task_ids: list[str]) -> Path:
        """Write the stage's test-report.json from its tasks' JUnit files (module 5). The engine owns the file, so it
        lives in the run folder, not in a task's work folder; the {schema: test-report} gate reads it there."""
        junit = [p for t in task_ids for p in (run_dir / "tasks" / t / "work").glob("*.junit.xml")]
        return gates.write_test_report(junit, run_dir / "test-report.json")

    def _run_stage_gates(self, run: Run, run_dir: Path, wf: Workflow, stage: Stage, specs: list[TaskSpec],
                         result: TickResult, *, report: Path | None = None) -> tuple[str, GateResult] | None:
        """The stage's gates run once for each task, each with that task's own scope, deny paths, base and artifact
        (the checks read them). Returns the first failure with the task it gated, or None when every gate passed.

        A blocking stage stops at the first failure: the rework that follows reruns every gate. A `blocking: false` stage
        stops on nothing, so it runs every gate of every task and records each failure (#475). It still stops at a worker
        error, such as a missing artifact, which the caller retries and which the later gates would only repeat."""
        first: tuple[str, GateResult] | None = None
        for spec in specs:
            if self._has_no_branch(run_dir, spec.id):
                continue  # a skipped task wrote no artifact on purpose, so no gate applies to it
            ts = state.read_task(run_dir, spec.id)
            artifact = run_dir / "tasks" / spec.id / "work" / (spec.out or "artifact.json")
            denied = [*spec.deny, *wf.policy.deny_paths, *wf.policy.checks, *notes.delivered_deny(run_dir, spec.id)]
            if report is not None:
                artifact = report  # the test-report gate reads the stage's report, not one task's JUnit file
            ctx = GateContext(run=run, stage=stage.id, task_id=spec.id, worktree=ts.worktree or run.worktree,
                              task_dir=run_dir / "tasks" / spec.id / "work", artifact=artifact if artifact.is_file() else None,
                              task_base=ts.task_base, scope=list(spec.scope), deny=denied, cfg=self.cfg)
            specs_to_run = _gates_for(stage.gate, spec)
            for batch in ([specs_to_run] if stage.blocking else [[g] for g in specs_to_run]):
                results = gates.run_gates(batch, ctx)
                gates.record_gates(run_dir, results, stage=stage.id, task_id=spec.id)
                result.gates.extend(results)
                failed = next((g for g in results if not g.passed), None)
                if failed is None:
                    continue
                if stage.blocking or rework.classify(failed) != "rework":
                    return spec.id, failed
                first = first or (spec.id, failed)
        return first

    def _retry_after_gate(self, run: Run, run_dir: Path, lock: Lock, wf: Workflow, stage: Stage, task_id: str,
                          failed: GateResult, result: TickResult) -> TickResult:
        """Module 8, worker-error row: an artifact that fails its schema (or is missing) is retried as a new attempt of
        the same task, up to `retries`, with the gate's message as a feedback record. Out of retries, the task fails and
        `_after_tasks` blocks the run. The bad artifact goes, so the next attempt cannot pass on a stale file."""
        spec = next(s for s in self._specs(stage, run_dir, run) if s.id == task_id)
        ts = state.read_task(run_dir, task_id)
        tried = self._visit_attempt(run_dir, ts)
        doc = rework.feedback_doc(from_stage=stage.id, to_stage=stage.id, result=failed, loop=tried,
                                  max_loops=spec.retries + 1)
        self._write_feedback(run_dir, doc, [task_id], spec.retries + 1)
        self._reset_to_checkpoint(run_dir, ts, task_id)
        (run_dir / "tasks" / task_id / "work" / (spec.out or "artifact.json")).unlink(missing_ok=True)
        ts.status = "pending" if rework.may_retry(tried, spec.retries) else "failed"
        state.write_task(run_dir, ts, lock=lock)
        if ts.status == "failed":
            routing = rework.route(run, wf, stage, "human")
            routing.reason = run.attention.summary = (
                f"{task_id} failed its {failed.gate} gate on every attempt ({tried}): {failed.output_tail[:200]}")
            return self._apply(run, run_dir, lock, wf, stage, routing, result)
        state.write_run(run_dir, run, lock=lock)
        return result

    def _owners(self, run: Run, run_dir: Path, wf: Workflow, stage: Stage, task_id: str,
                failed: GateResult) -> tuple[list[str], list[str]]:
        """E14, G1 and G4 on a `route: owning-tracks` edge: the tracks of the stage the edge goes back to that own the
        failure, and what no track owns. A track owns what its scope matches (`rework.owning_tracks_for`).

        A gate of the edge's own stage runs once per task, with that task's scope, so the failing task owns it (E14). A
        failure from a later stage names no track: a failed test is placed by its test file (G1, `_test_owners`), and any
        other failure by the files it names (a review finding's file, a scope-diff path). A file or a test that no track
        owns is returned as unowned, and the run blocks for the owner (G4)."""
        target = self._stage_of(wf, stage.on_fail.goto)
        tracks = {s.id: list(s.scope) for s in self._frozen_specs(target, run_dir, run)}
        details = failed.details or {}
        if details.get("failed_tests") and target.id != stage.id:
            return self._test_owners(run, task_id, details, tracks)
        # A scope-diff failure names its violating paths under "files" (gitops.check_scope_diff); a cmd failure names
        # git's changed files under "changed_files" (gates.cmd_gate_result). Each is the file list G4 routes.
        files = list(details.get("files", [])) + list(details.get("changed_files", []))
        files += [f["file"] for f in details.get("findings", []) if isinstance(f, dict) and f.get("file")]
        routed = rework.route_owning_tracks(files, tracks)
        if target.id == stage.id:
            return [task_id], routed["blocked"]
        owners = [t for t in tracks if t in routed["routed"]]
        if not owners and not routed["blocked"]:
            return [], [f"{task_id}: {failed.gate} names no file or test"]
        return owners, routed["blocked"]

    def _test_owners(self, run: Run, task_id: str, details: dict,
                     tracks: dict[str, list[str]]) -> tuple[list[str], list[str]]:
        """G1 (feature-openspec.md 4B.4.a), in two steps. By language: a failed test of a language task (`test-python`)
        belongs to the one track whose own change touched that language, when only one did. Otherwise by test file: the
        language profile turns each failed test's JUnit classname into its test file, and the track whose scope holds
        that file owns the test; the failing task's own profile is tried first. A test neither step places is unowned
        (G4 row 6), named by its test file when it has one."""
        by_language = [t for t in tracks if task_id in {s.id for s in toolchains.language_tasks(
            run.worktree, self.cfg, "test", self._joined_files(run, t))}]
        if len(by_language) == 1:
            return by_language, []
        profiles = sorted((p for p in toolchains._profiles(run.worktree) if p.get("test_file")),
                          key=lambda p: f"test-{p['name']}" != task_id)
        classnames = details.get("classnames") or {}

        def test_file(classname: str) -> str | None:
            for profile in profiles:
                path = toolchains.test_file_for(profile, classname)
                if path:
                    root = toolchains.profile_root(profile, run.worktree).relative_to(run.worktree).as_posix()
                    return path if root == "." else f"{root}/{path}"
            return None

        owned = rework.owning_tracks_for_tests(classnames, test_file, tracks)
        placed = {name for names in owned.values() for name in names}
        unowned = [test_file(classnames.get(name, "")) or name for name in details["failed_tests"] if name not in placed]
        return [t for t in tracks if t in owned], list(dict.fromkeys(unowned))

    @staticmethod
    def _joined_files(run: Run, track: str) -> list[str]:
        """The files a track's own change touched, read from its join commits on the run branch (`gitops.join` writes
        one per task and loop), since the track's branch is gone once its stage has joined."""
        return list(dict.fromkeys(f for c in gitops.join_commits(run.worktree, "HEAD") if c.task_id == track
                                  for f in c.files))

    def _block_for_owner(self, run: Run, run_dir: Path, lock: Lock, wf: Workflow, stage: Stage, unowned: list[str],
                         result: TickResult) -> TickResult:
        """G4: block the run for the owner, naming each file no track owns. Same block as the T1 no-test-results case."""
        reason = "no track owns " + ", ".join(unowned) + "; a person decides who changes it"
        state.append_event(run_dir, "gate_failed", gate="owner", code="gate.no_owner", stage=stage.id)
        command = f'factory retry {run.run_id}'
        routing = rework.block(run, stage.id, reason, self.clock.now(), code="gate.no_owner", command=command)
        return self._apply(run, run_dir, lock, wf, stage, routing, result)

    def _tasks_of(self, wf: Workflow, stage_id: str, run_dir: Path, run: Run) -> list[str]:
        """The task ids of a stage a route goes back to, read without freezing a list it has not frozen yet: the route
        resets that stage next, so a list decided here would come from the branch before the rework (#352)."""
        stage = next(s for s in wf.stages if s.id == stage_id)
        return [s.id for s in self._frozen_specs(stage, run_dir, run)]

    def _other_runs(self, run: Run) -> list[Run]:
        return [state.read_run(r.run_dir) for r in state.list_runs(self.home, key=run.repo_key) if r.run_id != run.run_id]

    def _human_stop(self, run: Run, run_dir: Path, lock: Lock, wf: Workflow, stage: Stage, result: TickResult) -> TickResult:
        """The stage's work is done and it needs approval. With no answer the run waits as awaiting_approval, and the
        engine lets go of the run (module 11: an answer starts a new engine)."""
        visit = decisions.latest_visit(run, stage.id)
        # A blocked file at this visit whose answer (retry, goto, skip) already ran is not this stop's answer: a stage
        # blocked by a failed task and retried would otherwise read `retry` as an approval.
        decisions.clear_answered_blocked(run_dir, stage.id, visit)
        if stage.id == wf_mod.ARCHITECTURE_STAGE and not decisions.decision_path(run_dir, stage.id, visit).is_file():
            # #476: the architect's packet is checked, then written as the stop. A bad one is the task's to write again,
            # as an artifact that fails its schema is, and blocks the run once its retries are used.
            packet, check = decisions.decision_packet(
                run_dir / "tasks" / wf_mod.ARCHITECT_TASK / "work" / "packet.json", stage.id)
            gates.record_gates(run_dir, [check], stage=stage.id, task_id=wf_mod.ARCHITECT_TASK)
            result.gates.append(check)
            if packet is None:
                return self._retry_after_gate(run, run_dir, lock, wf, stage, wf_mod.ARCHITECT_TASK, check, result)
            decisions.request(run_dir, stage.id, visit, kind="decision", packet=packet)
        if not decisions.decision_path(run_dir, stage.id, visit).is_file():
            # E2: a feature run's approval page lists the files of its change. A run with no change keeps the plain page.
            change_dir = run.worktree / "openspec" / "changes" / run.request.change if run.request.change else None
            decisions.request(run_dir, stage.id, visit, kind="approval",
                              packet=decisions.approval_packet(stage.id, change_dir))
        outcome = decisions.evaluate(run_dir, stage.id, visit)
        if outcome.status in ("pending", "rejected"):  # a file that does not validate waits, logged as decision_rejected
            self._set_stage(run, stage.id, "awaiting_approval")
            run.status, run.stage = "awaiting_approval", stage.id
            result.attention = run.attention = notify.attention_for(run, now=self.clock.now().isoformat())
            state.write_run(run_dir, run, lock=lock)
            return result
        if outcome.status == "approved":
            self._set_stage(run, stage.id, "done").ended = self.clock.now().isoformat()
            run.status = "running"
            state.write_run(run_dir, run, lock=lock)
            result.finished.append(stage.id)
            return result
        routing = rework.route(run, wf, stage, outcome)
        # The operator's notes go to the stage the run is sent back to, as feedback its workers read (module 8).
        # A human rework saves no pending route: its notes are in the decision file, which the next pass reads again.
        # A question goes back to the packet's stage with the questions as its feedback (module 11, "Not sure").
        text = outcome.notes if outcome.status == "rework" else "Questions about the packet:\n" + "\n".join(
            f"{d}: {q}" for d, q in outcome.questions.items()) + (f"\nNotes: {outcome.notes}" if outcome.notes.strip() else "")
        write = (lambda: rework.human_feedback_doc(
            from_stage=stage.id, to_stage=routing.goto, notes=text, loop=routing.loop,
            max_loops=routing.max)) if outcome.status in ("rework", "question") else None
        return self._route_back(run, run_dir, lock, wf, stage, routing, result, write, save_route=False)

    def _route_back(self, run: Run, run_dir: Path, lock: Lock, wf: Workflow, stage: Stage, routing: rework.Routing,
                    result: TickResult, make_feedback: Callable[[], dict] | None, *, operation: str = FEEDBACK,
                    save_route: bool = True, owners: list[str] | None = None) -> TickResult:
        """Write the feedback record for a rework routing, then apply the routing (module 8). A write that fails with an
        OSError (disk full, permission) is an infrastructure error: three tries with backoff, then the run waits as
        `retrying` and the routing is not applied, so no loop count moves. Any other error, a schema failure for one,
        is not an infrastructure error and raises.

        The route is saved in `pending-route.json` in the run folder before the run waits (`save_route`), so the next
        pass writes the saved record and applies the saved route without running the check again: a gate, join,
        pre-push or red-CI rework is not dropped when that check would now pass (`_resume_route`). A human rework
        saves nothing, because its answer is in the decision file and the next pass reads it again. A save that
        itself fails with an OSError waits the same way, before any record is written, so the next pass works the route
        out again and writes its record for the first time."""
        if not save_route:
            # A human rework saves no route, so a file a gate route left in the folder must not be applied to its wait.
            rework.clear_pending_route(run_dir, lock=lock)
        if routing.action == "goto" and make_feedback is not None:
            doc = make_feedback()
            tasks = owners if owners is not None else self._tasks_of(wf, routing.goto, run_dir, run)
            try:
                if save_route:
                    # Saved before the first record is written (#514): a save that fails leaves no record behind, so the
                    # next pass, which runs the check again and may build a different record, cannot write a second one.
                    self._save_route(run_dir, lock, stage, routing, doc, tasks)
                self._write_feedback(run_dir, doc, tasks, routing.max)
            except FactoryError as e:
                if e.code != "git.network":
                    raise  # a schema failure (config.invalid) is not an infrastructure error
                # route() changed `run` in memory; the run on disk still has the state before the routing.
                return self._wait_on_feedback(state.read_run(run_dir), run_dir, lock, operation, e, result)
            if save_route:
                rework.clear_pending_route(run_dir, lock=lock)  # written: nothing is left to repeat
        return self._apply(run, run_dir, lock, wf, stage, routing, result, owners=owners)

    def _write_feedback(self, run_dir: Path, doc: dict, tasks: list[str], max_loops: int) -> None:
        """Three tries with backoff. The writer skips a task folder that already holds an equal record, so a retry of
        the same write adds nothing. An OSError is an infrastructure error and waits under `git.network`; a new code
        would change section 18."""
        def attempt() -> object:
            try:
                return rework.write_feedback(run_dir, doc, tasks, max_loops=max_loops)
            except OSError as e:
                raise FactoryError("git.network", str(e)) from e

        self._with_backoff(attempt)

    def _save_route(self, run_dir: Path, lock: Lock, stage: Stage, routing: rework.Routing, doc: dict,
                    tasks: list[str]) -> None:
        """Save the pending route with the same three tries as the record write. An OSError is an infrastructure error
        (`git.network`): the caller waits, and no record has been written yet."""
        route = rework.PendingRoute(from_stage=stage.id, goto=routing.goto, reset=list(routing.reset), loop=routing.loop,
                                    max=routing.max, loop_key=routing.key, reason=routing.reason, code=routing.code,
                                    tasks=tasks, feedback=doc)

        def attempt() -> None:
            try:
                rework.save_pending_route(run_dir, route, lock=lock)
            except OSError as e:
                raise FactoryError("git.network", str(e)) from e

        self._with_backoff(attempt)

    def _wait_on_feedback(self, run: Run, run_dir: Path, lock: Lock, operation: str, error: FactoryError,
                          result: TickResult) -> TickResult:
        """Wait for the feedback write to work. When the wait is over and the run is blocked, the saved route goes: a
        person's `factory retry` runs the check again and works the route out from what it finds."""
        self._wait_for_infra(run, run_dir, lock, operation, error, result)
        if state.read_run(run_dir).status == "blocked":
            rework.clear_pending_route(run_dir, lock=lock)
        return result

    def _resume_route(self, run: Run, run_dir: Path, lock: Lock, pending: rework.PendingRoute) -> None:
        """The first step of the pass that repeats a feedback write (module 8, "Errors"): write the saved record, apply
        the saved route as `_apply` does, and delete the file. The check is not run again. The loop count is the saved
        one, so it moves once however many passes it took. If the write fails again the run keeps waiting, with the
        file, until `infra_wait_hours` have passed."""
        operation = self._waiting_on(run) or FEEDBACK
        try:
            self._write_feedback(run_dir, pending.feedback, pending.tasks, pending.max)
        except FactoryError as e:
            if e.code != "git.network":
                raise
            self._wait_on_feedback(run, run_dir, lock, operation, e, TickResult())
            return
        wf = self._load(run.workflow, run)
        routing = rework.apply_pending_route(run, wf, pending)
        rework.infra_recovered(run)
        state.append_event(run_dir, "infra_recovered", operation=operation)
        self._apply(run, run_dir, lock, wf, self._stage_of(wf, pending.from_stage), routing, TickResult())
        rework.clear_pending_route(run_dir, lock=lock)

    def _apply(self, run: Run, run_dir: Path, lock: Lock, wf: Workflow, stage: Stage, routing: rework.Routing,
               result: TickResult, *, owners: list[str] | None = None) -> TickResult:
        if routing.action == "goto":
            run.stage, run.status = routing.goto, "running"
            if owners is not None:
                self._reset_owners(run, run_dir, lock, wf, stage, routing.goto, owners)   # E15: only the routed tracks rerun
                self._reset_tasks(run, run_dir, wf, [s for s in routing.reset if s != routing.goto])
            else:
                self._reset_tasks(run, run_dir, wf, routing.reset)
        elif routing.action == "blocked":
            self._record_block(run, run_dir, routing)
            result.attention = run.attention  # route() set the blocked item with its retry command
        elif routing.action == "aborted":
            state.append_event(run_dir, "run_aborted", reason=routing.reason)
        elif routing.action == "wait":
            self._wait_for_infra(run, run_dir, lock, stage.id, FactoryError("git.network", routing.reason), result)
        # Written after the resets: a crash inside one leaves the run at the failed stage, so the next pass routes again
        # from the start and never joins a branch a half-done reset deleted (#414).
        state.write_run(run_dir, run, lock=lock)
        result.routed_to = routing.goto
        return result

    @staticmethod
    def _record_block(run: Run, run_dir: Path, routing: rework.Routing) -> None:
        """A run the engine blocks logs run_blocked and gets its blocked decision file (module 8: retry, goto, skip, abort)
        at the stage it logs and its open visit. The caller holds the run lock. A file an earlier block's answer already
        applied is replaced, so this block asks again."""
        rework.record_blocked(run_dir, run, routing)
        if not run.stage:  # no stage to name (a skip of the last stage left none): no file under an empty name
            return
        visit = decisions.latest_visit(run, run.stage)
        decisions.clear_answered_blocked(run_dir, run.stage, visit)
        decisions.request(run_dir, run.stage, visit, kind="blocked")

    def _reset_owners(self, run: Run, run_dir: Path, lock: Lock, wf: Workflow, failed: Stage, stage_id: str,
                      owners: list[str]) -> None:
        """E15 (feature-openspec.md 4B.4): reset the owning tasks of the target stage and every task that needs one of
        them, through the chain of `needs` (`rework.tracks_to_rerun`, issue #353): each starts from its dependency's branch,
        so keeping it would join work built on the owner's old branch. Every other task keeps its work.

        When a later stage failed, the target stage's join had passed: its work is on the run branch and its task
        branches are gone (`cleanup_after_join`). A kept task then has no branch left to join, so it is recorded as such
        and the rejoin applies only the reruns. When the target stage's own gate failed, its join was undone and a kept
        task joins again from its branch."""
        stage = next(s for s in wf.stages if s.id == stage_id)
        specs = self._frozen_specs(stage, run_dir, run)
        rerun = set(rework.tracks_to_rerun(owners, {s.id: list(s.needs) for s in specs}))
        needs: dict[str, list[str]] = {}
        for spec in specs:
            if spec.id in rerun:
                needs[spec.id] = list(spec.needs)
                (run_dir / "tasks" / spec.id / "task.json").unlink(missing_ok=True)
            elif failed.id != stage_id and (run_dir / "tasks" / spec.id / "task.json").is_file():
                ts = state.read_task(run_dir, spec.id)
                ts.worktree = None
                state.write_task(run_dir, ts, lock=lock)
        if needs and wf.name != TRIAGE:
            # The owners' old worktrees and branches go, as in a whole-stage reset, so a rerun starts from the run branch.
            gitops.delete_chained_branches(self.repo, self.run_id_of(run_dir), needs)

    def _frozen_specs(self, stage: Stage, run_dir: Path, run: Run) -> list[TaskSpec]:
        """The tasks a stage has now, without freezing a list it has not frozen yet: a reset reads which tasks to clear,
        and must not decide a `languages` or `tracks` list from the branch as it was before the rework (#352)."""
        name = FROZEN_LISTS.get(stage.tasks_from or "")
        if name is None:
            return self._specs(stage, run_dir, run)
        path = run_dir / name
        if not path.is_file():
            return []
        return [_spec_from_doc(doc) for doc in json.loads(path.read_text())]

    def _drop_frozen_list(self, stage: Stage, run_dir: Path) -> None:
        """A reset stage decides its `languages` or `tracks` list again (#351, #352): from the reworked branch, or from
        the plan approved after the rework."""
        name = FROZEN_LISTS.get(stage.tasks_from or "")
        if name is not None:
            (run_dir / name).unlink(missing_ok=True)

    def _reset_tasks(self, run: Run, run_dir: Path, wf: Workflow, stage_ids: list[str]) -> None:
        """Tasks of the stages sent back start again: their task.json goes, so each gets a fresh state. A `languages` or
        `tracks` stage also drops its frozen list, and the list is decided again when the stage next starts, from the
        new changes or the newly approved plan (module 17A, verify wiring; E8)."""
        needs: dict[str, list[str]] = {}
        for sid in stage_ids:
            stage = next(s for s in wf.stages if s.id == sid)
            for spec in self._frozen_specs(stage, run_dir, run):
                needs[spec.id] = list(spec.needs)
                (run_dir / "tasks" / spec.id / "task.json").unlink(missing_ok=True)
        if stage_ids and wf.name != TRIAGE:
            # The old task worktrees and branches go, dependents first, so the next attempt starts from the run branch.
            gitops.delete_chained_branches(self.repo, self.run_id_of(run_dir), {t: n for t, n in needs.items()})
        for sid in stage_ids:
            # Last, so a reset that fails at the branches still finds which task branches to delete when it runs again.
            self._drop_frozen_list(next(s for s in wf.stages if s.id == sid), run_dir)

    @staticmethod
    def run_id_of(run_dir: Path) -> str:
        return run_dir.name

    # ---- finish ----------------------------------------------------------------------------------------------------

    def _finish(self, run: Run, run_dir: Path, lock: Lock, result: TickResult) -> TickResult:
        """Every stage is done: write the summary and deliver through the sink. A run with a pull request then waits at
        its merge review and ends only when GitHub merges or closes the pull request; any other sink ends the run."""
        opening = run.pr is None and delivery.sink_of(run) in ("pull_request", "doc")
        if opening:  # the verdict is in the pull request body from the start (owner decision D1, 2026-11-21)
            self._write_adr(run, run_dir)  # before the verdict and the summary, so both see the ADR in the diff (#510)
            delivery.evaluate_merge(run_dir, self.cfg, changed=delivery.changed_since_base(run, self.cfg), ci="pending")
        self._record_plugins_off(run, run_dir)
        summary.render_summary(run_dir, usage_mod.summarize([run_dir]), base=(self.cfg.repo or {}).get("base_branch", "main"),
                               delivering=True)
        reviewers_pending = self._waiting_on(run) == REVIEWERS  # the pull request is open; its reviewers are not asked yet
        try:
            if run.pr is not None:  # back from a red-CI rework: the fix commits must reach the open pull request
                gitops.push(run.worktree, run.pr.head)
            # Read who opens the pull request before anything is opened: if the read fails, no pull request exists yet
            # and the run stays where it was, so the next pass can try again.
            opener = self._with_backoff(self.prs.current_user) if opening or reviewers_pending else None
            sink = self._with_backoff(lambda: delivery.write_sink(run_dir, self.cfg, tracker=self.tracker, prs=self.prs))
        except FactoryError as e:
            if e.code == "git.hook_failed":
                # A repo pre-push hook refused the push: rework, with the hook's output in the feedback (module 8, 17A).
                return self._push_hook_failed(run, run_dir, lock, e, result)
            if rework.classify(e) != "transient":
                raise
            return self._wait_for_infra(run, run_dir, lock, DELIVER, e, result)
        if sink.pr is not None:
            # Recorded before its reviewers are asked: a failed request leaves the pull request in run.json, so the next
            # pass asks again and never opens a second pull request.
            run.pr = sink.pr
            if (opening or reviewers_pending) and not self._ask_reviewers(run, run_dir, lock, opener, result):
                return result
            if run.infra_wait is not None:  # the waited-on operation got through: the wait is over (infra_recovered)
                operation = self._waiting_on(run)
                rework.infra_recovered(run)
                state.append_event(run_dir, "infra_recovered", operation=operation)
            run.status = "awaiting_approval"
            result.attention = run.attention = notify.attention_for(run, now=self.clock.now().isoformat())
            state.write_run(run_dir, run, lock=lock)
            return result
        run.status = "done"
        state.write_run(run_dir, run, lock=lock)
        state.append_event(run_dir, "run_done", sink=sink.sink, target=sink.target)
        return result

    @staticmethod
    def _write_adr(run: Run, run_dir: Path) -> None:
        """Commit the ADR of an approved architecture decision to the run's branch, so the pull request carries it (#510).
        A decision whose packet or choices changed after the answer gives none, as it gives the builders no choice line.
        A repeat writes the same text, so `write_adr` stages nothing and adds no second commit."""
        if run.branch is None or delivery.sink_of(run) != "pull_request":
            return
        visit = decisions.latest_visit(run, wf_mod.ARCHITECTURE_STAGE)
        if decisions.chosen_lines(decisions.try_read(decisions.decision_path(run_dir, wf_mod.ARCHITECTURE_STAGE, visit))):
            delivery.write_adr(run_dir, run.worktree)

    def _record_plugins_off(self, run: Run, run_dir: Path) -> None:
        """A `plugin_off` event for each plugin that names the run's workflow and is off, with the reason, so the summary
        can say why (module 5 Safety (b)). Delivery may run more than once, so a reason already recorded is not repeated."""
        seen = {(e.data.get("plugin"), e.data.get("reason")) for e in state.read_events(run_dir) if e.type == "plugin_off"}
        for name, reason in plugins.off_plugins(self.repo, self.cfg, run.workflow or ""):
            if (name, reason) not in seen:
                state.append_event(run_dir, "plugin_off", plugin=name, reason=reason)

    def _ask_reviewers(self, run: Run, run_dir: Path, lock: Lock, opener: str | None, result: TickResult) -> bool:
        """Ask the run's reviewers, with backoff. False when GitHub stayed down: the run now waits as `retrying`."""
        reviewers = delivery.reviewers_for(run, pr_author=opener)
        try:
            self._with_backoff(lambda: self.prs.request_reviewers(run.pr, reviewers))
        except FactoryError as e:
            if rework.classify(e) != "transient":
                raise
            self._wait_for_infra(run, run_dir, lock, REVIEWERS, e, result)
            return False
        return True

    def _with_backoff(self, call):
        """An infrastructure call with the module 8 retries: three tries, waits of 5 s and 30 s, on a transient error."""
        return rework.with_backoff(call, clock=self.clock)

    def _wait_for_infra(self, run: Run, run_dir: Path, lock: Lock, operation: str, error: FactoryError,
                        result: TickResult) -> TickResult:
        """Three tries of an infrastructure call failed (module 8). The first failure starts the wait: the run is
        `retrying`, with the operation and the start time in run.json. A later pass that fails again keeps that start
        time, and blocks the run once `infra_wait_hours` have passed. The lock is released when the pass returns."""
        if run.infra_wait is None:
            rework.start_infra_wait(run, operation=operation, error=error, clock=self.clock)
            state.append_event(run_dir, "infra_waiting", operation=operation, since=run.infra_wait.since,
                               error=error.message)
        else:
            hours = float((self.cfg.repo or {}).get("infra_wait_hours", 6))
            routing = rework.infra_tick(run, operation=operation, error=error, clock=self.clock, wait_hours=hours)
            if routing.action == "blocked":
                self._record_block(run, run_dir, routing)
                result.attention = run.attention
            else:
                run.status = "retrying"  # _drive set it to running for this pass; it waits again until the next tick
        state.write_run(run_dir, run, lock=lock)
        return result

    @staticmethod
    def _waiting_on(run: Run) -> str | None:
        """The operation a retrying run waits on: the words before the colon in infra_wait.last_error."""
        return run.infra_wait.last_error.split(": ", 1)[0] if run.infra_wait is not None else None

    def _push_hook_failed(self, run: Run, run_dir: Path, lock: Lock, error: FactoryError, result: TickResult) -> TickResult:
        """A repo pre-push hook stopped the push at delivery. It routes like a failed gate on the last blocking stage:
        that stage's on_fail edge, with the hook output in the feedback record (module 8). Nothing reached the remote."""
        wf = self._load(run.workflow, run)
        stage = _last_blocking_stage(wf)
        failed = rework.hook_failure_result(error)
        routing = rework.route(run, wf, stage, rework.classify(failed))
        return self._route_back(run, run_dir, lock, wf, stage, routing, result, lambda: rework.feedback_doc(
            from_stage=stage.id, to_stage=routing.goto, result=failed, loop=routing.loop, max_loops=routing.max))

    def _merge_review(self, run: Run, run_dir: Path, lock: Lock, result: TickResult) -> TickResult:
        """Read the run's pull request (module 13, watch_pr). Merged ends the run and removes its worktree, closed aborts
        it, red CI goes back through the last blocking stage's on_fail edge, and anything else leaves the run waiting."""
        try:
            pr = delivery.watch_pr(run_dir, self.prs)
        except FactoryError as e:
            if e.kind == "transient":
                return result  # GitHub is unreachable; the next tick reads it again
            raise
        if pr.state == "merged":
            run.status, run.attention = "done", None
            state.write_run(run_dir, run, lock=lock)
            state.append_event(run_dir, "run_done", sink="pull_request", target=run.pr.url)
            housekeeping.cleanup_after_merge(self.repo, self.cfg, run)
        elif pr.state == "closed":
            run.status, run.attention = "aborted", None
            state.write_run(run_dir, run, lock=lock)
            state.append_event(run_dir, "run_aborted", reason=f"pull request #{run.pr.number} was closed without a merge")
        elif pr.ci == "red":
            wf = self._load(run.workflow, run)
            stage = _last_blocking_stage(wf)
            failed = GateResult(passed=False, gate="ci", code="gate.ci_red", output_tail=pr.checks_output, details={})
            routing = rework.route_red_ci(run, wf, stage)
            return self._route_back(run, run_dir, lock, wf, stage, routing, result, lambda: rework.feedback_doc(
                from_stage=stage.id, to_stage=routing.goto, result=failed, loop=routing.loop, max_loops=routing.max),
                operation=FEEDBACK_CI)
        elif pr.ci == "green" and not delivery.green_check_done(run_dir):
            self._merge_at_green(run, run_dir)
        return result

    def _merge_at_green(self, run: Run, run_dir: Path) -> None:
        """The first green read: check the merge rules again, and ask GitHub to merge only when every rule passes. A
        merge that branch protection refuses leaves the run waiting for a person, with the refusal in the events."""
        decision = delivery.evaluate_merge(run_dir, self.cfg, changed=delivery.changed_since_base(run, self.cfg),
                                           ci="green")
        verdict = "Auto-merge: every rule passed" if decision.auto else f"Human review: {decision.reason}"
        self.prs.comment(run.pr, f"Merge check with CI green: {verdict}")
        if not decision.auto:
            return  # reviewers were asked when the pull request opened
        try:
            delivery.merge_or_request_review(run.pr, decision, self.prs,
                                             delivery.reviewers_for(run, pr_author=self.prs.current_user()))
        except FactoryError as e:
            if e.code != "delivery.merge_blocked":
                raise
            state.append_event(run_dir, "merge_blocked", pr=run.pr.number, reason=e.message)

    # ---- helpers ---------------------------------------------------------------------------------------------------

    def _run_dir(self, run_id: str) -> Path:
        ref = state.find_run(self.home, run_id)
        if ref is None:
            raise FactoryError("config.invalid", f"no run named {run_id!r} in {self.home}", hint="check the run id")
        return ref.run_dir

    def _load(self, name: str, run: Run | None = None) -> Workflow:
        """Load a workflow. A run reads the config of its own kit snapshot, not the live checkout (module 3)."""
        kit = self.home / "kits" / run.kit_hash if run and run.kit_hash else None
        # A snapshot with no committed .factory/config has no such folder: the run then has no overrides, not the checkout's.
        root = kit / ".factory" / "config" if kit and kit.is_dir() else None
        wf = wf_mod.load_workflow(self.repo, self.cfg, name, config_root=root)
        return wf_mod.with_architecture_stage(wf) if run is not None and self._asks_architecture(run, wf) else wf

    @staticmethod
    def _asks_architecture(run: Run, wf: Workflow) -> bool:
        """A feature run whose request was labelled `architecture` when it was created stops for the owner's choice
        (#476). The request is the one the run started with, so a label added later changes nothing. A run that started
        a workflow stage with no architecture stop (one an older engine began) keeps going without one."""
        if wf.type != "feature" or not triage.asks_architecture(run.request):
            return False
        started = {s.id for s in run.stages}
        return wf_mod.ARCHITECTURE_STAGE in started or started <= {"triage"}
