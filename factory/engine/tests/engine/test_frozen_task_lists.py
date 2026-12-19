"""Issues #350, #351 and #352: a frozen task list (tracks.json, languages.json) rebuilds every TaskSpec field, and a
reset of its stage removes it, so the stage decides its tasks again from the reworked plan or branch."""

import dataclasses
import json

import pytest

from factory_engine import decisions as D
from factory_engine import state
from factory_engine.adapters.worker.fake import ok
from factory_engine.engine import LANGUAGES_FILE, TRACKS_FILE, _spec_from_doc, _spec_to_doc
from factory_engine.types import GateSpec, HelperPolicy, RunSpec, TaskSpec

from engine_helpers import TRIAGE_JSON
from test_tracks_stage import PLAN, WORKFLOW, _request_naming_a_change


def _every_field_set() -> TaskSpec:
    """A TaskSpec with every field away from its default, so a field the freeze drops shows as a difference."""
    return TaskSpec(id="contract", skill="implement", cmd=["make", "x"], run=RunSpec(script="s.sh", python=None, args=["-v"]),
                    scope=["api/**"], deny=["secrets/**"], needs=["plan"],
                    helpers=HelperPolicy("auto", 2, ["by file"], 9), out="artifact.json", timeout_minutes=41, retries=2,
                    model="opus-probe", when={"changed": ["api/**"]}, max_interruptions=5,
                    network_domains=["example.org"], network_mach=["com.apple.trustd"], network_local_binding=True,
                    gate=[GateSpec(kind="cmd", cmd=["make", "check"], check=None, schema=None, args={"a": 1}, skippable=True)])


def test_a_frozen_task_spec_rebuilds_equal_to_the_original_on_every_field():
    spec = _every_field_set()
    for f in dataclasses.fields(TaskSpec):
        default = f.default if f.default is not dataclasses.MISSING else (
            f.default_factory() if f.default_factory is not dataclasses.MISSING else object())
        assert getattr(spec, f.name) != default, f"set {f.name} in _every_field_set, so its round trip is tested"
    assert _spec_from_doc(json.loads(json.dumps(_spec_to_doc(spec)))) == spec


def _answer_plan(run_dir, choice):
    run = state.read_run(run_dir)
    visit = D.latest_visit(run, "plan")
    doc = D.read_decision(run_dir, "plan", visit)
    D.record(run_dir, "plan", visit, packet_sha=doc["packet"]["sha"],
             choices={d["id"]: choice for d in doc["packet"]["decisions"]}, notes="Only the backend track.",
             by="owner", channel="cli")


def _approve_plan(eng, run_dir, plan_text):
    """The approved plan is merged into the run's worktree before the run reads it (E4), then the owner approves."""
    run = state.read_run(run_dir)
    plan_dir = run.worktree / "openspec" / "changes" / "add-csv-export"
    plan_dir.mkdir(parents=True, exist_ok=True)
    (plan_dir / "tasks.md").write_text(plan_text)
    _answer_plan(run_dir, "approve")


def _tracks_run(new_run, engine, repo, contract_runbook, workflow=WORKFLOW):
    run_dir = new_run(_request_naming_a_change())
    rb = repo / ".factory" / "config" / "runbooks"
    rb.mkdir(parents=True, exist_ok=True)
    (rb / "contract.yaml").write_text(contract_runbook)
    (rb / "backend.yaml").write_text('description: "Server work."\nskill: implement\nscope: [services/api/**]\n')
    wf = repo / ".factory" / "config" / "workflows"
    wf.mkdir(parents=True, exist_ok=True)
    (wf / "chore.yaml").write_text(workflow)
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    script = {"rules": [ok(work("rules", "triage.json"))], "plan": [ok(work("plan", "tasks.md"))] * 3,
              "contract": [ok(work("contract", "artifact.json"))] * 3, "backend": [ok(work("backend", "artifact.json"))] * 3}
    writes = {"rules": {"triage.json": TRIAGE_JSON}, "plan": {"tasks.md": PLAN},
              "contract": {"artifact.json": "{}"}, "backend": {"artifact.json": "{}"}}
    eng, worker = engine(script, writes)
    eng.run(["bump-q1w2e"])
    eng.run(["bump-q1w2e"])
    return run_dir, eng, worker


def test_a_track_task_reaches_its_worker_with_the_runbook_skill_and_model(new_run, engine, repo):
    run_dir, eng, worker = _tracks_run(new_run, engine, repo,
                                       'description: "Contract."\nskill: implement\nmodel: opus-probe\nscope: [api/**]\n')
    _approve_plan(eng, run_dir, PLAN)
    eng.run(["bump-q1w2e"])
    seen = {c.task_id: (c.skill and c.skill.name, c.model) for c in worker.started if c.task_id in ("contract", "backend")}
    assert seen["contract"] == ("implement", "opus-probe")
    assert seen["backend"][0] == "implement"


