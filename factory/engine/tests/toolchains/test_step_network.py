"""A profile step may name the registry hosts it reaches under srt (owner decision, 2026-11-25, `profile-steps-whitelist-their-registries`).

The profile key is `variants.<variant>.network.<step>: [host, ...]`. Each host is a plain hostname. The command adapter puts
a step's hosts into `sandbox.network.allowedDomains` for that one task, and no other command gets them. Module 9 and
module 17A say so; these tests hold the rules in code.
"""

import json
import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

from factory_engine import toolchains
from factory_engine.adapters.worker import sandbox
from factory_engine.adapters.worker.base import TaskContext
from factory_engine.adapters.worker.base import HarnessConfig
from factory_engine.adapters.worker.command import CommandAdapter
from factory_engine.errors import FactoryError
from factory_engine.types import HelperPolicy, TaskSpec

from test_toolchains import CFG, fixture


def harness(command: str) -> HarnessConfig:
    return HarnessConfig(command=command, model=None, args=[], env={})

KIT = Path(__file__).resolve().parents[3] / "languages"


@pytest.fixture
def worktree(tmp_path) -> Path:
    wt = tmp_path / "wt"
    wt.mkdir()
    return wt


@pytest.fixture
def task_dir(tmp_path) -> Path:
    d = tmp_path / "run" / "tasks" / "backend" / "work"
    d.mkdir(parents=True)
    return d


@pytest.fixture
def factory_home(tmp_path, monkeypatch) -> Path:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("FACTORY_HOME", str(home))
    return home


def _profile(worktree: Path, body: str, name: str = "java") -> None:
    """A repo profile in the worktree's override folder, which replaces the shipped profile of that name for this test."""
    d = worktree / ".factory" / "config" / "languages"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.yaml").write_text(body)


JAVA_WITH = """name: java
detect: {any_file: [pom.xml]}
files: ["**/*.java"]
variants:
  maven:
    when: {file: pom.xml}
    test: [mvn, -q, test]
    network: {test: %s}
"""

GO_WITH = """name: go
detect: {any_file: [go.mod]}
files: ["**/*.go"]
variants:
  go:
    when: {file: go.mod}
    test: [go, test, ./...]
    network: {test: %s}
"""


# ---- the Maven test step: srt's proxy reaches Maven's resolver through settings.xml (measured 2026-11-25) ------------

def _maven_test_argv():
    import yaml
    return yaml.safe_load((KIT / "java.yaml").read_text())["variants"]["maven"]["test"]


def _stub_mvn(bindir: Path, record: Path) -> None:
    """A stand-in `mvn` that records its argv and the proxy settings file it was given, and writes no report."""
    bindir.mkdir(exist_ok=True)
    p = bindir / "mvn"
    p.write_text("#!/bin/sh\n"
                 f"echo \"$@\" > {record}\n"
                 "prev=\"\"\n"
                 "for a in \"$@\"; do\n"
                 f"  if [ \"$prev\" = -s ]; then cp \"$a\" {record}.settings; fi\n"
                 "  prev=\"$a\"\n"
                 "done\n"
                 "exit 0\n")
    p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def test_the_maven_test_step_hands_mvn_a_proxy_settings_file_when_srt_sets_one(tmp_path, monkeypatch, task_dir):
    """Maven's resolver ignores the JVM proxy properties that srt's agent sets, so the step gives mvn a settings file with
    srt's proxy (from HTTPS_PROXY). Without this the allowed download still fails (measured 2026-11-25)."""
    bins = tmp_path / "bin"
    record = tmp_path / "mvn-argv.txt"
    _stub_mvn(bins, record)
    monkeypatch.setenv("PATH", f"{bins}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("HTTPS_PROXY", "http://user:p%40ss@localhost:58359")
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "pom.xml").write_text("<project/>")
    subprocess.run(_maven_test_argv(), cwd=proj, env={**os.environ, "FACTORY_TASK_DIR": str(task_dir)},
                   capture_output=True, text=True, timeout=60)
    argv = record.read_text().split()
    assert "-s" in argv and "test" in argv
    settings = Path(str(record) + ".settings").read_text()
    assert "<host>localhost</host>" in settings and "<port>58359</port>" in settings
    assert "<username>user</username>" in settings and "<password>p@ss</password>" in settings
    assert not (task_dir / "maven-proxy-settings.xml").exists(), "the file holds the proxy password and must be removed"


