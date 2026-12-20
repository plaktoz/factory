"""Language toolchains (module 17A): detect profiles, run their steps, gate lint, build verify tasks.

A profile is a YAML file in factory/languages/ (or a repo override). Commands are argument lists, run with no shell,
in the worktree. The formatter and lint steps run with a plain subprocess, not under `srt`: the spec does not say they
are sandboxed (open, see docs/tasks.md). The cache variables a tool needs are set by the adapter (module 9), not by the profile.
"""

from __future__ import annotations

import shutil

import fnmatch
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from .adapters.worker.sandbox import plain_hosts
from .adapters.worker.sandbox import plain_mach as sandbox_plain_mach
from .config import Config
from . import gitops
from .errors import FactoryError
from .types import GateContext, GateResult, GateSpec, TaskSpec
from .yamlio import load_yaml

KIT = Path(__file__).resolve().parents[2]
STEPS = ("format", "format_check", "lint", "test", "build")


@dataclass
class Toolchain:
    """G2: one detected profile with its chosen variant."""

    name: str
    variant: str
    files: list[str]
    commands: dict[str, list[str]]
    root: Path
    cache_env: dict[str, str] = field(default_factory=dict)
    # The programs doctor checks, when a step is a wrapper whose argv[0] is an interpreter (a JUnit test step).
    tools: list[str] = field(default_factory=list)
    # Per step, the hosts and Mach lookups the step may reach under srt (module 17A `network`). A step not listed has none.
    network: dict[str, StepNetwork] = field(default_factory=dict)


@dataclass
class StepResult:
    """G2: what run_step did."""

    step: str
    exit_code: int | None
    ok: bool
    missing_tool: str | None
    output_tail: str
    files: list[str] = field(default_factory=list)


@dataclass
class Finding:
    """G2: one lint finding, as the feedback record lists it (module 17A)."""

    file: str
    line: int | None
    rule: str
    message: str


def test_file_for(profile: dict, classname: str) -> str | None:
    """G1 (feature-openspec.md section 4B.4.a): the test file a JUnit classname names, by the language profile's rule.

    A profile sets `test_file` to a path template with `{path}` (the classname's dotted segments, joined by "/") and
    `{module}` (the last segment). The router uses it as its second step, after the language step finds more than one
    candidate track, to find which track's scope holds a failed test. A profile with no rule, or an empty classname, maps
    nothing; the test then has no owner and the run blocks for the owner (G4)."""
    template = profile.get("test_file")
    if not template or not classname:
        return None
    parts = classname.split(".")
    return template.replace("{path}", "/".join(parts)).replace("{module}", parts[-1])


def _profiles(repo: Path) -> list[dict]:
    out: list[dict] = []
    for d in (KIT / "languages", repo / ".factory" / "config" / "languages"):
        if not d.is_dir():
            continue
        for p in sorted(d.glob("*.yaml")):
            doc = load_yaml(p.read_text(), file=str(p)) or {}
            name = doc.get("name")
            if name:
                out = [x for x in out if x.get("name") != name] + [doc]  # a repo profile replaces the shipped one
    return out


def _exists_any(folder: Path, names: list[str]) -> bool:
    for n in names:
        if "*" in n or "?" in n:
            if folder.is_dir() and any(fnmatch.fnmatch(p.name, n) for p in folder.iterdir() if p.is_file()):
                return True
        elif (folder / n).is_file():
            return True
    return False


def _variant(profile: dict, folder: Path) -> str | None:
    for vname, v in (profile.get("variants") or {}).items():
        when = v.get("when") or {}
        if "file" in when and (folder / when["file"]).is_file():
            return vname
        if "any_file" in when and _exists_any(folder, when["any_file"]):
            return vname
    return None