def test_a_reset_that_covers_a_tracks_stage_removes_its_frozen_list(new_run, engine, repo):
    run_dir, eng, worker = _tracks_run(new_run, engine, repo, 'description: "C."\nskill: implement\nscope: [api/**]\n')
    _approve_plan(eng, run_dir, PLAN)
    eng.run(["bump-q1w2e"])
    assert (run_dir / TRACKS_FILE).is_file()
    run = state.read_run(run_dir)
    eng._reset_tasks(run, run_dir, eng._load(run.workflow, run), ["plan", "build"])
    assert not (run_dir / TRACKS_FILE).exists()
    assert not (run_dir / "tasks" / "contract" / "task.json").exists()


REWORK_WORKFLOW = WORKFLOW + """    gate: [{cmd: ["check-build"]}]
    on_fail: {goto: plan, max: 2}
"""


def _fails_once():
    """A gate runner whose first run fails and every later run passes, so build goes back to plan once."""
    calls = []

    def runner(argv, ctx):
        calls.append(argv)
        return (1, "build check failed") if len(calls) == 1 else (0, "ok")
    return runner


def test_a_reworked_plan_builds_only_the_tracks_it_now_names(new_run, engine, repo):
    """#351: build freezes tracks A and B, its gate routes back to plan, the plan is rewritten with B only and approved:
    build then starts only B."""
    run_dir, eng, worker = _tracks_run(new_run, engine, repo, 'description: "C."\nskill: implement\nscope: [api/**]\n',
                                       workflow=REWORK_WORKFLOW)
    from factory_engine import gates
    _approve_plan(eng, run_dir, PLAN)
    with gates.use_command_runner(_fails_once()):
        eng.run(["bump-q1w2e"])   # build runs both tracks, its gate fails once and routes back to plan
        assert [c.task_id for c in worker.started].count("contract") == 1
        run = state.read_run(run_dir)
        assert run.stage == "plan" and not (run_dir / TRACKS_FILE).exists()
        eng.run(["bump-q1w2e"])   # the plan reruns and stops at its approval again
        before = len(worker.started)
        _approve_plan(eng, run_dir, "## 1. Backend (runbook: backend)\n- [ ] 1.1 Add the renderer (scenario: CSV flag)\n")
        eng.run(["bump-q1w2e"])
    assert [d["id"] for d in json.loads((run_dir / TRACKS_FILE).read_text())] == ["backend"]
    assert [c.task_id for c in worker.started[before:] if c.task_id in ("contract", "backend")] == ["backend"]


def test_a_running_tracks_stage_keeps_its_list_when_tasks_md_changes(new_run, engine, repo):
    run_dir, eng, worker = _tracks_run(new_run, engine, repo, 'description: "C."\nskill: implement\nscope: [api/**]\n')
    _approve_plan(eng, run_dir, PLAN)
    run = state.read_run(run_dir)
    stage = next(s for s in eng._load(run.workflow, run).stages if s.id == "build")
    first = [s.id for s in eng._specs(stage, run_dir, run)]
    (run.worktree / "openspec" / "changes" / "add-csv-export" / "tasks.md").write_text(
        "## 1. Backend (runbook: backend)\n- [ ] 1.1 x (scenario: CSV flag)\n")
    assert [s.id for s in eng._specs(stage, run_dir, run)] == first == ["contract", "backend"]


