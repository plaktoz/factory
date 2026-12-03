"""E5 (feature-openspec.md section 6, ADR 2026-12-03-where-a-repo-lists-its-check-script, option A): a workflow's
policy.checks names the repo's check script and test config. Both gates deny them, so a track that edits one fails the
scope-diff gate, and a track that edits an ordinary file passes."""

from factory_engine import gitops
from factory_engine.types import Policy
from factory_engine import workflow as wf_mod
from factory_engine.config import Config


def test_a_policy_names_its_checks_and_defaults_to_none(tmp_path):
    repo = tmp_path / "repo"
    (repo / ".factory" / "config" / "workflows").mkdir(parents=True)
    (repo / ".factory" / "config" / "workflows" / "chore.yaml").write_text(
        "name: chore\ntype: chore\nsink: pull_request\n"
        "policy: {write: true, deny_paths: [], checks: [\"scripts/docs-check/**\", \"tests/gate.yaml\"]}\n"
        "stages:\n  - id: build\n    tasks:\n      - {id: backend, skill: implement, scope: [\"api/**\"], out: a.json}\n"
        "    gate: [{check: scope-diff}]\n")
    wf = wf_mod.load_workflow(repo, Config(machine={}, repo={}), "chore")
    assert wf.policy.checks == ["scripts/docs-check/**", "tests/gate.yaml"]
    assert Policy(write=True, deny_paths=[]).checks == []   # a policy with no checks keeps working


def test_an_edit_to_a_listed_check_fails_the_scope_diff_gate_and_an_ordinary_edit_passes():
    checks = ["scripts/docs-check/**", "tests/gate.yaml"]
    # the task's scope is wide, so only the deny decides
    bad = gitops.check_scope_diff_paths(["scripts/docs-check/records.py", "api/a.py"], scope=["**"], deny=checks)
    assert bad == ["scripts/docs-check/records.py"]
    assert gitops.check_scope_diff_paths(["api/a.py"], scope=["**"], deny=checks) == []