def profile_root(profile: dict, worktree: Path) -> Path:
    """The folder a profile works in (module 17A `root`, owner decision 2026-12-03, Q50): the worktree itself, or the
    `root` folder the profile names, such as `web`. A root that is absent or leaves the worktree is refused at load, so
    a profile can never run outside its repo."""
    raw = profile.get("root")
    if raw in (None, "", "."):
        return worktree
    if not isinstance(raw, str) or Path(raw).is_absolute() or ".." in Path(raw).parts:
        raise FactoryError("config.invalid", f"languages/{profile.get('name')}.yaml: root {raw!r} must be a folder inside the repo",
                           hint="write root as a relative folder, such as web")
    folder = worktree / raw
    if not folder.is_dir():
        raise FactoryError("config.invalid", f"languages/{profile.get('name')}.yaml: root {raw!r} is not a folder in the repo",
                           hint=f"create {raw}/ or remove the root key")
    return folder


@dataclass
class StepNetwork:
    """What one profile step may reach under srt (module 17A `network`): its hosts and its Mach lookups."""

    allow: list[str] = field(default_factory=list)
    mach: list[str] = field(default_factory=list)
    local_binding: bool = False


def _network(v: dict, where: str) -> dict[str, StepNetwork]:
    """The `network` key of one variant: each step named in STEPS maps to what it may reach (module 17A). A step value is
    either a plain list of hostnames (the allowance) or a mapping with `allow` and/or `mach`; `mach` takes only the
    services in sandbox.MACH_SERVICES. A step name, key or value it does not know is refused at load, so no profile can
    widen the sandbox by a typo or a wildcard."""
    out: dict[str, StepNetwork] = {}
    for step, spec in (v.get("network") or {}).items():
        at = f"{where}.network.{step}"
        if step not in STEPS:
            raise FactoryError("config.invalid", f"{where}: network names step {step!r}, which is not one of {', '.join(STEPS)}",
                               hint="key network by a step name: format, format_check, lint, test or build")
        if isinstance(spec, list):
            out[step] = StepNetwork(allow=plain_hosts(spec, at))
            continue
        if not isinstance(spec, dict) or not set(spec) <= {"allow", "mach", "local_binding"}:
            raise FactoryError("config.invalid", f"{at}: a step takes a host list, or a mapping with allow and mach only",
                               hint="write network: {test: {allow: [host], mach: [com.apple.trustd.agent]}}")
        lb = spec.get("local_binding", False)
        if not isinstance(lb, bool):
            raise FactoryError("config.invalid", f"{at}.local_binding must be true or false",
                               hint="write network: {test: {allow: [host], local_binding: true}}")
        out[step] = StepNetwork(allow=plain_hosts(spec.get("allow", []), f"{at}.allow"),
                                mach=sandbox_plain_mach(spec.get("mach", []), f"{at}.mach"), local_binding=lb)
    return out


def detect(worktree: Path, cfg: Config) -> list[Toolchain]:
    """Profiles that apply to this worktree, with their variant chosen (module 17A). A profile with no variant is
    not detected; a repo with two variants of one profile picks the first in the order the profile lists them."""
    found: list[Toolchain] = []
    for p in _profiles(worktree):
        root = profile_root(p, worktree)  # module 17A `root`: detection and every step work in this folder
        det = p.get("detect") or {}
        if not _exists_any(root, list(det.get("any_file") or [])):
            continue
        variant = _variant(p, root)
        if variant is None:
            continue
        v = p["variants"][variant]
        where = f"languages/{p['name']}.yaml variant {variant}"
        found.append(Toolchain(name=p["name"], variant=variant, files=list(p.get("files") or []),
                               commands={s: list(v[s]) for s in STEPS if v.get(s) is not None}, root=root,
                               tools=list(v.get("tools") or []), network=_network(v, where)))
    return found


def find_tool(worktree: Path, name: str) -> str | None:
    """The program a profile command starts. `gradlew` is the repo's own wrapper script, not a tool on PATH (module 17A:
    `gradlew` or `gradlew.bat`, chosen per OS), so it is looked for in the worktree first."""
    from shutil import which
    if name == "gradlew":
        for wrapper in ("gradlew", "gradlew.bat"):
            if (worktree / wrapper).is_file():
                return str(worktree / wrapper)
    return which(name)


