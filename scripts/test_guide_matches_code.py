"""docs/guide.html carries its facts in one JSON block (`<script id="guide-data">`). These tests read that block and
check it against the code, so the simulator, the triage playground, the tick table and the command router fail here
when the code they copy changes.

Run from the repo root: python3 -m pytest scripts/test_guide_matches_code.py (needs PyYAML and the factory packages,
as CI installs them).
"""
from __future__ import annotations

import ast
import itertools
import json
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "factory"
GUIDE = ROOT / "docs" / "guide.html"


def _guide_data() -> dict:
    match = re.search(r'<script type="application/json" id="guide-data">(.*?)</script>', GUIDE.read_text(), re.S)
    assert match, "docs/guide.html has no guide-data block"
    return json.loads(match.group(1))


DATA = _guide_data()


def _module_constant(path: Path, name: str):
    """A module-level literal, read with ast so the test does not import the engine."""
    for node in ast.parse(path.read_text()).body:
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        if any(isinstance(t, ast.Name) and t.id == name for t in targets):
            return ast.literal_eval(node.value)
    raise AssertionError(f"{path.name} has no constant {name}")


def _stage_view(stage: dict) -> dict:
    """The fields of a stage the guide shows, in the guide's shape."""
    view: dict = {"id": stage["id"]}
    if "tasks_from" in stage:
        view["tasks_from"] = stage["tasks_from"]
    else:
        view["tasks"] = [{k: t[k] for k in ("id", "skill", "cmd") if k in t} for t in stage["tasks"]]
    if "gate" in stage:
        view["gate"] = stage["gate"]
    if "on_fail" in stage:
        view["on_fail"] = {k: stage["on_fail"][k] for k in ("goto", "max", "route") if k in stage["on_fail"]}
    if "on_reject" in stage:
        view["on_reject"] = stage["on_reject"]["goto"]
    if "approval" in stage:
        view["approval"] = stage["approval"]
    return view


@pytest.mark.parametrize("name", sorted(DATA["workflows"]))
def test_each_simulated_workflow_matches_its_yaml(name):
    stages = yaml.safe_load((KIT / "workflows" / f"{name}.yaml").read_text())["stages"]
    assert DATA["workflows"][name] == [_stage_view(s) for s in stages]


def test_the_simulator_covers_every_request_workflow_the_kit_ships():
    shipped = {p.stem for p in (KIT / "workflows").glob("*.yaml")} - {"reviewer-eval"}
    assert set(DATA["workflows"]) == shipped


def test_triage_keywords_type_map_and_confidence_match_triage_py():
    triage = KIT / "engine" / "factory_engine" / "triage.py"
    assert DATA["keywords"] == {k: list(v) for k, v in _module_constant(triage, "KEYWORDS").items()}
    assert DATA["type_workflow"] == _module_constant(triage, "TYPE_WORKFLOW")
    assert DATA["one_shot"] == _module_constant(triage, "ONE_SHOT_WORKFLOW")
    assert DATA["confidence"]["rule"] == _module_constant(triage, "RULE_CONFIDENCE")
    assert DATA["confidence"]["keyword"] == _module_constant(triage, "KEYWORD_CONFIDENCE")
    triage_yaml = (KIT / "workflows" / "_triage.yaml").read_text()
    assert f"confidence_below: {DATA['confidence']['llm_below']}" in triage_yaml


def _guide_tick(status: str, lock: str, repo: bool, answered: bool, pr: bool) -> str:
    """The page's tickDecide, in Python: the first rule that matches wins."""
    for rule in DATA["tick"]["rules"]:
        if rule.get("repo_missing"):
            if not repo:
                return rule["action"]
            continue
        if "status" in rule and status not in rule["status"]:
            continue
        if "lock" in rule and lock not in rule["lock"]:
            continue
        if rule.get("when") == "answered" and not answered:
            continue
        if rule.get("when") == "answered_or_pr" and not (answered or pr):
            continue
        return rule["action"]
    return DATA["tick"]["otherwise"]["action"]


def test_the_tick_table_gives_what_tick_decide_gives_for_every_input():
    from factory_launcher import tick

    assert {tick.START, tick.RESUME, tick.NOTHING, tick.MISSING} >= {r["action"] for r in DATA["tick"]["rules"]}
    combos = itertools.product(DATA["tick"]["statuses"], DATA["tick"]["locks"], *[(True, False)] * 3)
    wrong = [(s, l, r, a, p) for s, l, r, a, p in combos
             if _guide_tick(s, l, r, a, p) != tick.decide(s, l, r, answered=a, pr_changed=p)]
    assert wrong == []


def test_the_command_router_matches_both_clis():
    from factory_engine import cli as engine_cli
    from factory_launcher import cli as launcher_cli

    commands = DATA["commands"]
    assert set(commands["launcher"]) == launcher_cli.MACHINE
    assert set(commands["installed"]) == launcher_cli.KIT_COMMANDS
    engine_parser = engine_cli._parser()
    subcommands = next(a for a in engine_parser._actions if a.__class__.__name__ == "_SubParsersAction").choices
    for name in commands["snapshot"]:
        # A command routes to the run's snapshot when it names a run: it takes a `run`/`runs` argument.
        dests = {a.dest for a in subcommands[name]._actions}
        assert dests & {"run", "runs"}, f"{name} takes no run, so it does not run on a snapshot"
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


def test_the_tutorial_points_at_the_guide():
    assert "guide.html" in (ROOT / "docs" / "tutorial.md").read_text()
