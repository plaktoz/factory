"""E5 (feature-openspec.md section 6): a track may not change the specs or the decision records that judge it. The
shipped runbooks deny openspec/** and docs/adr/**, and deny wins over scope, so the scope-diff gate fails a write there."""

import pathlib

from factory_engine import gitops
from factory_engine.config import Config
from factory_engine import runbooks

KIT_REPO = pathlib.Path(__file__).resolve().parents[4]  # the repo root, where factory/runbooks lives
E5_DENY = ["openspec/**", "docs/adr/**"]


def test_every_shipped_feature_runbook_denies_the_specs_and_the_decision_records():
    for name in ["contract", "backend", "frontend"]:
        rb = runbooks.load_runbook(KIT_REPO, Config(machine={}, repo={}), name)
        for pattern in E5_DENY:
            assert pattern in rb.deny, f"{name} must deny {pattern} (E5)"


def test_a_track_write_to_a_spec_is_a_scope_violation_even_when_in_scope():
    # deny wins over scope: a backend track whose scope is wide still may not write its own spec.
    bad = gitops.check_scope_diff_paths(["openspec/changes/x/tasks.md", "services/api/a.py"],
                                        scope=["**"], deny=E5_DENY)
    assert bad == ["openspec/changes/x/tasks.md"]