@pytest.fixture
def stub_formatters(tmp_path, monkeypatch):
    """The implement stage formats changed files with each profile's formatter; a stub `mvn`, `npx` and `ruff` stand in,
    as in test_verify_languages.py."""
    import os
    import stat
    bins = tmp_path / "bin"
    bins.mkdir()
    for name in ("mvn", "npx", "ruff"):
        b = bins / name
        b.write_text("#!/bin/sh\nexit 0\n")
        b.chmod(b.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{bins}{os.pathsep}{os.environ['PATH']}")


JUNIT_PASS = '<testsuite><testcase name="a"/><testcase name="b"/></testsuite>'


def test_a_rework_decides_the_language_tasks_again_from_the_reworked_branch(new_run, engine, stub_formatters):
    """#352: the first verify froze [test-python] and its gate failed; verify routes back to implement, the rework adds a
    TypeScript file, and the second verify runs test-python and test-typescript, with a new verify_languages event."""
    from factory_engine import gates
    from test_verify_languages import WORKFLOW as VERIFY_WORKFLOW
    run_dir = new_run()
    work = lambda t, n: run_dir / "tasks" / t / "work" / n  # noqa: E731
    script = {"rules": [ok(work("rules", "triage.json"))], "change": [ok(work("change", "change.json"))] * 2,
              "test-python": [ok(work("test-python", "test.junit.xml"))] * 2,
              "test-typescript": [ok(work("test-typescript", "test.junit.xml"))]}
    writes = {"rules": {"triage.json": TRIAGE_JSON}, "change": {"change.json": "{}"},
              "test-python": {"test.junit.xml": JUNIT_PASS}, "test-typescript": {"test.junit.xml": JUNIT_PASS}}
    eng, worker = engine(script, writes)
    changes = []
    real_start = worker.start

    def start(ctx, conf, log):
        if ctx.task_id == "change":
            changes.append(1)
            files = {"pyproject.toml": "[project]\nname = 'p'\n", "services/api.py": "x = 2\n"}
            if len(changes) == 2:   # the rework adds TypeScript
                files.update({"package.json": "{}", "web/app.ts": "export const a = 1;\n"})
            for rel, text in files.items():
                (ctx.worktree / rel).parent.mkdir(parents=True, exist_ok=True)
                (ctx.worktree / rel).write_text(text)
        return real_start(ctx, conf, log)

    worker.start = start
    wf_dir = eng.repo / ".factory" / "config" / "workflows"
    wf_dir.mkdir(parents=True)
    workflow = VERIFY_WORKFLOW.replace("    gate: [{schema: test-report}]\n",
                                       "    gate: [{schema: test-report}, {cmd: [check-verify]}]\n")
    assert workflow != VERIFY_WORKFLOW
    (wf_dir / "chore.yaml").write_text(workflow)
    with gates.use_command_runner(_fails_once()):
        eng.run(["bump-q1w2e"])
    decided = [e.data["tasks"] for e in state.read_events(run_dir) if e.type == "verify_languages"]
    assert decided == [["test-python"], ["test-python", "test-typescript"]]
    started = [c.task_id for c in worker.started if c.task_id.startswith("test-")]
    assert started == ["test-python", "test-python", "test-typescript"]


def test_a_reset_of_a_languages_stage_leaves_no_frozen_list(new_run, engine, stub_formatters):
    from test_verify_languages import _run
    run_dir, worker = _run(new_run, engine, {"pyproject.toml": "[project]\nname = 'p'\n", "services/api.py": "x = 2\n"},
                           test_tasks=("test-python",))
    assert (run_dir / LANGUAGES_FILE).is_file()
    eng, _ = engine({}, {})
    run = state.read_run(run_dir)
    eng._reset_tasks(run, run_dir, eng._load(run.workflow, run), ["implement", "verify"])
    assert not (run_dir / LANGUAGES_FILE).exists()


def test_a_tracks_json_frozen_by_an_older_engine_is_an_error_that_names_the_fix(new_run, engine, repo):
    """#350 edge case: an old tracks.json has no skill key. It is not run as tracks with no skill, and the list is not
    changed under the stage: reading it is an error that names the way back (a goto to plan drops it)."""
    from factory_engine.errors import FactoryError
    from factory_engine.workflow import expand_tracks
    run_dir, eng, worker = _tracks_run(new_run, engine, repo, 'description: "C."\nskill: implement\nscope: [api/**]\n')
    _approve_plan(eng, run_dir, PLAN)
    old = [{k: v for k, v in _spec_to_doc(s).items() if k not in ("skill", "model", "when", "gate", "run")}
           for s in expand_tracks(repo, eng.cfg, PLAN)]
    (run_dir / TRACKS_FILE).write_text(json.dumps(old))
    run = state.read_run(run_dir)
    stage = next(s for s in eng._load(run.workflow, run).stages if s.id == "build")
    with pytest.raises(FactoryError) as e:
        eng._specs(stage, run_dir, run)
    assert "older engine" in str(e.value) and str(run_dir / TRACKS_FILE) in (e.value.hint or "")
    assert json.loads((run_dir / TRACKS_FILE).read_text()) == old   # nothing was rewritten on the read
    assert not [c for c in worker.started if c.task_id in ("contract", "backend")]
    # The hint works on a running run: delete the file, and the next tick builds full tracks from the approved plan.
    (run_dir / TRACKS_FILE).unlink()
    eng.run(["bump-q1w2e"])
    assert {c.task_id: c.skill and c.skill.name for c in worker.started if c.task_id in ("contract", "backend")} == {
        "contract": "implement", "backend": "implement"}


def test_a_rework_that_keeps_the_plan_rebuilds_the_same_tracks_from_the_ticked_plan(new_run, engine, repo):
    """Review finding: a reset that covers build but not plan re-expands from the run's tasks.md, which the engine has
    ticked for each passed track (E13). The ticked plan names the same tracks, with the same needs and scope."""
    from factory_engine.tracks import tick_track_on_pass
    run_dir, eng, worker = _tracks_run(new_run, engine, repo, 'description: "C."\nskill: implement\nscope: [api/**]\n')
    _approve_plan(eng, run_dir, PLAN)
    eng.run(["bump-q1w2e"])
    run = state.read_run(run_dir)
    stage = next(s for s in eng._load(run.workflow, run).stages if s.id == "build")
    before = eng._specs(stage, run_dir, run)
    plan = run.worktree / "openspec" / "changes" / "add-csv-export" / "tasks.md"
    for track in ("contract", "backend"):
        tick_track_on_pass(plan, track)
    assert "- [x]" in plan.read_text()
    eng._reset_tasks(run, run_dir, eng._load(run.workflow, run), ["build"])
    assert eng._specs(stage, run_dir, run) == before