def run_step(tc: Toolchain, step: Literal["format", "format_check", "lint", "test", "build"],
             worktree: Path, *, files: list[str] | None = None, log: Path) -> StepResult:
    """Run one step of a toolchain in the worktree. A missing tool fails fast with its name (module 17A).
    A formatter that exits non-zero is a task error, reported by its exit code; lint findings are the caller's rework."""
    if step not in STEPS:
        raise FactoryError("config.invalid", f"unknown step {step!r}", hint=f"use one of {', '.join(STEPS)}")
    cmd = list(tc.commands.get(step) or [])
    if not cmd:
        return StepResult(step, 0, True, None, "", files or [])  # e.g. python build: nothing to run
    # The wrapper runs in the profile's root, so `gradlew` is looked for there, not at the worktree root.
    for name in _programs(tc, cmd):
        if find_tool(tc.root, name) is None:
            raise FactoryError("config.invalid", f"{tc.name}: the tool {name!r} for {step} is not installed",
                               hint=f"install {name} before the run; factory doctor reports this too")
    whole = _is_whole_project(tc, step)
    cmd[0] = find_tool(tc.root, cmd[0])
    # The step runs in its profile's root (module 17A `root`; the worktree when it names none). File arguments are repo
    # paths, so they are made relative to that folder. format_check takes the same list as lint, so a whole-tree
    # `format --check` cannot fail a task on files it did not change (#248). A whole-project tool gets none (#409).
    run_in = tc.root
    rel = [_relative_to(run_in, worktree, f) for f in (files or [])]
    args = cmd + (rel if step in ("format", "format_check", "lint") and files and not whole else [])
    # Under srt, like every cmd task and gate command (module 9; owner answer 2026-11-22), with this step's own network
    # allowance: its hosts, Mach services and local-port grant (#255; #354, the grant was dropped here). The environment
    # is the minimal base the adapters use, plus FACTORY_TASK_DIR: the step's own folder, which srt lets it write and
    # which is removed when the step ends. No cache variables are set, so a tool uses its usual cache, which srt lets it
    # read; a tool that must write its cache (Gradle's lock) puts it under FACTORY_TASK_DIR in its wrapper (#373).
    net = tc.network.get(step, StepNetwork())
    wrapped, folder = _sandboxed(worktree, args, net.allow, net.mach, net.local_binding)
    try:
        r = subprocess.run(wrapped, cwd=run_in, capture_output=True, text=True,
                           env={**_base_env(), "FACTORY_TASK_DIR": str(folder)})
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(r.stdout + r.stderr)
    tail = "\n".join((r.stdout + r.stderr).splitlines()[-200:])
    return StepResult(step, r.returncode, r.returncode == 0, None, tail, [] if whole else files or [])


# Tools that format and check a whole project and read a file name as something else: a Maven phase, a Gradle task
# (`Task 'src/A.java' not found`), a second `dotnet format` workspace (#409).
_WHOLE_PROJECT_TOOLS = frozenset({"mvn", "gradlew", "dotnet"})


def _is_whole_project(tc: Toolchain, step: str) -> bool:
    return not _WHOLE_PROJECT_TOOLS.isdisjoint(_programs(tc, list(tc.commands.get(step) or [])))


def _programs(tc: Toolchain, cmd: list[str]) -> list[str]:
    """The programs a step starts: its argv[0], and for a `python3` wrapper the tools the profile names (`gradlew`), so a
    missing wrapper fails fast with the name a person installs and a wrapped formatter is still known by its tool."""
    return [cmd[0], *tc.tools] if cmd[0] == "python3" else [cmd[0]]


def format_changed_files(worktree: Path, cfg: Config, changed: list[str], *, log_dir: Path) -> list[StepResult]:
    """Format a task's changed files once, after its worker has stopped (module 17A, step 1). Each detected profile
    formats the changed files its `files` globs match; a profile with none does not run. A build-tool formatter runs
    once with no file arguments (run_step). A formatter that exits non-zero is returned, not raised; a missing tool
    raises `config.invalid` with its name (run_step)."""
    present = [f for f in changed if (worktree / f).is_file()]
    results: list[StepResult] = []
    for tc in detect(worktree, cfg):
        mine = _under(tc, worktree, present)
        if not mine or "format" not in tc.commands:
            continue
        results.append(run_step(tc, "format", worktree, files=mine, log=log_dir / f"format-{tc.name}.log"))
    return results