@pytest.mark.parametrize("bad", ["notaurl", "http://localhost", "http://user:pw@localhost:notaport"])
def test_a_proxy_without_a_host_and_port_stops_the_step_before_mvn_runs(tmp_path, monkeypatch, task_dir, bad):
    """A malformed HTTPS_PROXY exits 2 with a message, and mvn is never run (no argv recorded)."""
    bins = tmp_path / "bin"
    record = tmp_path / "mvn-argv.txt"
    _stub_mvn(bins, record)
    monkeypatch.setenv("PATH", f"{bins}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("HTTPS_PROXY", bad)
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "pom.xml").write_text("<project/>")
    r = subprocess.run(_maven_test_argv(), cwd=proj, env={**os.environ, "FACTORY_TASK_DIR": str(task_dir)},
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 2 and "HTTPS_PROXY must be a URL with a host and a port" in r.stderr
    assert not record.exists(), "mvn must not run with a bad proxy"


def test_the_proxy_settings_file_is_removed_even_when_mvn_fails(tmp_path, monkeypatch, task_dir):
    """A failing mvn still leaves no password file in the task folder (the finally in the step)."""
    bins = tmp_path / "bin"
    record = tmp_path / "mvn-argv.txt"
    _stub_mvn(bins, record)
    (bins / "mvn").write_text((bins / "mvn").read_text().replace("exit 0", "exit 1"))
    monkeypatch.setenv("PATH", f"{bins}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("HTTPS_PROXY", "http://user:pw@localhost:58359")
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "pom.xml").write_text("<project/>")
    r = subprocess.run(_maven_test_argv(), cwd=proj, env={**os.environ, "FACTORY_TASK_DIR": str(task_dir)},
                       capture_output=True, text=True, timeout=60)
    assert r.returncode != 0
    assert not (task_dir / "maven-proxy-settings.xml").exists()


def test_the_maven_test_step_without_a_proxy_runs_mvn_with_no_settings_file(tmp_path, monkeypatch, task_dir):
    """Outside srt there is no HTTPS_PROXY, so the step adds no -s and mvn runs as it always did."""
    bins = tmp_path / "bin"
    record = tmp_path / "mvn-argv.txt"
    _stub_mvn(bins, record)
    monkeypatch.setenv("PATH", f"{bins}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.delenv("HTTPS_PROXY", raising=False)
    monkeypatch.delenv("https_proxy", raising=False)
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "pom.xml").write_text("<project/>")
    subprocess.run(_maven_test_argv(), cwd=proj, env={**os.environ, "FACTORY_TASK_DIR": str(task_dir)},
                   capture_output=True, text=True, timeout=60)
    assert "-s" not in record.read_text().split()
    assert not Path(str(record) + ".settings").exists()


# ---- the loader: the shipped profile and the refusals --------------------------------------------------------------

def test_the_shipped_java_maven_test_and_build_steps_allow_only_the_maven_central_host():
    import yaml
    doc = yaml.safe_load((KIT / "java.yaml").read_text())
    assert doc["variants"]["maven"]["network"] == {"test": ["repo.maven.apache.org"], "build": ["repo.maven.apache.org"]}


def test_no_shipped_profile_allows_a_host_or_a_grant_for_any_step_but_the_listed_test_steps():
    """The shipped allowances are exactly these: Maven's one host, Go's proxy with the trustd grant, Gradle's four hosts
    (2026-11-26) and C#'s NuGet host with the same grant. The Maven and C# `build` steps carry the same allowance as
    their `test` steps (2026-11-29, measured: each fails under srt without it). A new one is a decision, so it changes
    this test too."""
    import yaml
    allowed = {}
    for p in sorted(KIT.glob("*.yaml")):
        for vname, v in (yaml.safe_load(p.read_text()).get("variants") or {}).items():
            for step, spec in (v.get("network") or {}).items():
                allowed[(p.stem, vname, step)] = spec
    assert allowed == {
        ("java", "maven", "test"): ["repo.maven.apache.org"],
        ("java", "maven", "build"): ["repo.maven.apache.org"],
        ("java", "gradle", "test"): {"allow": ["services.gradle.org", "github.com", "release-assets.githubusercontent.com",
                                               "repo.maven.apache.org"], "local_binding": True},
        ("java", "gradle", "format"): {"allow": ["services.gradle.org", "github.com", "release-assets.githubusercontent.com",
                                                 "repo.maven.apache.org", "plugins.gradle.org"], "local_binding": True},
        ("java", "gradle", "format_check"): {"allow": ["services.gradle.org", "github.com", "release-assets.githubusercontent.com",
                                                       "repo.maven.apache.org", "plugins.gradle.org"], "local_binding": True},
        ("java", "gradle", "lint"): {"allow": ["services.gradle.org", "github.com", "release-assets.githubusercontent.com",
                                               "repo.maven.apache.org", "plugins.gradle.org"], "local_binding": True},
        ("java", "gradle", "build"): {"allow": ["services.gradle.org", "github.com", "release-assets.githubusercontent.com",
                                                "repo.maven.apache.org", "plugins.gradle.org"], "local_binding": True},
        ("go", "go", "test"): {"allow": ["proxy.golang.org"], "mach": ["com.apple.trustd.agent"]},
        ("csharp", "dotnet", "test"): {"allow": ["api.nuget.org"], "mach": ["com.apple.trustd.agent"], "local_binding": True},
        ("csharp", "dotnet", "build"): {"allow": ["api.nuget.org"], "mach": ["com.apple.trustd.agent"]},
    }


@pytest.mark.parametrize("hosts", [
    '["repo.maven.apache.org/maven2"]',      # a path
    '["https://repo.maven.apache.org"]',     # a scheme
    '["*.apache.org"]',                      # a wildcard
    '["*"]',                                 # everything
    '["10.0.0.5"]',                          # an IP address
    '["repo.maven.apache.org:443"]',         # a port
    '[""]',                                  # empty
    '[42]',                                  # not a string
    '"repo.maven.apache.org"',               # not a list
])
def test_a_network_host_that_is_not_a_plain_hostname_is_refused_at_load(tmp_path, hosts):
    w = fixture(tmp_path, {"pom.xml": "<project/>"})
    _profile(w, JAVA_WITH % hosts)
    with pytest.raises(FactoryError) as e:
        toolchains.detect(w, CFG)
    assert e.value.code == "config.invalid"


def test_a_network_key_for_an_unknown_step_is_refused_at_load(tmp_path):
    w = fixture(tmp_path, {"pom.xml": "<project/>"})
    _profile(w, JAVA_WITH.replace("network: {test: %s}", "network: {deploy: [repo.maven.apache.org]}"))
    with pytest.raises(FactoryError) as e:
        toolchains.detect(w, CFG)
    assert e.value.code == "config.invalid"


def test_a_format_or_lint_step_host_reaches_its_own_srt_settings(tmp_path, monkeypatch):
    """A network key on a formatter or lint step is honoured for that step, the same rule as the test step. Each step's
    srt settings carry only that step's hosts (run_step passes tc.network[step] to _sandboxed)."""
    import shutil
    from factory_engine.toolchains import _sandboxed
    monkeypatch.setenv("FACTORY_HOME", str(tmp_path / "home"))
    wt = tmp_path / "wt"
    wt.mkdir()
    for domains, expected in ((["pypi.org"], ["pypi.org"]), (None, [])):
        wrapped, folder = _sandboxed(wt, ["ruff", "check"], domains)
        try:
            settings = json.loads(Path(wrapped[wrapped.index("-s") + 1]).read_text())
            assert settings["network"]["allowedDomains"] == expected
        finally:
            shutil.rmtree(folder, ignore_errors=True)


def test_a_profile_without_a_network_key_gets_no_hosts(tmp_path):
    w = fixture(tmp_path, {"pyproject.toml": "[project]\n"})
    assert all(tc.network == {} for tc in toolchains.detect(w, CFG))


# ---- the mach grant (owner-verified 2026-11-25): a step names the one macOS Mach service it needs, and no other ----------

@pytest.mark.parametrize("service", [
    "com.apple.trustd.agent.extra",          # a longer name
    "com.apple.SecurityServer",              # another service
    "*",                                     # everything
    "com.apple.*",                           # a wildcard
    "",                                      # empty
    42,                                      # not a string
])
def test_a_mach_service_other_than_trustd_is_refused_at_load(tmp_path, service):
    """The only Mach grant a step may name is com.apple.trustd.agent (Go's TLS trust, verified 2026-11-25). Any other
    service, a wildcard or a non-string is refused with config.invalid, so a profile cannot widen the sandbox."""
    w = fixture(tmp_path, {"go.mod": "module x\n"})
    _profile(w, GO_WITH % ("{allow: [proxy.golang.org], mach: [%s]}" % (f'"{service}"' if isinstance(service, str) else service)),
             name="go")
    with pytest.raises(FactoryError) as e:
        toolchains.detect(w, CFG)
    assert e.value.code == "config.invalid"


def test_a_mach_list_that_is_not_a_list_is_refused_at_load(tmp_path):
    w = fixture(tmp_path, {"go.mod": "module x\n"})
    _profile(w, GO_WITH % "{allow: [proxy.golang.org], mach: com.apple.trustd.agent}", name="go")
    with pytest.raises(FactoryError) as e:
        toolchains.detect(w, CFG)
    assert e.value.code == "config.invalid"


def test_a_step_key_other_than_allow_or_mach_is_refused_at_load(tmp_path):
    w = fixture(tmp_path, {"go.mod": "module x\n"})
    _profile(w, GO_WITH % "{allow: [proxy.golang.org], bogus: [x]}", name="go")
    with pytest.raises(FactoryError) as e:
        toolchains.detect(w, CFG)
    assert e.value.code == "config.invalid"


def test_the_shipped_go_test_step_names_the_proxy_and_the_trustd_grant_and_nothing_else():
    """The four hosts of the first draft were measured on 2026-11-25: only proxy.golang.org is needed (with the grant)."""
    import yaml
    doc = yaml.safe_load((KIT / "go.yaml").read_text())
    assert doc["variants"]["go"]["network"] == {"test": {"allow": ["proxy.golang.org"], "mach": ["com.apple.trustd.agent"]}}


def test_the_go_test_task_settings_carry_the_grant_and_the_host(tmp_path, worktree, task_dir):
    folder = tmp_path / "attempt"
    folder.mkdir()
    ctx = _ctx(worktree, task_dir, ["go", "test", "./..."], ["proxy.golang.org"], mach=["com.apple.trustd.agent"])
    s = _settings_for(CommandAdapter({}), ctx, folder)
    assert s["network"]["allowedDomains"] == ["proxy.golang.org"]
    assert s["network"]["allowMachLookup"] == ["com.apple.trustd.agent"]


def test_another_steps_settings_carry_no_grant_and_no_host(tmp_path, worktree, task_dir):
    """The grant rides only with the step that names it. Another command, built by the same code, gets neither."""
    adapter = CommandAdapter({})
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    go = _settings_for(adapter, _ctx(worktree, task_dir, ["go", "test", "./..."], ["proxy.golang.org"],
                                     mach=["com.apple.trustd.agent"]), a)
    other = _settings_for(adapter, _ctx(worktree, task_dir, ["npm", "test"], []), b)
    assert "allowMachLookup" not in other["network"] or other["network"]["allowMachLookup"] == []
    assert go["network"]["allowMachLookup"] == ["com.apple.trustd.agent"]


def test_a_java_test_step_settings_carry_no_mach_grant(tmp_path, worktree, task_dir):
    folder = tmp_path / "attempt"
    folder.mkdir()
    s = _settings_for(CommandAdapter({}), _ctx(worktree, task_dir, ["mvn", "-q", "test"], ["repo.maven.apache.org"]), folder)
    assert "allowMachLookup" not in s["network"] or s["network"]["allowMachLookup"] == []


def test_the_go_test_step_hands_its_grant_to_the_frozen_list_and_back(tmp_path):
    """The verify stage freezes its test tasks in languages.json, so the grant must survive the round trip."""
    from factory_engine.engine import _spec_from_doc, _spec_to_doc
    spec = TaskSpec(id="test-go", skill=None, cmd=["go", "test", "./..."], run=None, scope=[], deny=[], needs=[],
                    helpers=HelperPolicy("off", 0, [], None), out=None, timeout_minutes=30, retries=0, model=None,
                    when=None, network_domains=["proxy.golang.org"], network_mach=["com.apple.trustd.agent"])
    back = _spec_from_doc(_spec_to_doc(spec))
    assert back.network_mach == ["com.apple.trustd.agent"] and back.network_domains == ["proxy.golang.org"]


def test_a_frozen_list_without_the_mach_key_reads_with_no_grant():
    from factory_engine.engine import _spec_from_doc
    doc = {"id": "test-go", "cmd": ["go"], "scope": [], "deny": [], "needs": [],
           "helpers": {"mode": "off", "max": 0, "split_hints": [], "timeout_minutes": None},
           "out": "test.junit.xml", "timeout_minutes": 30, "retries": 0, "max_interruptions": 3, "network_domains": []}
    assert _spec_from_doc(doc).network_mach == []


# ---- the plumbing: a step's hosts reach its test task and nothing else ----------------------------------------------

def test_the_java_test_and_build_steps_carry_the_maven_host_and_the_other_java_steps_do_not(tmp_path):
    w = fixture(tmp_path, {"pom.xml": "<project/>", "src/A.java": "class A{}\n"})
    [task] = toolchains.language_tasks(w, CFG, "test", ["src/A.java"])
    assert task.network_domains == ["repo.maven.apache.org"]
    tc = toolchains.detect(w, CFG)[0]
    assert tc.network["build"].allow == ["repo.maven.apache.org"]
    for step in ("format", "format_check", "lint"):
        assert step not in tc.network, step


def test_a_typescript_test_task_gets_no_hosts(tmp_path):
    w = fixture(tmp_path, {"package.json": "{}", "web/app.ts": "export {};\n"})
    [task] = toolchains.language_tasks(w, CFG, "test", ["web/app.ts"])
    assert task.network_domains == []


def test_hosts_survive_the_frozen_language_list(tmp_path):
    """The verify stage freezes its test tasks in languages.json, so a rebuilt task must keep its hosts."""
    from factory_engine.engine import _spec_from_doc, _spec_to_doc
    spec = TaskSpec(id="test-java", skill=None, cmd=["mvn", "-q", "test"], run=None, scope=[], deny=[], needs=[],
                    helpers=HelperPolicy("off", 0, [], None), out=None, timeout_minutes=30, retries=0, model=None,
                    when=None, network_domains=["repo.maven.apache.org"])
    doc = _spec_to_doc(spec)
    assert _spec_from_doc(doc).network_domains == ["repo.maven.apache.org"]


def test_a_frozen_list_written_before_this_key_existed_reads_with_no_hosts():
    """languages.json from a run that started before the key existed has no network field: it reads as no hosts."""
    from factory_engine.engine import _spec_from_doc
    doc = {"id": "test-java", "cmd": ["mvn"], "scope": [], "deny": [], "needs": [],
           "helpers": {"mode": "off", "max": 0, "split_hints": [], "timeout_minutes": None},
           "out": "test.junit.xml", "timeout_minutes": 30, "retries": 0, "max_interruptions": 3}
    assert _spec_from_doc(doc).network_domains == []


# ---- the srt settings: one task's allowance, not the others ---------------------------------------------------------

def _ctx(worktree, task_dir, cmd, domains, mach=()):
    return TaskContext(run_id="run-1", task_id="test-java", stage="verify", attempt=1, skill=None, request=None,
                       worktree=worktree, task_dir=task_dir, scope=[], deny=[], helpers=None, feedback=[], notes=[],
                       progress=None, output_schema=None, model=None, mcp=[], practices=[], cmd=list(cmd),
                       artifact_name="test.junit.xml", network_domains=list(domains), network_mach=list(mach))


def _settings_for(adapter, ctx, folder):
    return json.loads(adapter._settings(ctx, folder).read_text())


def test_the_java_test_task_settings_allow_the_maven_host(tmp_path, worktree, task_dir):
    folder = tmp_path / "attempt"
    folder.mkdir()
    s = _settings_for(CommandAdapter({}), _ctx(worktree, task_dir, ["mvn", "-q", "test"], ["repo.maven.apache.org"]), folder)
    assert s["network"]["allowedDomains"] == ["repo.maven.apache.org"]


def test_a_task_with_no_hosts_gets_an_empty_allowance(tmp_path, worktree, task_dir):
    folder = tmp_path / "attempt"
    folder.mkdir()
    s = _settings_for(CommandAdapter({}), _ctx(worktree, task_dir, ["npm", "test"], []), folder)
    assert s["network"]["allowedDomains"] == []


def test_a_host_on_one_task_is_not_passed_to_another_task(tmp_path, worktree, task_dir):
    """Two tasks built from one set of settings code: only the task that names the host gets it."""
    adapter = CommandAdapter({})
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    with_host = _settings_for(adapter, _ctx(worktree, task_dir, ["mvn", "test"], ["repo.maven.apache.org"]), a)
    without = _settings_for(adapter, _ctx(worktree, task_dir, ["go", "test"], []), b)
    assert with_host["network"]["allowedDomains"] == ["repo.maven.apache.org"]
    assert without["network"]["allowedDomains"] == []


def test_the_factory_home_and_the_credentials_stay_denied_on_a_task_that_has_a_host(tmp_path, worktree, task_dir):
    folder = tmp_path / "attempt"
    folder.mkdir()
    s = _settings_for(CommandAdapter({}), _ctx(worktree, task_dir, ["mvn", "test"], ["repo.maven.apache.org"]), folder)
    deny = set(s["filesystem"]["denyRead"])
    assert set(sandbox.deny_read()) <= deny
    assert str(Path(os.environ["HOME"]).resolve() / ".ssh") in deny
    assert str(Path(os.environ["HOME"]).resolve() / ".claude") in deny
    assert str(Path(os.environ["HOME"]).resolve() / ".codex") in deny


def test_the_settings_still_carry_the_read_and_write_rules(tmp_path, worktree, task_dir):
    folder = tmp_path / "attempt"
    folder.mkdir()
    s = _settings_for(CommandAdapter({}), _ctx(worktree, task_dir, ["mvn", "test"], ["repo.maven.apache.org"]), folder)
    assert s["filesystem"]["allowWrite"] == sandbox.allow_write(worktree, task_dir)
    assert s["filesystem"]["allowRead"] == sandbox.allow_read(worktree, task_dir)


# ---- the real sandbox: a host allowed for one step is reachable from it, and only from it ----------------------------

needs_srt = pytest.mark.skipif(shutil.which("srt") is None, reason="srt is not on PATH (module 9; skipped cleanly)")


def _network_up() -> bool:
    """Maven Central answers from this machine. Skipped cleanly when it does not, so an offline run is not a failure."""
    import urllib.request
    try:
        urllib.request.urlopen("https://repo.maven.apache.org/maven2/", timeout=10).close()
        return True
    except Exception:
        return False


needs_mvn = pytest.mark.skipif(shutil.which("mvn") is None, reason="mvn is not on PATH (skipped cleanly)")
needs_maven_central = pytest.mark.skipif(not _network_up(), reason="repo.maven.apache.org is not reachable (skipped cleanly)")


@needs_srt
@needs_mvn
@needs_maven_central
def test_the_java_test_step_resolves_plugins_and_runs_under_srt_with_its_host_allowed(tmp_path, worktree, task_dir):
    """The shipped Java test step, under srt, with the cache under the task folder and no ~/.m2: plugins resolve from
    Maven Central and surefire runs the test. Measured 2026-11-25 on a temp project."""
    import yaml
    (worktree / "pom.xml").write_text(
        '<project xmlns="http://maven.apache.org/POM/4.0.0"><modelVersion>4.0.0</modelVersion>'
        '<groupId>demo</groupId><artifactId>proof</artifactId><version>1.0</version>'
        '<properties><maven.compiler.source>17</maven.compiler.source><maven.compiler.target>17</maven.compiler.target>'
        '<project.build.sourceEncoding>UTF-8</project.build.sourceEncoding></properties>'
        '<dependencies><dependency><groupId>org.junit.jupiter</groupId><artifactId>junit-jupiter</artifactId>'
        '<version>5.10.2</version><scope>test</scope></dependency></dependencies>'
        '<build><plugins><plugin><groupId>org.apache.maven.plugins</groupId>'
        '<artifactId>maven-surefire-plugin</artifactId><version>3.2.5</version></plugin></plugins></build></project>')
    tests = worktree / "src" / "test" / "java" / "demo"
    tests.mkdir(parents=True)
    (tests / "SumTest.java").write_text(
        "package demo;\nimport static org.junit.jupiter.api.Assertions.assertEquals;\n"
        "import org.junit.jupiter.api.Test;\nclass SumTest { @Test void adds() { assertEquals(4, 2 + 2); } }\n")
    argv = yaml.safe_load((KIT / "java.yaml").read_text())["variants"]["maven"]["test"]
    adapter = CommandAdapter(dict(os.environ))
    ctx = _ctx(worktree, task_dir, argv, ["repo.maven.apache.org"])
    ctx.task_id = "test-java"
    log = tmp_path / "maven.log"
    handle = adapter.start(ctx, harness("command"), log)
    result = adapter.wait(handle, 600)
    assert result.exit == "ok", log.read_text()[-2000:]
    assert (task_dir / "test.junit.xml").is_file()


@needs_srt
@needs_mvn
@needs_maven_central
def test_the_same_java_test_step_with_no_host_allowed_cannot_resolve_its_plugins(tmp_path, worktree, task_dir):
    """The same step, with the allowance empty: Maven cannot reach the repository and the attempt fails."""
    import yaml
    (worktree / "pom.xml").write_text(
        '<project xmlns="http://maven.apache.org/POM/4.0.0"><modelVersion>4.0.0</modelVersion>'
        '<groupId>demo</groupId><artifactId>proof</artifactId><version>1.0</version></project>')
    argv = yaml.safe_load((KIT / "java.yaml").read_text())["variants"]["maven"]["test"]
    adapter = CommandAdapter(dict(os.environ))
    ctx = _ctx(worktree, task_dir, argv, [])
    ctx.task_id = "test-java"
    log = tmp_path / "maven-denied.log"
    handle = adapter.start(ctx, harness("command"), log)
    result = adapter.wait(handle, 600)
    assert result.exit != "ok"
    assert "could not be resolved" in log.read_text() or "Could not transfer" in log.read_text()


# ---- the real sandbox: a host allowed for one step is reachable from it, and only from it ----------------------------

def _srt_curl(tmp_path, worktree, task_dir, domains, url):
    """Run `curl` under srt with the given allowance, as a command task. Returns the HTTP status or the curl exit."""
    folder = tmp_path / f"attempt-{len(domains)}-{abs(hash(url))}"
    folder.mkdir(exist_ok=True)
    adapter = CommandAdapter(dict(os.environ))
    ctx = _ctx(worktree, task_dir, ["curl", "-sS", "-o", "/dev/null", "-w", "%{http_code}", "--max-time", "20", url], domains)
    ctx.task_id = "probe"
    settings = adapter._settings(ctx, folder)
    r = subprocess.run(sandbox.srt_command(shutil.which("srt"), settings, ctx.cmd), cwd=worktree, capture_output=True,
                       text=True, timeout=120)
    return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()


@needs_srt
def test_a_command_under_srt_reaches_the_host_it_is_allowed_and_no_other(tmp_path, worktree, task_dir):
    """With repo.maven.apache.org allowed, a request to it answers; with the allowance empty the same request is refused."""
    url = "https://repo.maven.apache.org/maven2/"
    allowed_rc, allowed_out, _ = _srt_curl(tmp_path, worktree, task_dir, ["repo.maven.apache.org"], url)
    denied_rc, denied_out, _ = _srt_curl(tmp_path, worktree, task_dir, [], url)
    assert allowed_rc == 0 and allowed_out == "200", (allowed_rc, allowed_out)
    assert denied_rc != 0, (denied_rc, denied_out)


@needs_srt
def test_a_non_java_command_under_srt_is_refused_repo_maven_apache_org(tmp_path, worktree, task_dir):
    """The Maven host is allowed for the Java test task only. A command in another step, with no hosts, gets 403."""
    rc, out, err = _srt_curl(tmp_path, worktree, task_dir, [], "https://repo.maven.apache.org/maven2/")
    assert rc != 0 and out != "200", (rc, out, err)


@needs_srt
def test_the_factory_home_stays_unreadable_when_a_host_is_allowed(tmp_path, worktree, task_dir, factory_home):
    """A command with a host allowed still cannot read a file under the factory home."""
    canary = factory_home / "canary.txt"
    canary.write_text("secret\n")
    folder = tmp_path / "attempt-read"
    folder.mkdir()
    adapter = CommandAdapter(dict(os.environ))
    ctx = _ctx(worktree, task_dir, ["cat", str(canary)], ["repo.maven.apache.org"])
    settings = adapter._settings(ctx, folder)
    r = subprocess.run(sandbox.srt_command(shutil.which("srt"), settings, ctx.cmd), cwd=worktree, capture_output=True,
                       text=True, timeout=120)
    assert r.returncode != 0 and "secret" not in r.stdout


# ---- the real sandbox: the shipped Go test step, under srt, resolves a module through the proxy with the grant ----------

needs_go = pytest.mark.skipif(shutil.which("go") is None, reason="go is not on PATH (skipped cleanly)")


def _go_proxy_reachable() -> bool:
    import urllib.request
    try:
        urllib.request.urlopen("https://proxy.golang.org/", timeout=10).close()
        return True
    except Exception:
        return False


needs_go_proxy = pytest.mark.skipif(not _go_proxy_reachable(), reason="proxy.golang.org is not reachable (skipped cleanly)")


@needs_srt
@needs_go
@needs_go_proxy
def test_the_shipped_go_test_step_under_srt_downloads_a_module_with_its_grant_and_host(tmp_path, worktree, task_dir):
    """The shipped Go test step, under srt, with its one host and the trustd grant: go-cmp downloads and the test passes.
    Measured 2026-11-25 on a temp module (go 1.27.3, srt 0.0.83)."""
    import yaml
    (worktree / "go.mod").write_text("module probe\n\ngo 1.21\n\nrequire github.com/google/go-cmp v0.6.0\n")
    (worktree / "go.sum").write_text(  # a real repo has one; go-cmp v0.6.0 and its go.mod sums, from the proxy
        "github.com/google/go-cmp v0.6.0 h1:ofyhxvXcZhMsU5ulbFiLKl/XBFqE1GSq7atu8tAmTRI=\n"
        "github.com/google/go-cmp v0.6.0/go.mod h1:17dUlkBOakJ0+DkrSSNjCkIjxS6bF9zb3elmeNGIjoY=\n")
    (worktree / "probe_test.go").write_text(
        'package probe\n\nimport (\n\t"testing"\n\n\t"github.com/google/go-cmp/cmp"\n)\n\n'
        'func TestCmp(t *testing.T) {\n\tif d := cmp.Diff(1, 1); d != "" {\n\t\tt.Fatal(d)\n\t}\n}\n')
    argv = yaml.safe_load((KIT / "go.yaml").read_text())["variants"]["go"]["test"]
    adapter = CommandAdapter(dict(os.environ))
    ctx = _ctx(worktree, task_dir, argv, ["proxy.golang.org"], mach=["com.apple.trustd.agent"])
    ctx.task_id = "test-go"
    log = tmp_path / "go.log"
    handle = adapter.start(ctx, harness("command"), log)
    result = adapter.wait(handle, 600)
    assert result.exit == "ok", log.read_text()[-2000:]
    assert (task_dir / "test.junit.xml").is_file()


# ---- a per-step local-binding grant (issue 255, owner-approved 2026-11-29: Gradle and C# test steps only) ----

def test_a_step_that_names_local_binding_gets_it_in_its_settings_and_no_other_step_does(tmp_path):
    w = fixture(tmp_path, {"build.gradle": "", "src/A.java": "class A{}\n"})
    tc = toolchains.detect(w, CFG)[0]
    # Every Gradle step needs it (measured 2026-11-29); a Maven step, which has no lock service, does not.
    assert all(tc.network[step].local_binding is True for step in ("test", "format", "format_check", "lint", "build"))
    m = fixture(tmp_path / "m", {"pom.xml": "<project/>", "src/A.java": "class A{}\n"})
    mvn = toolchains.detect(m, CFG)[0]
    assert all(not n.local_binding for n in mvn.network.values())


def test_a_task_with_local_binding_writes_the_key_and_a_task_without_it_does_not(tmp_path):
    from factory_engine.adapters.worker import sandbox
    on = sandbox.srt_settings(tmp_path, tmp_path, domains=["services.gradle.org"], local_binding=True)
    off = sandbox.srt_settings(tmp_path, tmp_path, domains=["services.gradle.org"])
    assert on["network"]["allowLocalBinding"] is True
    assert "allowLocalBinding" not in off["network"]


def test_a_shipped_profile_only_grants_local_binding_to_the_gradle_steps_and_the_csharp_test_step():
    import yaml
    granted = set()
    for p in sorted(KIT.glob("*.yaml")):
        for vname, v in (yaml.safe_load(p.read_text()).get("variants") or {}).items():
            for step, spec in (v.get("network") or {}).items():
                if isinstance(spec, dict) and spec.get("local_binding") is True:
                    granted.add((p.stem, vname, step))
    # Gradle's file-lock service needs it for every step; C#'s needs it only for `test`, where vstest binds a listener.
    # The C# build passes without it (measured 2026-11-29).
    assert granted == {("java", "gradle", s) for s in ("test", "format", "format_check", "lint", "build")} | {("csharp", "dotnet", "test")}


def test_local_binding_on_a_skill_task_is_refused(tmp_path):
    text = ("name: t\ntype: t\nsink: pull_request\nstages:\n  - id: fix\n    tasks:\n"
            "      - {id: change, skill: implement, scope: ['**'], network: {local_binding: true}}\n")
    from factory_engine.errors import FactoryError
    from factory_engine.workflow import load_workflow
    repo = tmp_path / "repo"; (repo / ".factory" / "config" / "workflows").mkdir(parents=True)
    (repo / ".factory" / "config" / "workflows" / "t.yaml").write_text(text)
    with pytest.raises(FactoryError) as e:
        load_workflow(repo, CFG, "t")
    assert e.value.code == "config.invalid"


def _run_step_settings(tmp_path, monkeypatch, files, step, profile):
    from factory_engine.config import Config
    monkeypatch.setenv("FACTORY_HOME", str(tmp_path / "home"))
    wt = tmp_path / "wt"
    for rel, text in files.items():
        (wt / rel).parent.mkdir(parents=True, exist_ok=True)
        (wt / rel).write_text(text)
    tc = next(t for t in toolchains.detect(wt, Config(machine={}, repo={})) if t.name == profile)
    seen = {}
    monkeypatch.setattr(sandbox, "require_srt", lambda: "/usr/bin/true")
    monkeypatch.setattr(toolchains, "find_tool", lambda worktree, name: f"/bin/{name}")

    def fake_run(argv, **kw):
        seen["settings"] = json.loads(Path(argv[argv.index("-s") + 1]).read_text())
        seen["env"] = kw.get("env") or {}
        return subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr(toolchains.subprocess, "run", fake_run)
    toolchains.run_step(tc, step, wt, files=["src/main/java/A.java"], log=tmp_path / "step.log")
    return seen


GRADLE = {"build.gradle": "plugins { id 'java' }\n", "gradlew": "#!/bin/sh\n", "src/main/java/A.java": "class A {}\n"}


@pytest.mark.parametrize("step", ["format", "format_check", "lint"])
def test_a_gradle_step_with_local_binding_gets_allow_local_binding_through_run_step(tmp_path, monkeypatch, step):
    """#354: run_step dropped a profile step's local_binding, so Gradle's format and lint steps under srt failed with
    `SocketException: Operation not permitted`."""
    seen = _run_step_settings(tmp_path, monkeypatch, GRADLE, step, "java")
    assert seen["settings"]["network"].get("allowLocalBinding") is True


def test_a_step_without_local_binding_gets_no_allow_local_binding_through_run_step(tmp_path, monkeypatch):
    seen = _run_step_settings(tmp_path, monkeypatch, {"pyproject.toml": "[project]\nname = 'p'\n",
                                                     "src/main/java/A.java": "x = 1\n"}, "format", "python")
    assert "allowLocalBinding" not in seen["settings"]["network"]


def test_run_step_keeps_lc_ctype_like_every_other_sandboxed_command(tmp_path, monkeypatch):
    monkeypatch.setenv("LC_CTYPE", "UTF-8")
    seen = _run_step_settings(tmp_path, monkeypatch, GRADLE, "format", "java")
    assert seen["env"].get("LC_CTYPE") == "UTF-8"


def test_run_step_points_the_tool_caches_into_its_own_writable_folder(tmp_path, monkeypatch):
    """#354: the comment said the adapter set the cache variables for this step; none were set, so a tool wrote its cache
    under the home folder, which srt does not let it write. They now point into the step's own srt folder."""
    seen = _run_step_settings(tmp_path, monkeypatch, GRADLE, "format", "java")
    writable = seen["settings"]["filesystem"]["allowWrite"]
    for key in ("npm_config_cache", "PIP_CACHE_DIR", "GOCACHE"):
        assert any(seen["env"][key].startswith(w) for w in writable), (key, seen["env"][key], writable)
