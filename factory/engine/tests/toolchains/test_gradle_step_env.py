"""Issue #373: the Gradle format, format_check, lint and build steps get the same JAVA_HOME and GRADLE_USER_HOME set-up
as the Gradle test step, so they can run under srt. Under srt the macOS `java` stub finds no runtime, and Gradle cannot
write `~/.gradle`. run_step gives each step a folder it may write, as FACTORY_TASK_DIR, the name a `cmd` task gets."""

import json
import os
import subprocess
from pathlib import Path

import pytest
import yaml

from factory_engine import toolchains
from factory_engine.adapters.worker import sandbox
from factory_engine.errors import FactoryError

from test_toolchains import CFG, fixture

KIT = Path(toolchains.__file__).resolve().parents[2] / "languages"
BUILD_TOOL_STEPS = ("format", "format_check", "lint", "build")
HOMEBREW_JDK = "/opt/homebrew/opt/openjdk/libexec/openjdk.jdk/Contents/Home"


def _gradle_variant() -> dict:
    return yaml.safe_load((KIT / "java.yaml").read_text())["variants"]["gradle"]


def _gradlew_env_seen(tmp_path: Path, argv: list[str], **preset: str) -> dict:
    """Run a profile argv with a gradlew that records its arguments and the two variables, and return them."""
    wt = tmp_path / "wt"
    wt.mkdir(exist_ok=True)
    task = tmp_path / "task"
    task.mkdir(exist_ok=True)
    seen = task / "seen.json"
    (wt / "gradlew").write_text("#!/bin/sh\nexec python3 -c 'import json,os,sys; json.dump({\"args\": sys.argv[1:], "
                                "\"JAVA_HOME\": os.environ.get(\"JAVA_HOME\"), \"GRADLE_USER_HOME\": "
                                f"os.environ.get(\"GRADLE_USER_HOME\")}}, open(\"{seen}\", \"w\"))' \"$@\"\n")
    (wt / "gradlew").chmod(0o755)
    env = {k: v for k, v in os.environ.items() if k not in ("JAVA_HOME", "GRADLE_USER_HOME")}
    env.update(FACTORY_TASK_DIR=str(task), **preset)
    r = subprocess.run(argv, cwd=wt, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    return json.loads(seen.read_text())


@pytest.mark.parametrize("step", BUILD_TOOL_STEPS)
def test_each_gradle_build_tool_step_sets_java_home_and_gradle_user_home_as_the_test_step_does(tmp_path, step):
    v = _gradle_variant()
    seen = _gradlew_env_seen(tmp_path, v[step])
    test_seen = _gradlew_env_seen(tmp_path, v["test"])
    assert seen["JAVA_HOME"] == test_seen["JAVA_HOME"] == HOMEBREW_JDK
    assert seen["GRADLE_USER_HOME"] == test_seen["GRADLE_USER_HOME"] == str(tmp_path / "task" / "cache" / "gradle")
    task = {"format": "spotlessApply", "format_check": "spotlessCheck", "lint": "checkstyleMain", "build": "assemble"}[step]
    assert seen["args"] == ["--no-daemon", task]


@pytest.mark.parametrize("step", BUILD_TOOL_STEPS)
def test_a_gradle_build_tool_step_keeps_a_java_home_and_gradle_user_home_already_set(tmp_path, step):
    seen = _gradlew_env_seen(tmp_path, _gradle_variant()[step], JAVA_HOME="/custom/jdk", GRADLE_USER_HOME="/custom/gradle")
    assert (seen["JAVA_HOME"], seen["GRADLE_USER_HOME"]) == ("/custom/jdk", "/custom/gradle")


def test_the_gradle_wrapper_passes_its_other_arguments_on_to_gradlew(tmp_path):
    """Pass-through only. Gradle reads a file argument as a task name, so this is not a right way to lint files: that
    gate defect is #409."""
    seen = _gradlew_env_seen(tmp_path, _gradle_variant()["lint"] + ["src/A.java"])
    assert seen["args"] == ["--no-daemon", "checkstyleMain", "src/A.java"]


@pytest.mark.parametrize("step", BUILD_TOOL_STEPS)
def test_a_gradle_wrapper_leaves_java_home_unset_when_the_default_jdk_folder_is_missing(tmp_path, step):
    """On Linux, or a Mac with no Homebrew JDK, a JAVA_HOME pointing nowhere would break a `java` that PATH finds. The
    wrapper's code runs with `os.path.isdir` answering no for the Homebrew folder."""
    for code in (_gradle_variant()[step][2], _gradle_variant()["test"][2]):
        seen = tmp_path / "seen.json"
        prelude = ("import os, json, subprocess\n"
                   "real_isdir = os.path.isdir\n"
                   f"os.path.isdir = lambda p: False if p == {HOMEBREW_JDK!r} else real_isdir(p)\n"
                   "subprocess.call = lambda a, env=None: json.dump({'JAVA_HOME': env.get('JAVA_HOME')}, "
                   f"open({str(seen)!r}, 'w')) or 0\n")
        env = {k: v for k, v in os.environ.items() if k not in ("JAVA_HOME", "GRADLE_USER_HOME")}
        env["FACTORY_TASK_DIR"] = str(tmp_path)
        r = subprocess.run(["python3", "-c", prelude + code, "x"], cwd=tmp_path, env=env, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        assert json.loads(seen.read_text())["JAVA_HOME"] is None


@pytest.mark.parametrize("step", BUILD_TOOL_STEPS)
def test_a_gradle_build_tool_step_refuses_to_run_without_a_task_folder(tmp_path, step):
    env = {k: v for k, v in os.environ.items() if k != "FACTORY_TASK_DIR"}
    r = subprocess.run(_gradle_variant()[step], cwd=tmp_path, env=env, capture_output=True, text=True)
    assert r.returncode == 2 and "FACTORY_TASK_DIR is not set" in r.stderr


def _run_step_seen(tmp_path, monkeypatch, files: dict, step: str) -> dict:
    monkeypatch.setenv("FACTORY_HOME", str(tmp_path / "home"))
    wt = fixture(tmp_path, files)
    tc = toolchains.detect(wt, CFG)[0]
    seen = {}
    monkeypatch.setattr(sandbox, "require_srt", lambda: "/usr/bin/true")

    def fake_run(argv, **kw):
        seen["settings"] = json.loads(Path(argv[argv.index("-s") + 1]).read_text())
        seen["env"] = kw["env"]
        seen["argv"] = argv
        return subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr(toolchains.subprocess, "run", fake_run)
    toolchains.run_step(tc, step, wt, files=None, log=tmp_path / "step.log")
    return seen


@pytest.mark.parametrize("step", BUILD_TOOL_STEPS)
def test_run_step_gives_a_step_a_task_folder_that_srt_lets_it_write(tmp_path, monkeypatch, step):
    seen = _run_step_seen(tmp_path, monkeypatch, {"build.gradle": "", "gradlew": "#!/bin/sh\n"}, step)
    folder = seen["env"]["FACTORY_TASK_DIR"]
    assert str(Path(folder).resolve()) in seen["settings"]["filesystem"]["allowWrite"]
    assert not Path(folder).exists(), "the step's folder is removed when the step ends"


def test_a_gradle_step_with_no_wrapper_in_the_repo_fails_fast_naming_gradlew(tmp_path, monkeypatch):
    monkeypatch.setenv("FACTORY_HOME", str(tmp_path / "home"))
    wt = fixture(tmp_path, {"build.gradle": "", "src/A.java": "class A{}\n"})
    with pytest.raises(FactoryError) as e:
        toolchains.run_step(toolchains.detect(wt, CFG)[0], "lint", wt, files=None, log=tmp_path / "step.log")
    assert e.value.code == "config.invalid" and "'gradlew'" in e.value.message


def test_a_gradle_step_in_a_profile_root_needs_gradlew_in_that_root_not_at_the_repo_root(tmp_path):
    wt = fixture(tmp_path, {"app/build.gradle": "", "gradlew": "#!/bin/sh\n", "app/src/A.java": "class A{}\n"})
    d = wt / ".factory" / "config" / "languages"
    d.mkdir(parents=True)
    (d / "app-java.yaml").write_text((KIT / "java.yaml").read_text().replace("name: java", "name: app-java", 1)
                                     .replace("detect:", "root: app\ndetect:", 1))
    [tc] = [t for t in toolchains.detect(wt, CFG) if t.name == "app-java"]
    assert tc.root == wt / "app"
    with pytest.raises(FactoryError) as e:
        toolchains.run_step(tc, "lint", wt, files=None, log=tmp_path / "step.log")
    assert e.value.code == "config.invalid" and "'gradlew'" in e.value.message
    (wt / "app" / "gradlew").write_text("#!/bin/sh\n")
    assert toolchains.find_tool(tc.root, "gradlew") == str(wt / "app" / "gradlew")