def _matches(path: str, globs: list[str]) -> bool:
    """`**/*.py` matches `a.py` as well as `sub/a.py`: fnmatch's `*` crosses `/`, but a `**/` prefix needs a folder."""
    return any(fnmatch.fnmatch(path, g) or fnmatch.fnmatch(path, g.removeprefix("**/")) for g in globs)


def _relative_to(root: Path, worktree: Path, repo_path: str) -> str:
    """A repo path as the folder `root` sees it. The worktree is its own root, so its paths are unchanged."""
    if root == worktree:
        return repo_path
    prefix = root.relative_to(worktree).as_posix() + "/"
    return repo_path[len(prefix):] if repo_path.startswith(prefix) else repo_path


def _is_under_root(tc: Toolchain, worktree: Path, repo_path: str) -> bool:
    """Whether a repo path lies inside the profile's root (always true for a profile with no root)."""
    return tc.root == worktree or repo_path.startswith(tc.root.relative_to(worktree).as_posix() + "/")


def _under(tc: Toolchain, worktree: Path, changed: list[str]) -> list[str]:
    """The repo paths this profile owns (module 17A `root`): those under its root whose root-relative path matches its
    `files` globs. A profile with no root owns every path its globs match. A `web` profile owns `web/app.ts` and not
    `backend/app.ts`, even though both match `**/*.ts`."""
    return [f for f in changed if _is_under_root(tc, worktree, f) and _matches(_relative_to(tc.root, worktree, f), tc.files)]


def _sandboxed(worktree: Path, args: list[str], domains: list[str] | None = None,
               mach: list[str] | None = None, local_binding: bool = False) -> tuple[list[str], Path]:
    """The srt command for one step, and the folder its settings file is in. The worktree is writable and the factory
    home is denied, as for a worker; `domains`, `mach` and `local_binding` are this step's own allowance (module 17A
    `network`, empty by default).
    The caller removes the folder when the step is done."""
    import json
    import tempfile
    from .adapters.worker import sandbox
    from .loadcfg import factory_home
    home_tmp = factory_home() / "tmp"
    home_tmp.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="fmt-", dir=home_tmp))
    settings = folder / "srt-settings.json"
    settings.write_text(json.dumps(sandbox.srt_settings(worktree, folder, domains=list(domains or []), mach=list(mach or []),
                                                        local_binding=local_binding)))
    return sandbox.srt_command(sandbox.require_srt(), settings, args), folder


def _base_env() -> dict[str, str]:
    """The same minimal base as the worker adapters' runtime.base_env: the same names, and an empty value is left out."""
    import os
    keep = ("PATH", "HOME", "LANG", "LC_ALL", "LC_CTYPE", "TMPDIR")
    return {k: os.environ[k] for k in keep if os.environ.get(k)}


_RUFF = re.compile(r"^(?P<file>[^:\s]+):(?P<line>\d+):\d+:\s*(?P<rule>[A-Z]+\d+)\s+(?P<msg>.*)$")
_GENERIC = re.compile(r"^(?P<file>[^:\s]+\.[A-Za-z]+):(?P<line>\d+)(?::\d+)?:\s*(?P<msg>.*)$")
# ruff's default output (issue #248): a `RULE [*] message` line, or `unformatted: message` from `format --check`, then a
# ` --> file:line:col` line. The code is the rule; a format violation has no code, so its rule is `unformatted`.
_RUFF_BLOCK_HEAD = re.compile(r"^(?P<rule>[A-Z]+\d+|unformatted)(?:\s+\[\*\])?:?\s+(?P<msg>.*)$")
_RUFF_BLOCK_LOC = re.compile(r"^\s*-->\s+(?P<file>[^:\s]+):(?P<line>\d+)(?::\d+)?\s*$")
# Gradle's checkstyle plugin (#430): `[ant:checkstyle] [ERROR] /abs/A.java:4:24: message [Rule]`.
_CHECKSTYLE = re.compile(r"^\[ant:checkstyle\] \[(?:ERROR|WARN)\] (?P<file>[^:]+):(?P<line>\d+)(?::\d+)?: (?P<msg>.*) \[(?P<rule>\w+)\]$")


