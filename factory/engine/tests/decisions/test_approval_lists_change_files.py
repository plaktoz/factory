"""E2 (feature-openspec.md section 6, module 11): an approval page for a feature run lists the files of its change, so the
owner approves what is in them. A run with no change keeps the plain approval packet, unchanged."""

from factory_engine import decisions


def test_a_change_folder_lists_its_files_sorted_relative_to_the_change(tmp_path):
    change = tmp_path / "add-x"
    (change / "specs" / "api").mkdir(parents=True)
    (change / "proposal.md").write_text("why")
    (change / "tasks.md").write_text("tasks")
    (change / "specs" / "api" / "spec.md").write_text("spec")
    assert decisions.change_files(change) == ["proposal.md", "specs/api/spec.md", "tasks.md"]


def test_a_missing_change_folder_lists_no_files(tmp_path):
    assert decisions.change_files(tmp_path / "nope") == []


def test_an_approval_packet_for_a_change_lists_its_files_in_the_context(tmp_path):
    change = tmp_path / "add-x"
    change.mkdir()
    (change / "tasks.md").write_text("tasks")
    packet = decisions.approval_packet("plan", change)
    assert packet is not None
    assert packet["decisions"][0]["context"]["terms"] == {"Files in this change": "tasks.md"}


def test_a_run_with_no_change_keeps_the_plain_approval_packet():
    assert decisions.approval_packet("plan", None) is None
    plain = decisions._approval_packet("plan")
    assert plain["decisions"][0]["context"]["terms"] == {}
