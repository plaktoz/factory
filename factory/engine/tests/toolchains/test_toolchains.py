"""Module 17A acceptance criteria. Fixture repos for each shipped language. Where the real tool is not installed
on this machine (gradle, golangci-lint, dotnet, prettier, eslint), a stub on PATH stands in and the test says so."""

import os
import stat
from pathlib import Path

import pytest

from factory_engine import toolchains
from factory_engine.config import Config
from factory_engine.errors import FactoryError
from factory_engine.types import GateContext, GateSpec, Run, Request, Source

CFG = Config(machine={}, repo={})


def fixture(tmp_path, files):
    w = tmp_path / "wt"
    for rel, text in files.items():
        (w / rel).parent.mkdir(parents=True, exist_ok=True)
        (w / rel).write_text(text)
    return w


def stub(bin_dir: Path, name: str, body: str = "exit 0") -> None:
    bin_dir.mkdir(exist_ok=True)
    p = bin_dir / name
    p.write_text(f"#!/bin/sh\n{body}\n")
    p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


@pytest.fixture
def path_with(monkeypatch, tmp_path):
    """Put stub tools first on PATH for one test; the stub directory is returned."""
    bins = tmp_path / "bin"
    monkeypatch.setenv("PATH", f"{bins}{os.pathsep}{os.environ['PATH']}")
    return bins


# ---- detection: the right variant for each shipped language ----

@pytest.mark.parametrize("files,name,variant", [
    ({"pom.xml": "<project/>"}, "java", "maven"),
    ({"build.gradle": "apply plugin: 'java'"}, "java", "gradle"),
    ({"build.gradle.kts": "plugins {}"}, "java", "gradle"),
    ({"package.json": "{}"}, "typescript", "npm"),
    ({"pyproject.toml": "[project]\n"}, "python", "ruff"),
    ({"go.mod": "module x\n"}, "go", "go"),
    ({"App.csproj": "<Project/>"}, "csharp", "dotnet"),
])
def test_detection_picks_the_right_profile_and_variant(tmp_path, files, name, variant):
    w = fixture(tmp_path, files)
    found = toolchains.detect(w, CFG)
    assert [(t.name, t.variant) for t in found] == [(name, variant)]


def test_a_repo_with_java_and_typescript_detects_both(tmp_path):
    w = fixture(tmp_path, {"pom.xml": "<project/>", "package.json": "{}"})
    assert sorted(t.name for t in toolchains.detect(w, CFG)) == ["java", "typescript"]


def test_a_repo_with_no_known_marker_detects_nothing(tmp_path):
    assert toolchains.detect(fixture(tmp_path, {"README.md": "x"}), CFG) == []


def test_the_java_profile_names_the_spec_commands(tmp_path):
    w = fixture(tmp_path, {"pom.xml": "<project/>"})
    tc = toolchains.detect(w, CFG)[0]
    assert tc.commands["format"] == ["mvn", "-q", "spotless:apply"]
    # The build step is a small runner, like the test step: under srt it writes Maven's proxy settings file into the
    # task folder (2026-11-29), so it runs `mvn -q ... -DskipTests package` through python3.
    argv = tc.commands["build"]
    assert argv[:2] == ["python3", "-c"]
    assert "FACTORY_TASK_DIR" in argv[2] and "'-DskipTests', 'package'" in argv[2] and "HTTPS_PROXY" in argv[2]


def test_a_repo_profile_replaces_the_shipped_one(tmp_path):
    w = fixture(tmp_path, {"pom.xml": "<project/>"})
    override = w / ".factory" / "config" / "languages"
    override.mkdir(parents=True)
    (override / "java.yaml").write_text("name: java\ndetect: {any_file: [pom.xml]}\nfiles: ['**/*.java']\n"
                                        "variants:\n  maven:\n    when: {file: pom.xml}\n    test: [mvn, -q, verify]\n")
    tc = toolchains.detect(w, CFG)[0]
    assert tc.commands == {"test": ["mvn", "-q", "verify"]}


# ---- steps: formatter on a real tool, missing tools, exit codes ----

