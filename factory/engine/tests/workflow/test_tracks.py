"""E8, the first half: read the tracks out of an approved tasks.md (feature-openspec.md Q20, Q49, section 5A).

A track is a `## N. Title (runbook: <name>[, needs: <n>[ <m>]])` heading. Its lines are the `- [ ]` items under it.
Building a task from a track's runbook is E9, not here: this module only reads the plan and refuses a bad one.
"""

import pytest

from factory_engine.errors import FactoryError
from factory_engine.tracks import Track, parse_tracks

PLAN = """\
## 1. Contract (runbook: contract)
- [ ] 1.1 Define `GET /reports?format=csv` in `api/openapi.yaml` (scenario: CSV flag)

## 2. Backend (runbook: backend, needs: 1)
- [ ] 2.1 Add the CSV renderer (scenario: CSV flag)
- [x] 2.2 Test the header row (scenario: CSV flag)

## 3. Frontend (runbook: frontend, needs: 1)
- [ ] 3.1 Add a "Download CSV" button (scenario: CSV flag)
"""


def test_each_runbook_heading_is_one_track_with_its_runbook_needs_and_lines():
    tracks = parse_tracks(PLAN)
    assert [t.id for t in tracks] == ["contract", "backend", "frontend"]
    assert [t.runbook for t in tracks] == ["contract", "backend", "frontend"]
    assert [t.needs for t in tracks] == [[], ["contract"], ["contract"]]
    assert [len(t.lines) for t in tracks] == [1, 2, 1]
    assert tracks[1].lines[1].startswith("- [x] 2.2")


def test_needs_names_the_section_numbers_it_waits_for_and_a_track_may_wait_for_two():
    plan = PLAN + "\n## 4. Docs (runbook: docs, needs: 2 3)\n- [ ] 4.1 Describe the flag\n"
    assert parse_tracks(plan)[3].needs == ["backend", "frontend"]


def test_a_track_id_is_its_runbook_so_a_runbook_named_twice_is_refused():
    plan = PLAN + "\n## 4. More backend (runbook: backend)\n- [ ] 4.1 More\n"
    with pytest.raises(FactoryError) as e:
        parse_tracks(plan)
    assert e.value.code == "config.invalid" and "backend" in e.value.message


def test_a_plan_with_no_track_is_refused_with_plan_no_tracks():
    """Q49: an empty plan is not a sign that no work is needed, so it blocks the run at plan."""
    for text in ("", "# Tasks\n\nNothing to do.\n", "## 1. Notes\n- [ ] 1.1 A task with no runbook\n"):
        with pytest.raises(FactoryError) as e:
            parse_tracks(text)
        assert e.value.code == "plan.no_tracks", text


def test_needs_that_names_a_missing_section_is_refused_with_the_section_named():
    plan = "## 1. Contract (runbook: contract)\n- [ ] 1.1 A\n\n## 2. Backend (runbook: backend, needs: 9)\n- [ ] 2.1 B\n"
    with pytest.raises(FactoryError) as e:
        parse_tracks(plan)
    assert e.value.code == "config.invalid" and "9" in e.value.message


def test_a_track_that_needs_itself_or_a_later_section_is_refused_so_the_order_is_acyclic():
    plan = "## 1. Backend (runbook: backend, needs: 2)\n- [ ] 1.1 A\n\n## 2. Contract (runbook: contract)\n- [ ] 2.1 B\n"
    with pytest.raises(FactoryError) as e:
        parse_tracks(plan)
    assert e.value.code == "config.invalid" and "earlier" in e.value.hint


def test_a_track_with_no_lines_is_refused_because_it_would_build_a_task_with_no_work():
    plan = "## 1. Contract (runbook: contract)\n\n## 2. Backend (runbook: backend, needs: 1)\n- [ ] 2.1 B\n"
    with pytest.raises(FactoryError) as e:
        parse_tracks(plan)
    assert e.value.code == "config.invalid" and "contract" in e.value.message


def test_a_heading_with_a_runbook_name_that_is_not_a_plain_name_is_refused():
    with pytest.raises(FactoryError) as e:
        parse_tracks("## 1. X (runbook: ../etc)\n- [ ] 1.1 A\n")
    assert e.value.code == "config.invalid"


def test_text_around_the_tracks_is_ignored_and_a_heading_inside_a_code_fence_is_not_a_track():
    plan = "Intro.\n\n```markdown\n## 9. Fake (runbook: fake)\n```\n\n" + PLAN + "\nTrailing note.\n"
    assert [t.id for t in parse_tracks(plan)] == ["contract", "backend", "frontend"]


def test_a_track_is_a_plain_value_object():
    t = Track(id="backend", runbook="backend", number=2, title="Backend", needs=["contract"], lines=["- [ ] 2.1 A"])
    assert t.number == 2 and t.title == "Backend"


def test_a_heading_with_no_runbook_ends_the_track_above_it_and_its_lines_are_not_credited_to_it():
    plan = ("## 1. Backend (runbook: backend)\n- [ ] 1.1 Real work\n\n"
            "## 2. Notes\n- [ ] 2.1 A line under a heading that names no runbook\n")
    (track,) = parse_tracks(plan)
    assert track.lines == ["- [ ] 1.1 Real work"]


# ---- E13: the engine ticks a passed track's lines in tasks.md, and a worker never does (Q23) ----------------------

from factory_engine.tracks import tick_track  # noqa: E402


def test_ticking_a_track_ticks_only_that_tracks_lines():
    out = tick_track(PLAN, "backend")
    assert "- [x] 2.1 Add the CSV renderer" in out and "- [x] 2.2 Test the header row" in out
    assert "- [ ] 1.1 Define" in out and "- [ ] 3.1 Add a" in out   # the contract and frontend tracks are untouched


def test_ticking_is_idempotent_and_keeps_every_other_byte():
    once = tick_track(PLAN, "backend")
    assert tick_track(once, "backend") == once
    assert once.replace("[x]", "[ ]") == PLAN.replace("[x]", "[ ]")   # only the boxes changed


def test_ticking_an_unknown_track_is_refused_with_the_tracks_that_exist():
    with pytest.raises(FactoryError) as e:
        tick_track(PLAN, "mobile")
    assert e.value.code == "config.invalid" and "contract" in e.value.hint


def test_a_line_inside_a_code_fence_is_never_ticked():
    plan = PLAN.replace("- [ ] 3.1", "```\n- [ ] 3.0 an example in a fence\n```\n- [ ] 3.1")
    out = tick_track(plan, "frontend")
    assert "- [ ] 3.0 an example in a fence" in out and "- [x] 3.1" in out
