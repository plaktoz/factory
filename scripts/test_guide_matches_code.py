"""docs/guide.html keeps its facts in one JSON block (`<script id="guide-data">`) and its pure logic in another
(`<script id="guide-logic">`). These tests hold both to the code:

- the workflow data must equal what `workflow_data()` derives from `factory/workflows/*.yaml`;
- the keyword, type and confidence data must equal the constants in `triage.py`;
- the page's own tick and triage functions run in Node and must agree with `tick.decide` and `triage_rules`;
- the commands, modules and functions the page names must exist.

After a workflow YAML change, refresh the block from the repo root with
`PYTHONPATH=factory/launcher:factory/engine factory/launcher/.venv/bin/python scripts/test_guide_matches_code.py --write`
(the launcher venv has PyYAML; the system python does not).
Run the tests from the repo root: python3 -m pytest scripts/test_guide_matches_code.py (needs PyYAML, Node, and
the factory packages, as CI installs them).
"""
from __future__ import annotations

import ast
import itertools
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "factory"
GUIDE = ROOT / "docs" / "guide.html"
DATA_RE = re.compile(r'(<script type="application/json" id="guide-data">)(.*?)(</script>)', re.S)
LOGIC_RE = re.compile(r'<script id="guide-logic">(.*?)</script>', re.S)
STAGE_KEYS = ("gate", "approval")
EDGE_KEYS = ("goto", "max", "route")


def _stage_view(stage: dict) -> dict:
    """The fields of a stage the guide shows, in the guide's shape."""
    view: dict = {"id": stage["id"]}
    if "tasks_from" in stage:
        view["tasks_from"] = stage["tasks_from"]
    else:
        view["tasks"] = [{k: t[k] for k in ("id", "skill", "cmd") if k in t} for t in stage["tasks"]]
    for key in STAGE_KEYS:
        if key in stage:
            view[key] = stage[key]
    for key in ("on_fail", "on_conflict"):
        if key in stage:
            view[key] = {k: stage[key][k] for k in EDGE_KEYS if k in stage[key]}
    if "on_reject" in stage:
        view["on_reject"] = stage["on_reject"]["goto"]
    return view


def request_workflows() -> list[str]:
    """Every workflow a request can run, plus triage; reviewer-eval is an evaluation, not a request."""
    return sorted(p.stem for p in (KIT / "workflows").glob("*.yaml") if p.stem != "reviewer-eval")


def workflow_data() -> dict:
    import yaml

    return {name: [_stage_view(s) for s in yaml.safe_load((KIT / "workflows" / f"{name}.yaml").read_text())["stages"]]
            for name in request_workflows()}


def run_statuses() -> list[str]:
    schema = json.loads((KIT / "schemas" / "run.schema.json").read_text())
    return schema["properties"]["status"]["enum"]


def _read() -> tuple[str, dict]:
    html = GUIDE.read_text()
    match = DATA_RE.search(html)
    assert match, "docs/guide.html has no guide-data block"
    return html, json.loads(match.group(2))


def write() -> None:
    """Refresh the derived parts of the data block from the code."""
    html, data = _read()
    data["workflows"] = workflow_data()
    data["tick"]["statuses"] = run_statuses()
    blob = json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    GUIDE.write_text(DATA_RE.sub(lambda m: m.group(1) + blob + m.group(3), html, count=1))


HTML, DATA = _read() if GUIDE.exists() else ("", {})


def _module_constant(path: Path, name: str):
    """A module-level literal, read with ast so the test does not import the engine."""
    for node in ast.parse(path.read_text()).body:
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        if any(isinstance(t, ast.Name) and t.id == name for t in targets):
            return ast.literal_eval(node.value)
    raise AssertionError(f"{path.name} has no constant {name}")


