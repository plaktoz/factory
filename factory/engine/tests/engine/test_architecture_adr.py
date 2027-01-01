"""#510, module 11: after the owner approves the architecture decision, an ADR named <date>-<run id>.md is in the run's
branch before the pull request opens. A repeat of delivery adds no second commit, and a run with no approved architecture
decision, or one whose packet changed after the answer, gets none."""

import json

from engine_helpers import chore_script
from test_architecture_stop import PACKET, RUN, STAGE, _packet

from factory_engine import decisions as D
from factory_engine import state
from factory_engine.gitops import git
from factory_engine.yamlio import load_yaml


def _approved(run_dir):
    packet = json.loads(PACKET)
    sha = D.request(run_dir, STAGE, 1, kind="decision", packet=packet)
    D.record(run_dir, STAGE, 1, packet_sha=sha, choices={"D1": "opt-a"}, by="owner", channel="cli", notes="")


def _adr_files(run):
    return git(run.worktree, "ls-tree", "-r", "--name-only", run.branch, "docs/adr").stdout.split()


def _commits(run):
    return int(git(run.worktree, "rev-list", "--count", run.branch).stdout)


def _deliver(new_run, engine, *, approve=True):
    run_dir = new_run()
    if approve:
        _approved(run_dir)
    script, writes = chore_script(run_dir)
    eng, _ = engine(script, writes)
    eng.run([RUN])
    return run_dir, eng, state.read_run(run_dir)


def test_an_approved_architecture_decision_puts_its_adr_in_the_branch_the_pull_request_opens_from(new_run, engine, prs):
    run_dir, eng, run = _deliver(new_run, engine)

    assert run.pr is not None and len(prs.prs) == 1
    [adr] = _adr_files(run)
    assert adr.startswith("docs/adr/") and adr.endswith(f"-{RUN}.md")
    text = git(run.worktree, "show", f"{run.branch}:{adr}").stdout
    assert load_yaml(text.split("---\n")[1])["topic"] == "architecture" and "Chosen: React and Vite" in text


def test_delivery_repeated_adds_no_second_adr_commit(new_run, engine):
    run_dir, eng, run = _deliver(new_run, engine)
    before = _commits(run)

    eng._write_adr(run, run_dir)

    assert _commits(run) == before and len(_adr_files(run)) == 1


def test_a_run_with_no_architecture_decision_writes_no_adr(new_run, engine):
    _, _, run = _deliver(new_run, engine, approve=False)

    assert run.pr is not None and _adr_files(run) == []


def test_a_decision_edited_after_its_answer_writes_no_adr(new_run, engine):
    run_dir = new_run()
    _approved(run_dir)
    path = D.decision_path(run_dir, STAGE, 1)
    doc = load_yaml(path.read_text(), file=str(path))
    doc["packet"]["decisions"][0]["title"] = "Something else entirely"
    path.write_text(json.dumps(doc))
    script, writes = chore_script(run_dir)
    eng, _ = engine(script, writes)
    eng.run([RUN])

    assert _adr_files(state.read_run(run_dir)) == []


def test_the_adr_is_written_from_the_highest_architecture_visit_not_the_last_in_file_order(new_run, engine):
    # `architecture.9.yaml` sorts after `architecture.10.yaml` as text (#510): the newest visit is the tenth.
    run_dir, eng, run = _deliver(new_run, engine)
    for visit, title in ((9, "Old visit nine"), (10, "New visit ten")):
        packet = _packet(title=title)
        sha = D.request(run_dir, STAGE, visit, kind="decision", packet=packet)
        D.record(run_dir, STAGE, visit, packet_sha=sha, choices={"D1": "opt-a"}, by="owner", channel="cli", notes="")
    D.decision_path(run_dir, STAGE, 1).unlink()
    from factory_engine import delivery
    text = delivery.write_adr(run_dir, run.worktree).read_text()
    assert "New visit ten" in text and "Old visit nine" not in text

