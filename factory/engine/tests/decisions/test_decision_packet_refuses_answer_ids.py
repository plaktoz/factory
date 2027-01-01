"""#516: a decision packet offers only its own options. Any approval id (approve, rework, reject) or blocked id
(retry, goto, skip, abort) among them is refused as `gate.schema`, not only an option set that equals one of those sets."""

import json

import pytest

from factory_engine import decisions as D

from decisions_helpers import architect_packet, decision, option


def check(tmp_path, *option_ids):
    d = decision(options=[option(i) for i in option_ids], recommend=option_ids[0])
    d["compare"]["a"], d["compare"]["b"] = option_ids[0], option_ids[1]
    path = tmp_path / "packet.json"
    path.write_text(json.dumps(architect_packet(d)))
    return D.decision_packet(path, "architecture")


def test_a_packet_with_only_its_own_options_passes(tmp_path):
    packet, gate = check(tmp_path, "postgres", "sqlite")
    assert gate.passed and packet is not None


@pytest.mark.parametrize("answer", sorted(D.APPROVAL_OPTIONS | D.BLOCKED_OPTIONS))
def test_an_answer_id_beside_its_own_options_is_refused(tmp_path, answer):
    packet, gate = check(tmp_path, "postgres", "sqlite", answer)
    assert packet is None and not gate.passed
    assert gate.code == "gate.schema"
    assert answer in gate.output_tail


def test_the_exact_approval_set_is_still_refused(tmp_path):
    packet, gate = check(tmp_path, *sorted(D.APPROVAL_OPTIONS))
    assert packet is None and gate.code == "gate.schema"