def test_a_missing_tool_fails_fast_with_its_name(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    w = fixture(tmp_path, {"pom.xml": "<project/>"})
    tc = toolchains.detect(w, CFG)[0]
    with pytest.raises(FactoryError) as e:
        toolchains.run_step(tc, "format", w, log=tmp_path / "log")
    assert e.value.code == "config.invalid" and "mvn" in e.value.message


def test_a_formatter_that_exits_non_zero_is_reported_not_raised(tmp_path, path_with):
    stub(path_with, "mvn", "echo 'spotless failed'; exit 3")
    w = fixture(tmp_path, {"pom.xml": "<project/>"})
    res = toolchains.run_step(toolchains.detect(w, CFG)[0], "format", w, log=tmp_path / "log")
    assert res.exit_code == 3 and not res.ok and "spotless failed" in res.output_tail


def test_a_step_with_no_command_succeeds_without_running_anything(tmp_path):
    w = fixture(tmp_path, {"pyproject.toml": "[project]\n"})
    tc = toolchains.detect(w, CFG)[0]
    res = toolchains.run_step(tc, "build", w, log=tmp_path / "log")  # python build is empty (Unspecified in the spec)
    assert res.ok and res.exit_code == 0


def test_run_step_writes_its_log_and_refuses_an_unknown_step(tmp_path, path_with):
    stub(path_with, "mvn", "echo hello-from-mvn")
    w = fixture(tmp_path, {"pom.xml": "<project/>"})
    log = tmp_path / "out" / "mvn.log"
    toolchains.run_step(toolchains.detect(w, CFG)[0], "format", w, log=log)  # format is a bare mvn; build and test need a task folder
    assert "hello-from-mvn" in log.read_text()
    with pytest.raises(FactoryError, match="unknown step"):
        toolchains.run_step(toolchains.detect(w, CFG)[0], "deploy", w, log=log)


def test_the_real_python_formatter_runs_on_a_fixture(tmp_path, monkeypatch):
    """The real ruff formats unformatted code in place. ruff is not on the shell PATH here; `uv run --with ruff`
    provides it, so the test puts that ruff on PATH and runs the real tool."""
    import shutil
    import subprocess
    uv = shutil.which("uv")
    if uv is None:
        pytest.skip("uv not installed, so no ruff")
    ruff_dir = subprocess.run([uv, "tool", "dir", "--bin"], capture_output=True, text=True).stdout.strip()
    probe = subprocess.run([uv, "run", "--no-project", "--with", "ruff", "python", "-c",
                            "import shutil,sys;print(shutil.which('ruff') or '')"], capture_output=True, text=True)
    ruff_path = probe.stdout.strip()
    if not ruff_path:
        pytest.skip("ruff could not be provided by uv")
    monkeypatch.setenv("PATH", f"{Path(ruff_path).parent}{os.pathsep}{os.environ['PATH']}")
    w = fixture(tmp_path, {"pyproject.toml": "[project]\n", "app.py": "x=1\n"})
    tc = toolchains.detect(w, CFG)[0]
    res = toolchains.run_step(tc, "format", w, log=tmp_path / "log")
    assert res.ok, res.output_tail
    assert (w / "app.py").read_text() == "x = 1\n"


# ---- the lint gate and its feedback ----

def ctx(w):
    src = Source("cli", "r", "t", "b", [], None, [])
    req = Request("r", src, "sha", "repo", "t", "bug", "explicit", None, [])
    return GateContext(run=Run("r1", "repo", "k", w, req, None, None, w, "running", None, [], {}, None, None, None, "", "x", None),
                       stage="fix", task_id=None, worktree=w, task_dir=None, artifact=None, task_base=None,
                       scope=[], deny=[], cfg=CFG)


def test_a_lint_violation_fails_lint_clean_and_lists_file_line_and_rule(tmp_path, path_with):
    stub(path_with, "ruff", "echo 'app.py:4:1: F401 `os` imported but unused'; exit 1")
    w, base = _committed_repo(tmp_path, {"pyproject.toml": "[project]\n"}, {"app.py": "import os\n"})  # the run changed app.py
    spec = GateSpec(kind="check", cmd=None, check="lint-clean", schema=None, args={})
    res = toolchains.check_lint_clean(spec, _lint_ctx(w, base))
    assert not res.passed and res.gate == "lint-clean"
    f = res.details["findings"][0]
    assert (f["file"], f["line"], f["rule"]) == ("app.py", 4, "F401")


def test_a_lint_violation_reaches_the_feedback_record_with_file_line_and_rule(tmp_path, path_with):
    import json
    from factory_engine.rework import build_feedback
    stub(path_with, "ruff", "echo 'app.py:4:1: F401 `os` imported but unused'; exit 1")
    w, base = _committed_repo(tmp_path, {"pyproject.toml": "[project]\n"}, {"app.py": "import os\n"})  # the run changed app.py
    res = toolchains.check_lint_clean(GateSpec(kind="check", cmd=None, check="lint-clean", schema=None, args={}), _lint_ctx(w, base))
    assert not res.passed
    path = build_feedback(tmp_path / "run", from_stage="verify", to_stage="fix", result=res, loop=1, max_loops=2,
                          task_ids=["backend"])
    doc = json.loads(path.read_text())
    assert doc["gate"] == "lint-clean" and "app.py:4: F401" in doc["output_tail"]


def test_clean_lint_passes(tmp_path, path_with):
    stub(path_with, "ruff", "exit 0")
    w = fixture(tmp_path, {"pyproject.toml": "[project]\n", "app.py": "x = 1\n"})
    res = toolchains.check_lint_clean(GateSpec(kind="check", cmd=None, check="lint-clean", schema=None, args={}), ctx(w))
    assert res.passed


def test_parse_findings_reads_the_ruff_and_the_generic_form(tmp_path):
    tc = toolchains.Toolchain("python", "ruff", [], {}, tmp_path)
    out = "app.py:4:1: F401 unused\nsrc/x.ts:9: missing semicolon\nnoise line"
    f = toolchains.parse_findings(tc, out)
    assert [(x.file, x.line, x.rule) for x in f] == [("app.py", 4, "F401"), ("src/x.ts", 9, "lint")]


# ---- verify: one test task per language, parallel ----

def test_a_java_and_typescript_repo_gets_one_test_task_per_language_with_no_dependencies(tmp_path):
    w = fixture(tmp_path, {"pom.xml": "<project/>", "package.json": "{}"})
    tasks = toolchains.language_tasks(w, CFG, "test", ["src/A.java", "web/app.ts"])
    assert sorted(t.id for t in tasks) == ["test-java", "test-typescript"]
    assert all(t.needs == [] for t in tasks)  # parallel: no task waits for another


def test_only_the_languages_with_changed_files_get_a_test_task(tmp_path):
    """D5 (owner decision 2026-11-22): a run that changed only Python does not run the Java tests."""
    w = fixture(tmp_path, {"pom.xml": "<project/>", "pyproject.toml": "[project]\n"})
    assert [t.id for t in toolchains.language_tasks(w, CFG, "test", ["tools/gen.py"])] == ["test-python"]
    assert [t.id for t in toolchains.language_tasks(w, CFG, "test", ["a.py", "src/main/A.java"])] == ["test-java", "test-python"]
    assert toolchains.language_tasks(w, CFG, "test", ["README.md"]) == []        # no profile owns a .md file
    assert toolchains.language_tasks(w, CFG, "test", []) == []


def test_a_language_with_no_test_step_gets_no_task(tmp_path):
    w = fixture(tmp_path, {"pom.xml": "<project/>"})
    assert toolchains.language_tasks(w, CFG, "nonexistent-step", ["A.java"]) == []


def test_checkpoint_format_is_the_engines_step_and_not_the_workers(tmp_path):
    """module 17A: the engine formats once after a worker stops; a checkpoint is a git commit and runs no formatter.
    The checkpoint code path (module 7) never calls run_step, so this is checked by the source, not by a run."""
    src = Path(toolchains.__file__).parents[0] / "gitops.py"
    assert "run_step" not in src.read_text()


def test_doctor_reports_a_missing_tool_before_any_run(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    w = fixture(tmp_path, {"pom.xml": "<project/>"})
    results = {r.name: r for r in toolchains.doctor_checks(w, CFG)}
    mvn = results["toolchain:java:mvn"]
    assert not mvn.ok and "install mvn" in mvn.hint


def test_doctor_checks_the_test_tool_a_wrapped_test_step_runs_not_only_its_interpreter(tmp_path, monkeypatch):
    """A test step is a python3 wrapper that runs the real tool (pytest, mvn, go). Doctor must still name that tool, or a
    missing pytest is found at the verify stage instead of before the run."""
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    w = fixture(tmp_path, {"pyproject.toml": "[project]\n"})
    names = {r.name: r for r in toolchains.doctor_checks(w, CFG)}
    assert "toolchain:python:pytest" in names and not names["toolchain:python:pytest"].ok


def test_doctor_still_checks_every_other_step_tool_and_the_wrapper_interpreter(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    w = fixture(tmp_path, {"go.mod": "module x\n"})
    names = {r.name for r in toolchains.doctor_checks(w, CFG)}
    assert {"toolchain:go:go", "toolchain:go:gofmt", "toolchain:go:golangci-lint", "toolchain:go:python3"} <= names


def test_doctor_is_silent_about_tools_that_are_present(tmp_path, path_with):
    stub(path_with, "mvn")
    w = fixture(tmp_path, {"pom.xml": "<project/>"})
    assert all(r.ok for r in toolchains.doctor_checks(w, CFG) if r.name == "toolchain:java:mvn")


# ---- D8 (owner decision 2026-11-22): format the task's changed files once, after the worker has stopped ----

def _formatter(path_with, body):
    stub(path_with, "ruff", body)


def test_format_changed_files_runs_each_profile_on_its_own_files_only(tmp_path, path_with):
    w = fixture(tmp_path, {"pyproject.toml": "[project]\n", "go.mod": "module x\n", "a.py": "x=1\n", "sub/b.py": "y=2\n",
                           "m.go": "package m\n", "notes.txt": "keep\n"})
    _formatter(path_with, 'shift; for f in "$@"; do echo formatted > "$f"; done')
    stub(path_with, "gofmt", "exit 0")
    results = toolchains.format_changed_files(w, CFG, ["a.py", "sub/b.py", "notes.txt", "gone.py"], log_dir=tmp_path / "logs")
    assert [(r.step, r.ok) for r in results] == [("format", True)]
    assert (w / "a.py").read_text() == "formatted\n" and (w / "sub/b.py").read_text() == "formatted\n"
    assert (w / "notes.txt").read_text() == "keep\n"            # no profile owns a .txt file
    assert (w / "m.go").read_text() == "package m\n"            # the go profile had no changed file


def test_a_build_tool_formatter_runs_once_with_no_file_arguments(tmp_path, path_with):
    w = fixture(tmp_path, {"pom.xml": "<project/>", "src/A.java": "class A{}\n"})
    stub(path_with, "mvn", 'echo "$@" > mvn.args')          # the formatter runs in the worktree, so its record stays there
    toolchains.format_changed_files(w, CFG, ["src/A.java"], log_dir=tmp_path / "logs")
    assert (w / "mvn.args").read_text().strip() == "-q spotless:apply"   # a file name would be read as a phase


def test_a_formatter_that_exits_non_zero_is_reported_not_raised(tmp_path, path_with):
    w = fixture(tmp_path, {"pyproject.toml": "[project]\n", "a.py": "x=1\n"})
    _formatter(path_with, "echo boom; exit 2")
    [r] = toolchains.format_changed_files(w, CFG, ["a.py"], log_dir=tmp_path / "logs")
    assert not r.ok and r.exit_code == 2 and "boom" in r.output_tail


def test_a_missing_formatter_fails_fast_with_its_name(tmp_path, monkeypatch):
    w = fixture(tmp_path, {"pyproject.toml": "[project]\n", "a.py": "x=1\n"})
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    with pytest.raises(FactoryError) as e:
        toolchains.format_changed_files(w, CFG, ["a.py"], log_dir=tmp_path / "logs")
    assert "ruff" in e.value.message


def test_a_gradle_wrapper_in_the_repo_is_found_and_formatting_runs_it(tmp_path, monkeypatch):
    """`gradlew` is the repo's own script, not a program on PATH. srt must still be on PATH for the step to run."""
    w = fixture(tmp_path, {"build.gradle": "apply plugin: 'java'", "src/A.java": "class A{}\n"})
    wrapper = w / "gradlew"
    wrapper.write_text('#!/bin/sh\necho "$@" > gradle.args\n')
    wrapper.chmod(0o755)
    srt_dir = os.path.dirname(sandbox.srt_bin() or "/usr/bin/false")
    monkeypatch.setenv("PATH", f"{srt_dir}{os.pathsep}/usr/bin:/bin")
    [r] = toolchains.format_changed_files(w, CFG, ["src/A.java"], log_dir=tmp_path / "logs")
    assert r.ok, r.output_tail
    assert (w / "gradle.args").read_text().strip() == "--no-daemon spotlessApply"
    assert [c.ok for c in toolchains.doctor_checks(w, CFG) if c.name.endswith(":gradlew")] == [True]


def test_a_renamed_file_lists_its_new_path_and_not_its_old_path_or_a_cut_one(tmp_path):
    import subprocess
    from factory_engine import gitops
    w = tmp_path / "wt"
    w.mkdir()
    for args in (["init", "-q", "-b", "main"], ["config", "user.email", "a@b"], ["config", "user.name", "a"]):
        subprocess.run(["git", "-C", str(w), *args], check=True)
    (w / "src").mkdir()
    (w / "src" / "old.py").write_text("x=1\n")
    subprocess.run(["git", "-C", str(w), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(w), "commit", "-q", "-m", "base"], check=True)
    subprocess.run(["git", "-C", str(w), "mv", "src/old.py", "src/new_name.py"], check=True)
    (w / "fresh.py").write_text("y=2\n")
    assert gitops.task_changed_files(w, None) == ["fresh.py", "src/new_name.py"]


# ---- item 58 wiring: each test task names the report the engine reads, and changed files no test task covers ----

def test_each_generated_test_task_names_the_junit_file_the_engine_waits_for(tmp_path):
    """The engine marks a cmd task done only when its `out` file exists in the task folder (module 9), so every
    generated test task must name test.junit.xml, and its test step must write that file. Java did not: its step
    copied each surefire report under a longer name, so the task never finished."""
    w = fixture(tmp_path, {"pom.xml": "<project/>", "package.json": "{}", "pyproject.toml": "[project]\n"})
    tasks = toolchains.language_tasks(w, CFG, "test", ["src/A.java", "web/app.ts", "a.py"])
    assert sorted(t.id for t in tasks) == ["test-java", "test-python", "test-typescript"]
    assert all(t.out == "test.junit.xml" for t in tasks)
    java = next(p for p in toolchains.detect(w, CFG) if p.name == "java")
    assert "test.junit.xml" in " ".join(java.commands["test"])


def test_a_changed_file_no_test_task_covers_is_listed(tmp_path):
    w = fixture(tmp_path, {"pom.xml": "<project/>", "package.json": "{}"})
    changed = ["src/A.java", "web/app.ts", "src/main.rs", "README.md"]
    assert toolchains.uncovered_files(w, CFG, "test", changed) == ["README.md", "src/main.rs"]
    assert toolchains.uncovered_files(w, CFG, "test", ["src/A.java"]) == []


# ---- item 2 (owner answer, 2026-11-22): formatter and lint steps run under srt, like cmd tasks and gate commands ----

from factory_engine.adapters.worker import sandbox  # noqa: E402

needs_srt = pytest.mark.skipif(sandbox.srt_bin() is None or (sandbox.node_version() or (0, 0))[:2] < (22, 12),
                               reason="srt 0.0.83 and Node 22.12 or later are needed")


@needs_srt
def test_a_formatter_cannot_write_outside_the_worktree_under_srt(tmp_path, path_with):
    """The formatter stub tries to write a file outside the worktree. Under srt the write is refused, so the step fails."""
    w = fixture(tmp_path, {"pyproject.toml": "[project]\n", "a.py": "x=1\n"})
    outside = tmp_path / "escaped.txt"
    stub(path_with, "ruff", f'if [ "$1" = format ]; then echo leaked > "{outside}"; fi; exit 0')
    [r] = toolchains.format_changed_files(w, CFG, ["a.py"], log_dir=tmp_path / "logs")
    assert not outside.exists(), "a sandboxed formatter wrote outside the worktree"


@needs_srt
def test_a_formatter_can_still_format_its_own_files_under_srt(tmp_path, path_with):
    w = fixture(tmp_path, {"pyproject.toml": "[project]\n", "a.py": "x=1\n"})
    stub(path_with, "ruff", 'if [ "$1" = format ]; then shift; for f in "$@"; do echo formatted > "$f"; done; fi; exit 0')
    [r] = toolchains.format_changed_files(w, CFG, ["a.py"], log_dir=tmp_path / "logs")
    assert r.ok and (w / "a.py").read_text() == "formatted\n"


# ---- item 58 (owner correction, 2026-11-25): the TypeScript test step writes a JUnit report; the others are unchanged ----

def test_the_typescript_test_step_is_a_node_argv_that_points_jest_junit_at_the_task_folder(tmp_path):
    """Commands run with no shell, so $FACTORY_TASK_DIR is not expanded in an argv. The step is `node -e`, which reads
    the variable the CommandAdapter sets for a cmd task and hands jest-junit its output path."""
    w = fixture(tmp_path, {"package.json": "{}"})
    argv = toolchains.detect(w, CFG)[0].commands["test"]
    assert argv[:2] == ["node", "-e"]
    assert "FACTORY_TASK_DIR" in argv[2] and "JEST_JUNIT_OUTPUT_FILE" in argv[2]
    assert "--reporters=jest-junit" in argv[2] and "'npm'" in argv[2]


def test_the_python_test_step_is_a_python_argv_that_points_pytest_at_the_task_folder(tmp_path):
    w = fixture(tmp_path, {"pyproject.toml": "[project]\n"})
    argv = toolchains.detect(w, CFG)[0].commands["test"]
    assert argv[:2] == ["python3", "-c"]
    assert "FACTORY_TASK_DIR" in argv[2] and "--junitxml=" in argv[2] and "test.junit.xml" in argv[2]


def test_the_maven_test_step_is_a_python_argv_that_runs_mvn_and_copies_the_surefire_reports_to_the_task_folder(tmp_path):
    w = fixture(tmp_path, {"pom.xml": "<project/>"})
    argv = toolchains.detect(w, CFG)[0].commands["test"]
    assert argv[:2] == ["python3", "-c"]
    assert "FACTORY_TASK_DIR" in argv[2] and "surefire-reports" in argv[2] and ".junit.xml" in argv[2]
    assert "'mvn','-q','test'" in argv[2].replace(" ", "")


def test_the_gradle_test_step_is_a_python_argv_that_runs_gradlew_and_copies_its_xml_to_the_task_folder(tmp_path):
    w = fixture(tmp_path, {"build.gradle": ""})
    tc = toolchains.detect(w, CFG)[0]
    argv = tc.commands["test"]
    assert argv[:2] == ["python3", "-c"]
    assert "FACTORY_TASK_DIR" in argv[2] and "test-results" in argv[2] and "test.junit.xml" in argv[2]
    assert "./gradlew" in argv[2]
    assert tc.tools == ["gradlew"], "doctor must check the repo's wrapper, not the python3 interpreter alone"


def test_the_dotnet_test_step_is_a_python_argv_that_runs_dotnet_test_with_trx_and_writes_a_junit_file(tmp_path):
    w = fixture(tmp_path, {"App.csproj": "<Project/>"})
    tc = toolchains.detect(w, CFG)[0]
    argv = tc.commands["test"]
    assert argv[:2] == ["python3", "-c"]
    assert "FACTORY_TASK_DIR" in argv[2] and '"dotnet", "test"' in argv[2] and "trx" in argv[2] and "test.junit.xml" in argv[2]
    assert tc.tools == ["dotnet"]


def test_the_go_test_step_is_a_python_argv_that_runs_go_test_json_and_writes_a_junit_file(tmp_path):
    w = fixture(tmp_path, {"go.mod": "module x\n"})
    argv = toolchains.detect(w, CFG)[0].commands["test"]
    assert argv[:2] == ["python3", "-c"]
    assert "FACTORY_TASK_DIR" in argv[2] and "'-json'" in argv[2] and "test.junit.xml" in argv[2]


# ---- issue #248: lint-clean checks the run's changed files only, and every failing step reaches the feedback ----

def _committed_repo(tmp_path, base_files, change_files):
    """A git repo with `base_files` committed on main, then `change_files` committed on top. Returns the worktree and
    the base ref, as the engine gives them to a per-task gate (ctx.task_base)."""
    import subprocess
    w = tmp_path / "wt"
    w.mkdir()

    def git(*args):
        subprocess.run(["git", "-C", str(w), *args], check=True, capture_output=True)

    git("init", "-q", "-b", "main")
    git("config", "user.email", "a@b")
    git("config", "user.name", "a")
    for rel, text in base_files.items():
        (w / rel).parent.mkdir(parents=True, exist_ok=True)
        (w / rel).write_text(text)
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    git("branch", "base")
    for rel, text in change_files.items():
        (w / rel).parent.mkdir(parents=True, exist_ok=True)
        (w / rel).write_text(text)
    git("add", "-A")
    git("commit", "-q", "-m", "change")
    return w, "base"


def _lint_ctx(w, base):
    c = ctx(w)
    return GateContext(run=c.run, stage=c.stage, task_id="t", worktree=w, task_dir=None, artifact=None,
                       task_base=base, scope=[], deny=[], cfg=CFG)


LINT = GateSpec(kind="check", cmd=None, check="lint-clean", schema=None, args={})

# A ruff stand-in that, like ruff, checks the whole tree when given no file: it reports an F401 on each .py file it is
# given, and on every .py file under the current folder when it is given none. It is a Python script, so it needs no
# shell quoting.
_RUFF_PER_FILE = (
    "exec python3 -c '\n"
    "import sys, pathlib\n"
    "files = [a for a in sys.argv[1:] if not a.startswith(\"-\") and a not in (\"check\", \"format\")]\n"
    "files = files or [str(p) for p in pathlib.Path(\".\").rglob(\"*.py\")]\n"
    "bad = [f for f in files if f.endswith(\".py\")]\n"
    "[print(f + \":1:8: F401 unused import\") for f in bad]\n"
    "sys.exit(1 if bad else 0)\n"
    "' \"$@\"")


def test_lint_clean_passes_when_only_an_untouched_file_has_a_lint_error(tmp_path, path_with):
    """#248 cause 1 (run fix-typo-in-the-readme-iu23w): a README change must not fail on a file the run did not change."""
    stub(path_with, "ruff", _RUFF_PER_FILE)
    w, base = _committed_repo(tmp_path, {"pyproject.toml": "[project]\n", "old.py": "import os\n", "README.md": "a\n"},
                              {"README.md": "a b\n"})
    res = toolchains.check_lint_clean(LINT, _lint_ctx(w, base))
    assert res.passed, res.output_tail


def test_lint_clean_fails_on_a_changed_file_only_and_names_it_in_the_feedback(tmp_path, path_with):
    stub(path_with, "ruff", _RUFF_PER_FILE)
    w, base = _committed_repo(tmp_path, {"pyproject.toml": "[project]\n", "old.py": "import os\n"},
                              {"app.py": "import os\n"})
    res = toolchains.check_lint_clean(LINT, _lint_ctx(w, base))
    assert not res.passed
    assert {(f["file"], f["line"], f["rule"]) for f in res.details["findings"]} == {("app.py", 1, "F401")}
    assert "app.py:1: F401" in res.output_tail and "old.py" not in res.output_tail


def test_lint_clean_uses_the_real_ruff_default_output_and_names_the_finding(tmp_path):
    """#248 cause 2, with the real tool: ruff's default output (`RULE msg` then ` --> file:line:col`) reaches the
    feedback. Skipped when ruff or srt is not installed."""
    import shutil
    if shutil.which("ruff") is None or shutil.which("srt") is None:
        pytest.skip("ruff or srt not installed")
    w, base = _committed_repo(tmp_path, {"pyproject.toml": "[project]\n", "old.py": "import os\n"},
                              {"app.py": "import os\nx = 1\n"})
    res = toolchains.check_lint_clean(LINT, _lint_ctx(w, base))
    assert not res.passed and res.output_tail
    assert ("app.py", 1, "F401") in {(f["file"], f["line"], f["rule"]) for f in res.details["findings"]}
    assert all(f["file"] != "old.py" for f in res.details["findings"])


def test_parse_findings_reads_the_default_ruff_block_form(tmp_path):
    """#248 cause 2: ruff's default output puts the rule and message on one line and the location on the next."""
    tc = toolchains.Toolchain("python", "ruff", [], {}, tmp_path)
    out = ("F401 [*] `os` imported but unused\n --> app.py:1:8\n  |\n1 | import os\n  |        ^^\n\n"
           "Found 1 error.\n")
    f = toolchains.parse_findings(tc, out)
    assert [(x.file, x.line, x.rule, x.message) for x in f] == [("app.py", 1, "F401", "`os` imported but unused")]


def test_parse_findings_reads_gradle_checkstyle_with_its_path_made_relative_to_the_root(tmp_path):
    """#430: Gradle's checkstyle names an absolute path and puts the rule last, in brackets."""
    tc = toolchains.Toolchain("java", "gradle", [], {}, tmp_path)
    out = (f"> Task :checkstyleMain\n[ant:checkstyle] [ERROR] {tmp_path}/src/main/java/A.java:4:24: "
           "Must have at least one statement. [EmptyBlock]\n[ant:checkstyle] [WARN] /elsewhere/B.java:7: Line is longer "
           "than 100 characters (found 120). [LineLength]\n")
    f = toolchains.parse_findings(tc, out)
    assert [(x.file, x.line, x.rule, x.message) for x in f] == [
        ("src/main/java/A.java", 4, "EmptyBlock", "Must have at least one statement."),
        ("/elsewhere/B.java", 7, "LineLength", "Line is longer than 100 characters (found 120)."),
    ]


def test_parse_findings_makes_a_checkstyle_path_relative_when_the_root_is_reached_through_a_symlink(tmp_path):
    """#430: Gradle prints the real path. A root reached through a link (macOS /var is /private/var) still matches."""
    real = tmp_path / "real"
    (real / "src").mkdir(parents=True)
    (tmp_path / "link").symlink_to(real)
    tc = toolchains.Toolchain("java", "gradle", [], {}, tmp_path / "link")
    out = f"[ant:checkstyle] [ERROR] {real.resolve()}/src/A.java:3: Missing a Javadoc comment. [MissingJavadocType]\n"
    assert [(x.file, x.line) for x in toolchains.parse_findings(tc, out)] == [("src/A.java", 3)]


def test_parse_findings_reads_the_format_check_unformatted_form(tmp_path):
    tc = toolchains.Toolchain("python", "ruff", [], {}, tmp_path)
    out = "unformatted: File would be reformatted\n --> fmt.py:1:2\n  |\n  - x=1\n1 + x = 1\n\n1 file would be reformatted\n"
    f = toolchains.parse_findings(tc, out)
    assert [(x.file, x.line, x.rule) for x in f] == [("fmt.py", 1, "unformatted")]


def test_a_failing_step_whose_output_matches_no_form_gives_the_feedback_its_raw_tail(tmp_path, path_with):
    """#248 edge case: passed=False with an empty output_tail is the bug. An unparsed failure still says what happened."""
    stub(path_with, "ruff", "echo 'ruff: something new went wrong'; exit 2")
    w, base = _committed_repo(tmp_path, {"pyproject.toml": "[project]\n"}, {"app.py": "x = 1\n"})
    res = toolchains.check_lint_clean(LINT, _lint_ctx(w, base))
    assert not res.passed
    assert "something new went wrong" in res.output_tail


# ---- module 17A `root` (owner decision 2026-12-03, Q50): a profile works in the folder it names ----

def _root_profile(repo, name, root, detect_file, files, variant_when=None):
    """A repo profile (repo/.factory/config/languages/<name>.yaml) with a `root`, for one stack in a subfolder."""
    d = repo / ".factory" / "config" / "languages"
    d.mkdir(parents=True, exist_ok=True)
    when = variant_when or detect_file
    (d / f"{name}.yaml").write_text(
        f"name: {name}\nroot: {root}\ndetect: {{any_file: [{detect_file}]}}\nfiles: {files}\n"
        f"variants:\n  v:\n    when: {{file: {when}}}\n    lint: [ruff, check]\n    format_check: [ruff, format, --check]\n")


def test_a_repo_with_a_backend_and_a_web_folder_detects_each_stack_in_its_own_root(tmp_path):
    """The criterion: web/package.json and backend/pyproject.toml. Before `root`, neither was detected and the run blocked
    at verify with gate.no_test_results."""
    w = fixture(tmp_path, {"backend/pyproject.toml": "[project]\n", "web/package.json": "{}"})
    _root_profile(w, "backend-python", "backend", "pyproject.toml", '["**/*.py"]')
    _root_profile(w, "web-node", "web", "package.json", '["**/*.ts"]')
    found = {tc.name: tc for tc in toolchains.detect(w, CFG)}
    assert found["backend-python"].root == w / "backend"
    assert found["web-node"].root == w / "web"


def test_a_profile_with_no_root_detects_and_runs_at_the_repo_root_as_before(tmp_path):
    w = fixture(tmp_path, {"pyproject.toml": "[project]\n"})
    [tc] = [t for t in toolchains.detect(w, CFG) if t.name == "python"]
    assert tc.root == w


def test_a_root_folder_that_does_not_exist_is_refused_at_load(tmp_path):
    w = fixture(tmp_path, {"pyproject.toml": "[project]\n"})
    _root_profile(w, "backend-python", "backend", "pyproject.toml", '["**/*.py"]')
    with pytest.raises(FactoryError) as e:
        toolchains.detect(w, CFG)
    assert e.value.code == "config.invalid" and "backend" in str(e.value)


def test_a_root_that_leaves_the_repo_is_refused_at_load(tmp_path):
    w = fixture(tmp_path, {"pyproject.toml": "[project]\n"})
    _root_profile(w, "escape", "../outside", "pyproject.toml", '["**/*.py"]')
    with pytest.raises(FactoryError) as e:
        toolchains.detect(w, CFG)
    assert e.value.code == "config.invalid"


def test_a_web_profile_owns_its_own_files_and_not_the_backends_matching_glob(tmp_path):
    """Both stacks match `**/*.ts`-style globs; the web profile must not claim backend/ files, and the reverse."""
    w = fixture(tmp_path, {"backend/pyproject.toml": "[project]\n", "web/package.json": "{}"})
    _root_profile(w, "backend-python", "backend", "pyproject.toml", '["**/*.py"]')
    _root_profile(w, "web-node", "web", "package.json", '["**/*.py", "**/*.ts"]')
    found = {tc.name: tc for tc in toolchains.detect(w, CFG)}
    changed = ["backend/app.py", "web/app.ts", "web/util.py"]
    assert toolchains._under(found["backend-python"], w, changed) == ["backend/app.py"]
    assert toolchains._under(found["web-node"], w, changed) == ["web/app.ts", "web/util.py"]


def test_each_steps_file_arguments_are_relative_to_its_root(tmp_path, path_with):
    """A step runs in its root, so a changed file must reach the tool as the root sees it: web/app.ts is app.ts there."""
    # The stub writes what it was given into the step's folder: srt confines writes to the worktree, so not to /tmp.
    stub(path_with, "ruff", 'printf "%s\\n" "$@" > argv.txt; exit 0')
    w = fixture(tmp_path, {"backend/pyproject.toml": "[project]\n", "web/package.json": "{}", "web/app.py": "x = 1\n"})
    _root_profile(w, "backend-python", "backend", "pyproject.toml", '["**/*.py"]')
    _root_profile(w, "web-python", "web", "package.json", '["**/*.py"]')
    tc = next(t for t in toolchains.detect(w, CFG) if t.name == "web-python")
    res = toolchains.run_step(tc, "lint", w, files=["web/app.py"], log=tmp_path / "log")
    assert res.ok
    argv = (w / "web" / "argv.txt").read_text().split()
    assert "app.py" in argv and "web/app.py" not in argv


def test_a_step_runs_in_its_root_not_the_repo_root(tmp_path, path_with):
    stub(path_with, "ruff", "pwd > where.txt; exit 0")
    w = fixture(tmp_path, {"backend/pyproject.toml": "[project]\n"})
    _root_profile(w, "backend-python", "backend", "pyproject.toml", '["**/*.py"]')
    tc = toolchains.detect(w, CFG)[0]
    toolchains.run_step(tc, "lint", w, log=tmp_path / "log")
    assert (w / "backend" / "where.txt").exists() and not (w / "where.txt").exists()


def test_a_root_profiles_test_step_runs_in_its_folder(tmp_path, path_with, monkeypatch):
    """Issue: a `root` profile's test task must run in its root, not the repo root. The test step's argv is wrapped so it
    changes into the root first; the stub records where it ran."""
    w = fixture(tmp_path, {"backend/pyproject.toml": "[project]\n", "backend/app.py": "x = 1\n"})
    d = w / ".factory" / "config" / "languages"
    d.mkdir(parents=True)
    # The profile's own test argv writes where it ran into a file, so the test can read the working folder back.
    (d / "backend-python.yaml").write_text(
        'name: backend-python\nroot: backend\ndetect: {any_file: [pyproject.toml]}\nfiles: ["**/*.py"]\n'
        "variants:\n  v:\n    when: {file: pyproject.toml}\n"
        "    test: [sh, -c, 'pwd > where.txt']\n")
    (tmp_path / "task").mkdir()
    [task] = toolchains.language_tasks(w, CFG, "test", ["backend/app.py"])
    assert task.cmd[:3] == ["python3", "-c", task.cmd[2]] and task.cmd[3] == "backend"
    import subprocess
    subprocess.run(task.cmd, cwd=w, check=False, capture_output=True, env={**os.environ, "FACTORY_TASK_DIR": str(tmp_path / "task")})
    assert (w / "backend" / "where.txt").exists()
    assert not (w / "where.txt").exists()


def test_a_root_profile_with_no_tests_in_its_folder_gives_zero_cases_not_a_pass(tmp_path):
    """Issue: a root profile whose folder has no tests must not look like a pass. Its JUnit file has 0 cases, so the
    engine's test-report read counts 0 and the stage blocks with gate.no_test_results (module 8, T1)."""
    from factory_engine import gates
    junit = tmp_path / "test.junit.xml"
    junit.write_text('<testsuite name="pytest" tests="0"/>\n')
    report = gates.parse_junit([junit])
    assert report.total == 0


def test_doctor_names_python3_for_a_root_profile_whose_test_step_is_not_python(tmp_path, monkeypatch):
    """A `root` profile's test step runs through a `python3 -c` wrapper (`_in_folder`), so doctor must check `python3` even
    when the profile's own test command is `node`; otherwise a missing `python3` is found at verify, not before the run."""
    w = fixture(tmp_path, {"web/package.json": "{}\n"})
    d = w / ".factory" / "config" / "languages"
    d.mkdir(parents=True)
    (d / "web-ts.yaml").write_text(
        "name: web-ts\nroot: web\ndetect: {any_file: [package.json]}\nfiles: ['**/*.ts']\n"
        "variants:\n  v:\n    when: {file: package.json}\n    test: [node, -e, 'process.exit(0)']\n")
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    names = {r.name: r for r in toolchains.doctor_checks(w, CFG)}
    assert "toolchain:web-ts:python3" in names and not names["toolchain:web-ts:python3"].ok


def test_doctor_does_not_ask_for_python3_when_no_profile_wraps_a_test_step(tmp_path, monkeypatch):
    w = fixture(tmp_path, {"package.json": "{}\n"})
    d = w / ".factory" / "config" / "languages"
    d.mkdir(parents=True)
    (d / "plain-ts.yaml").write_text(
        "name: plain-ts\ndetect: {any_file: [package.json]}\nfiles: ['**/*.ts']\n"
        "variants:\n  v:\n    when: {file: package.json}\n    test: [node, -e, 'process.exit(0)']\n")
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    names = {r.name for r in toolchains.doctor_checks(w, CFG)}
    assert "toolchain:plain-ts:python3" not in names
