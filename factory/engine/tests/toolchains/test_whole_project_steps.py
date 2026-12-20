"""Issue #409: `gradlew`, `mvn` and `dotnet` check a whole project and read a file argument as something else (a Gradle
task, a Maven phase, a second workspace), so the lint-clean gate's changed files must not reach their argv."""

import shlex
import subprocess
from pathlib import Path

import pytest

from factory_engine import toolchains
from factory_engine.adapters.worker import sandbox

from test_toolchains import CFG, fixture

WHOLE_PROJECT = [
    ({"build.gradle": "", "gradlew": "#!/bin/sh\n"}, "src/main/java/probe/A.java",
     {"format_check": ["spotlessCheck"], "lint": ["checkstyleMain"]}),
    ({"pom.xml": "<project/>"}, "src/main/java/probe/A.java",
     {"format_check": ["-q", "spotless:check"], "lint": ["-q", "checkstyle:check"]}),
    ({"App.csproj": "<Project/>"}, "Program.cs",
     {"format_check": ["format", "--verify-no-changes"], "lint": ["format", "--verify-no-changes"]}),
]


def _argv(tmp_path, monkeypatch, files: dict, step: str, changed: list[str], *, whole: bool) -> list[str]:
    monkeypatch.setenv("FACTORY_HOME", str(tmp_path / "home"))
    wt = fixture(tmp_path, {**files, **{f: "x\n" for f in changed}})
    tc = toolchains.detect(wt, CFG)[0]
    monkeypatch.setattr(sandbox, "require_srt", lambda: "/usr/bin/true")
    monkeypatch.setattr(toolchains, "find_tool", lambda root, name: f"/bin/{name}")
    seen = {}

    def fake_run(argv, **kw):
        seen["argv"] = shlex.split(argv[argv.index("-c") + 1])  # the step's own argv inside srt
        return subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr(toolchains.subprocess, "run", fake_run)
    res = toolchains.run_step(tc, step, wt, files=changed, log=tmp_path / "step.log")
    # A whole-project step was given no files, so it reports none (the task_formatted event reads this).
    assert res.ok and res.files == ([] if whole else changed)
    return seen["argv"]


@pytest.mark.parametrize("files, changed, tails", WHOLE_PROJECT, ids=["gradle", "maven", "dotnet"])
@pytest.mark.parametrize("step", ["format_check", "lint"])
def test_a_whole_project_check_step_gets_no_file_arguments(tmp_path, monkeypatch, step, files, changed, tails):
    argv = _argv(tmp_path, monkeypatch, files, step, [changed], whole=True)
    assert not any(Path(changed).name in a for a in argv), argv
    assert argv[-len(tails[step]):] == tails[step]


@pytest.mark.parametrize("step", ["format_check", "lint"])
def test_a_per_file_tool_still_gets_the_changed_files(tmp_path, monkeypatch, step):
    argv = _argv(tmp_path, monkeypatch, {"pyproject.toml": "[project]\n"}, step, ["a.py", "sub/b.py"], whole=False)
    assert argv[-2:] == ["a.py", "sub/b.py"]


def _gate(tmp_path, monkeypatch, output: str, changed: str = "src/main/java/probe/A.java"):
    """lint-clean on a Gradle project whose task changed `changed`, with checkstyle failing and printing `output`."""
    monkeypatch.setenv("FACTORY_HOME", str(tmp_path / "home"))
    wt = fixture(tmp_path, {"build.gradle": "", "gradlew": "#!/bin/sh\n", changed: "x\n"})
    monkeypatch.setattr(toolchains.gitops, "task_changed_files", lambda worktree, base: [changed])
    monkeypatch.setattr(toolchains, "run_step", lambda tc, step, w, files, log: toolchains.StepResult(
        step, 1 if step == "lint" else 0, step != "lint", None, output.format(wt=tc.root) if step == "lint" else "", files))
    ctx = toolchains.GateContext(run=None, stage="implement", task_id="t", worktree=wt, task_dir=None, artifact=None,
                                 task_base="base", scope=[], deny=[], cfg=CFG)
    return toolchains.check_lint_clean(toolchains.GateSpec(kind="check", cmd=None, check="lint-clean", schema=None,
                                                           args={}), ctx), wt


def test_a_whole_project_finding_only_in_an_untouched_file_does_not_fail_the_gate(tmp_path, monkeypatch):
    """#248 holds for whole-project tools too: the task did not cause an error in a file it did not change, and its
    rework could not fix it (scope)."""
    res, _ = _gate(tmp_path, monkeypatch, "[ant:checkstyle] [ERROR] {wt}/src/main/java/probe/B.java:3: x. [EmptyBlock]")
    assert res.passed, res.output_tail


def test_a_whole_project_finding_in_a_changed_file_fails_the_gate_and_names_only_that_file(tmp_path, monkeypatch):
    out = ("[ant:checkstyle] [ERROR] {wt}/src/main/java/probe/A.java:4:2: Must have at least one statement. [EmptyBlock]\n"
           "[ant:checkstyle] [ERROR] {wt}/src/main/java/probe/B.java:3: x. [EmptyBlock]")
    res, _ = _gate(tmp_path, monkeypatch, out)
    assert not res.passed
    assert [(f["file"], f["rule"]) for f in res.details["findings"]] == [("src/main/java/probe/A.java", "EmptyBlock")]
    assert "B.java" not in res.output_tail


def test_a_whole_project_failure_that_names_no_file_still_fails_the_gate(tmp_path, monkeypatch):
    res, _ = _gate(tmp_path, monkeypatch, "FAILURE: Build failed with an exception.")
    assert not res.passed and "Build failed" in res.output_tail
