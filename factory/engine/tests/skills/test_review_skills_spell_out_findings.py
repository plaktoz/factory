"""A reviewer skill that writes `review-findings` must say what a finding holds. The worker is sandboxed and cannot read
the schema or module 5, so a skill that only points at them gets a guess: the live feature run on 2026-12-15 had
`review-spec` add a `blocking` key and fail the gate three times."""

import json
from pathlib import Path

import pytest

KIT = Path(__file__).resolve().parents[3]  # factory/
OWN = KIT / "skills" / "own"
FINDING_KEYS = json.loads((KIT / "schemas" / "review-findings.schema.json").read_text())["properties"]["findings"]["items"]["properties"]
WRITERS = sorted(p.parent.name for p in OWN.glob("*/SKILL.md") if "`review-findings`" in p.read_text())


def test_the_skills_that_write_review_findings_are_found():
    assert {"review-spec", "review-standards", "review-security", "doubt"} <= set(WRITERS)


@pytest.mark.parametrize("name", WRITERS)
def test_a_skill_names_every_field_a_finding_may_hold(name):
    text = (OWN / name / "SKILL.md").read_text()
    missing = [k for k in FINDING_KEYS if f"`{k}`" not in text]
    assert not missing, f"{name} does not name {missing}; its worker cannot read the schema"