def parse_findings(tc: Toolchain, output: str) -> list[Finding]:
    """file, line, rule and message from a lint tool's output (module 17A). Recognises the ruff forms: the one-line
    `file:line:col: RULE message` and the default block, a `RULE message` line followed by ` --> file:line:col`
    (`format --check` uses `unformatted:` for its rule), and Gradle's checkstyle form, whose absolute path is made
    relative to the profile root. Other tools use the generic `file:line: message` form with rule `lint`."""
    out: list[Finding] = []
    lines = output.splitlines()
    for i, line in enumerate(lines):
        c = _CHECKSTYLE.match(line)
        if c:
            out.append(Finding(_root_relative(tc, c["file"]), int(c["line"]), c["rule"], c["msg"]))
            continue
        m = _RUFF.match(line)
        if m:
            out.append(Finding(m["file"], int(m["line"]), m["rule"], m["msg"]))
            continue
        loc = _RUFF_BLOCK_LOC.match(lines[i + 1]) if i + 1 < len(lines) else None
        head = _RUFF_BLOCK_HEAD.match(line)
        if head and loc:
            out.append(Finding(loc["file"], int(loc["line"]), head["rule"], head["msg"].strip()))
            continue
        g = _GENERIC.match(line)
        if g:
            out.append(Finding(g["file"], int(g["line"]), "lint", g["msg"].strip()))
    return out


def _root_relative(tc: Toolchain, file: str) -> str:
    """A tool's absolute path as the root-relative name the ruff forms already give; a path outside the root as is."""
    p = Path(file)
    if not p.is_absolute():
        return file
    for root in (tc.root, tc.root.resolve()):  # Gradle prints the real path; the root may sit under a symlink
        if p.is_relative_to(root):
            return p.relative_to(root).as_posix()
    return file


def check_lint_clean(spec: GateSpec, ctx: GateContext) -> GateResult:
    """The lint-clean gate (module 17A, used by 8): run format_check and lint on the files this task changed, only those
    a profile covers (issue #248: a whole-tree run failed a task on errors it did not cause). A violation fails the gate;
    its feedback lists each finding's file, line and rule, and when no line parses, the raw tail of the output."""
    changed = gitops.task_changed_files(ctx.worktree, ctx.task_base) if ctx.task_base else []
    findings: list[Finding] = []
    failed_steps: list[str] = []
    tails: list[str] = []
    for tc in detect(ctx.worktree, ctx.cfg):
        repo_paths = [f for f in _under(tc, ctx.worktree, changed) if (ctx.worktree / f).is_file()]
        if not repo_paths:
            continue
        for step in ("format_check", "lint"):
            if step not in tc.commands:
                continue
            res = run_step(tc, step, ctx.worktree, files=repo_paths, log=ctx.worktree.parent / f"lint-{tc.name}-{step}.log")
            if not res.ok:
                found = parse_findings(tc, res.output_tail)
                if found and _is_whole_project(tc, step):
                    # A whole-project tool checked every file (#409). Keep #248: an error only in a file the task did not
                    # change is not the task's, and its rework could not fix it. A failure that names no file still fails.
                    mine = {_relative_to(tc.root, ctx.worktree, f) for f in repo_paths}
                    found = [f for f in found if f.file in mine]
                    if not found:
                        continue
                failed_steps.append(f"{tc.name}:{step}")
                findings.extend(found)
                tails.append(res.output_tail if not found else "")
    if failed_steps:
        listed = [f"{f.file}:{f.line}: {f.rule} {f.message}" for f in findings[-200:]]
        raw = "\n".join(t for t in tails if t)
        return GateResult(passed=False, gate="lint-clean", code="gate.lint",
                          output_tail="\n".join(listed) or raw or f"lint failed: {', '.join(failed_steps)}",
                          details={"steps": failed_steps, "findings": [f.__dict__ for f in findings]})
    return GateResult(passed=True, gate="lint-clean", code="ok", output_tail="", details={})