def _node(calls: list[list]) -> list:
    """Run the page's guide-logic script in Node: each call is [function name, *args after the data block]."""
    node = shutil.which("node")
    if node is None:
        import pytest

        pytest.skip("Node is not on PATH; the page's own logic is unchecked (GitHub's ubuntu runners ship it)")
    logic = LOGIC_RE.search(HTML)
    assert logic, "docs/guide.html has no guide-logic block"
    program = (logic.group(1) + "\nconst D=JSON.parse(process.argv[1]),calls=JSON.parse(process.argv[2]);"
               "process.stdout.write(JSON.stringify(calls.map(([f,...a])=>GuideLogic[f](D,...a))));")
    out = subprocess.run([node, "-e", program, json.dumps(DATA), json.dumps(calls)],
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def test_the_workflow_data_is_what_the_yaml_gives():
    assert DATA["workflows"] == workflow_data(), "run: python3 scripts/test_guide_matches_code.py --write"


def test_the_status_list_is_the_run_schema_enum():
    assert DATA["tick"]["statuses"] == run_statuses(), "run: python3 scripts/test_guide_matches_code.py --write"


def test_triage_keywords_type_map_and_confidence_match_triage_py():
    triage = KIT / "engine" / "factory_engine" / "triage.py"
    assert DATA["keywords"] == {k: list(v) for k, v in _module_constant(triage, "KEYWORDS").items()}
    assert DATA["type_workflow"] == _module_constant(triage, "TYPE_WORKFLOW")
    assert DATA["one_shot"] == _module_constant(triage, "ONE_SHOT_WORKFLOW")
    assert DATA["confidence"]["rule"] == _module_constant(triage, "RULE_CONFIDENCE")
    assert DATA["confidence"]["keyword"] == _module_constant(triage, "KEYWORD_CONFIDENCE")
    triage_yaml = (KIT / "workflows" / "_triage.yaml").read_text()
    assert f"confidence_below: {DATA['confidence']['llm_below']}" in triage_yaml


def test_the_pages_tick_table_gives_what_tick_decide_gives_for_every_input():
    from factory_launcher import tick

    locks = ["free", "live", "stale"]  # lock.lock_status's three answers
    combos = list(itertools.product(run_statuses(), locks, *[(True, False)] * 3))
    page = _node([["tickDecide", *c] for c in combos])
    wrong = [(c, p["action"], tick.decide(c[0], c[1], c[2], answered=c[3], pr_changed=c[4]))
             for c, p in zip(combos, page) if p["action"] != tick.decide(c[0], c[1], c[2], answered=c[3], pr_changed=c[4])]
    assert wrong == []


TRIAGE_CASES = [
    # (title, body, labels, type, type_source, runbooks)
    ("Fix: add support for empty names", "", [], None, None, False),
    ("Login crashes on empty password", "", [], None, None, False),
    ("Bump ruff", "", [], None, None, False),
    ("Add CSV export", "", [], None, None, False),
    ("Add CSV export", "", [], None, None, True),
    ("Anything", "", ["bug"], None, None, False),
    ("Anything", "", ["bug", "chore"], None, None, False),
    ("Anything", "", [" Feature "], None, None, True),
    ("Fix the crash", "", ["chore"], "feature", "front_matter", False),
    ("Fix the crash", "", ["chore", "bug"], "feature", "front_matter", True),
    ("Fix the crash", "", ["chore"], "research", "explicit", False),
    ("réfix the parser", "", [], None, None, False),
    ("fix-up the prefix", "", [], None, None, False),
    ("Scaffold a new app from scratch", "", [], None, None, False),
    ("Tidy", "the build is BROKEN", [], None, None, False),
    ("Nothing here", "", [], None, None, False),
]


def test_the_pages_triage_gives_what_triage_rules_gives():
    from factory_engine import triage
    from factory_engine.config import Config
    from factory_engine.types import Request, Source

    page = _node([["triage", {"title": t, "body": b, "labels": labels, "type": ty, "type_source": ts, "runbooks": rb}]
                  for t, b, labels, ty, ts, rb in TRIAGE_CASES])
    wrong = []
    for (title, body, labels, rtype, source, runbooks), got in zip(TRIAGE_CASES, page):
        req = Request(request_id="r", source=Source("cli", "cli-1", title, body, labels, None, []), body_sha="",
                      repo="", title=title, type=rtype, type_source=source, priority=None, acceptance=[],
                      runbooks=["backend"] if runbooks else [])
        want = triage.triage_rules(req, Config(machine={}, repo={}))
        expected = {"type": want.type, "workflow": want.workflow, "confidence": want.confidence,
                    "type_source": want.type_source}
        if got != expected:
            wrong.append((title, got, expected))
    assert wrong == []


def test_the_command_router_matches_both_clis():
    from factory_engine import cli as engine_cli
    from factory_launcher import cli as launcher_cli

    commands = DATA["commands"]
    assert set(commands["launcher"]) == launcher_cli.MACHINE
    assert set(commands["installed"]) == launcher_cli.KIT_COMMANDS
    subcommands = next(a for a in engine_cli._parser()._actions if hasattr(a, "choices") and a.choices).choices
    for name in commands["snapshot"]:
        assert {a.dest for a in subcommands[name]._actions} & {"run", "runs"}, f"factory {name} takes no run id"
    for name in commands["notes"]:
        assert name in launcher_cli.MACHINE or name in subcommands, f"factory {name} does not exist"


def _defines(path: Path, name: str) -> bool:
    return re.search(rf"^\s*(async\s+)?(def|class)\s+{re.escape(name)}\b|^{re.escape(name)}\s*[:=]",
                     path.read_text(), re.M) is not None


def test_every_module_and_function_the_guide_names_exists():
    missing = [f"{path}: {name}" for path, _, names in DATA["modules"] for name in names
               if not _defines(KIT / path, name)]
    missing += [f"{path}: {name}" for _, path, name, _ in DATA["loop"] if not _defines(KIT / path, name)]
    assert missing == []


USAGE = "usage: PYTHONPATH=factory/launcher:factory/engine factory/launcher/.venv/bin/python scripts/test_guide_matches_code.py --write"


def main(argv: list[str]) -> int:
    if argv != ["--write"]:
        print(USAGE)
        return 1
    try:
        write()
    except ImportError as exc:
        print(f"{exc}. Run from the repo root with the launcher venv, which has PyYAML: {USAGE.removeprefix('usage: ')}")
        return 1
    print(f"refreshed {GUIDE.relative_to(ROOT)}")
    return 0


def test_a_missing_yaml_prints_the_interpreter_and_pythonpath_hint_and_fails(monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "yaml", None)
    monkeypatch.setattr(sys.modules[__name__], "write", workflow_data)
    assert main(["--write"]) != 0
    out = capsys.readouterr().out
    assert "PYTHONPATH" in out and "launcher" in out


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
