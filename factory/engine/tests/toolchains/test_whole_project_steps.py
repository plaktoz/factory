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


def _argv(tmp_path, monkeypatch, files: dict, step: str, changed: list[str]) -> list[str]:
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
    assert res.ok and res.files == changed
    return seen["argv"]


@pytest.mark.parametrize("files, changed, tails", WHOLE_PROJECT, ids=["gradle", "maven", "dotnet"])
@pytest.mark.parametrize("step", ["format_check", "lint"])
def test_a_whole_project_check_step_gets_no_file_arguments(tmp_path, monkeypatch, step, files, changed, tails):
    argv = _argv(tmp_path, monkeypatch, files, step, [changed])
    assert not any(Path(changed).name in a for a in argv), argv
    assert argv[-len(tails[step]):] == tails[step]


@pytest.mark.parametrize("step", ["format_check", "lint"])
def test_a_per_file_tool_still_gets_the_changed_files(tmp_path, monkeypatch, step):
    argv = _argv(tmp_path, monkeypatch, {"pyproject.toml": "[project]\n"}, step, ["a.py", "sub/b.py"])
    assert argv[-2:] == ["a.py", "sub/b.py"]