def _in_folder(tc: Toolchain, worktree: Path, argv: list[str]) -> list[str]:
    """A test step's argv, run from the profile's root (module 17A `root`). A `cmd` task has no folder field, so the root
    is carried in the argv itself: a `python3 -c` that changes into the root and then execs the profile's own command.
    A profile with no root is returned unchanged. Its exit code and its JUnit file are the command's own, so the engine's
    test-report read is not changed."""
    if tc.root == worktree:
        return list(argv)
    rel = tc.root.relative_to(worktree).as_posix()
    script = ("import os,sys\n"
              "os.chdir(sys.argv[1])\n"
              "argv=sys.argv[2:]\n"
              "os.execvp(argv[0], argv)\n")
    return ["python3", "-c", script, rel, *argv]


def language_tasks(worktree: Path, cfg: Config, step: str, changed: list[str]) -> list[TaskSpec]:
    """One task per detected language whose files the run changed, for tasks_from: languages (module 17A, verify stage;
    owner decision D5, 2026-11-22). `changed` is the run's changed paths, relative to the worktree. Tasks run in
    parallel: none depends on another. A test task names `test.junit.xml`, the file its step writes into the task
    folder, so the engine waits for it."""
    from .types import HelperPolicy
    tasks = []
    for tc in detect(worktree, cfg):
        if step not in tc.commands or not _under(tc, worktree, changed):
            continue
        out = "test.junit.xml" if step == "test" else None
        tasks.append(TaskSpec(id=f"{step}-{tc.name}", skill=None, cmd=_in_folder(tc, worktree, tc.commands[step]), run=None, scope=[],
                              deny=[], needs=[], helpers=HelperPolicy("off", 0, [], None), out=out,
                              timeout_minutes=30, retries=0, model=None, when=None,
                              network_domains=list(tc.network.get(step, StepNetwork()).allow),
                              network_mach=list(tc.network.get(step, StepNetwork()).mach),
                              network_local_binding=tc.network.get(step, StepNetwork()).local_binding))
    return tasks


def uncovered_files(worktree: Path, cfg: Config, step: str, changed: list[str]) -> list[str]:
    """The changed paths that no language task for `step` covers. A path is covered when a detected profile with that
    step owns it by its source globs, or it is the profile's own build file (pom.xml, package.json), which belongs to
    the language it configures. A run reports the rest, so a file nothing tested is named, not skipped silently."""
    tcs = [tc for tc in detect(worktree, cfg) if step in tc.commands]
    owned = {f for tc in tcs for f in _under(tc, worktree, changed)}
    # A profile's build file (pom.xml, package.json) belongs to it too, inside its own root.
    build_owned = set()
    for tc in tcs:
        builds = (next(p for p in _profiles(worktree) if p["name"] == tc.name).get("detect") or {}).get("any_file") or []
        for f in changed:
            if _is_under_root(tc, worktree, f) and _matches(_relative_to(tc.root, worktree, f), builds):
                build_owned.add(f)
    return sorted(f for f in changed if f not in owned and f not in build_owned)


def doctor_checks(worktree: Path, cfg: Config) -> list:
    """`factory doctor` checks for the toolchains a repo uses (module 17A): every tool each detected profile names
    must be installed. A missing tool is reported with its install hint, before any run starts."""
    from .types import CheckResult
    from shutil import which
    out = []
    for tc in detect(worktree, cfg):
        tools = {cmd[0] for cmd in tc.commands.values() if cmd} | set(tc.tools)
        if tc.root != worktree and tc.commands.get("test"):
            tools.add("python3")  # a root profile's test step runs through `_in_folder`'s `python3 -c` wrapper
        for tool in sorted(tools):
            ok = find_tool(tc.root, tool) is not None
            out.append(CheckResult(f"toolchain:{tc.name}:{tool}", ok, "installed" if ok else f"{tool} is not on PATH",
                                   "" if ok else f"install {tool}; the {tc.name} profile needs it"))
    return out
