"""Module 4 acceptance criteria: intake (pick-up, dedupe, invalid requests, run creation) and triage rules.

Each test runs against a temp git repo with a committed kit, a temp factory home, and FakeTracker for GitHub.
"""

import json
import os
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gitops"))
from gitutil import run as git_run  # noqa: E402

from factory_engine import intake, state  # noqa: E402
from factory_engine.adapters.tracker.fake import FakeTracker  # noqa: E402
from factory_engine.config import Config  # noqa: E402
from factory_engine.errors import FactoryError  # noqa: E402
from factory_engine.gh import GitHubTracker  # noqa: E402
from factory_engine.triage import check_type_resolved, triage_rules  # noqa: E402
from factory_engine.types import GateContext, GateSpec, Request, Source  # noqa: E402

KEY = "github.com/acme/report"


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / "home"
    monkeypatch.setattr(state, "factory_home", lambda env=None: h)
    return h


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "report"
    (r / "factory").mkdir(parents=True)
    (r / "factory" / "README.md").write_text("kit\n")
    (r / ".factory" / "config").mkdir(parents=True)
    (r / ".factory" / "config" / "factory.yaml").write_text("base_branch: main\ntracker: github\nharness: claude\n")
    subprocess.run(["git", "init", "-q", "-b", "main", str(r)], check=True)
    git_run(r, "add", "-A")
    git_run(r, "commit", "-q", "-m", "kit")
    (r / ".factory" / "inbox").mkdir(parents=True)
    return r


@pytest.fixture
def cfg(tmp_path):
    return Config(machine={"worktree_root": str(tmp_path / "wt"), "worktree_path": "{root}/{repo}/{run_id}"},
                  repo={"base_branch": "main", "repo_key": KEY})


@pytest.fixture
def tracker():
    return FakeTracker()


def issue(ref="acme/report#42", title="Login fails on expired token", body="Steps to reproduce...",
          labels=("bug",)):
    return Source(type="github", ref=ref, title=title, body=body, labels=list(labels), author="alice", files=[])


def inbox_file(repo, rel, text, age=60):
    p = repo / ".factory" / "inbox" / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    old = time.time() - age
    os.utime(p, (old, old))
    return p


def settle_folder(folder, age=60):
    old = time.time() - age
    for p in [folder, *folder.iterdir()]:
        os.utime(p, (old, old))


def runs_in(home):
    return sorted(p.name for p in (home / "runs" / KEY).iterdir()) if (home / "runs" / KEY).is_dir() else []


# --- pick-up: one submission is one run ---

def test_inbox_folder_of_three_files_gives_one_run(repo, cfg, tracker, home):
    folder = repo / ".factory" / "inbox" / "new-color"
    folder.mkdir()
    (folder / "a.md").write_text("---\ntitle: New color\ntype: feature\n---\nPart one.\n")
    (folder / "b.md").write_text("Part two.\n")
    (folder / "c.md").write_text("Part three.\n")
    settle_folder(folder)
    report = intake.sync(repo, cfg, tracker)
    assert len(report.created) == 1
    assert len(runs_in(home)) == 1
    req = json.loads((home / "runs" / KEY / runs_in(home)[0] / "request.json").read_text())
    assert req["title"] == "New color"
    assert "Part one." in req["source"]["body"] and "Part three." in req["source"]["body"]


def test_loose_markdown_file_gives_one_run(repo, cfg, tracker, home):
    inbox_file(repo, "pink.md", "---\ntitle: Pink header\n---\nBody.\n")
    report = intake.sync(repo, cfg, tracker)
    assert len(report.created) == 1
    assert len(runs_in(home)) == 1


def test_add_with_files_gives_one_run(repo, cfg, home):
    a = repo / "a.md"
    b = repo / "b.md"
    a.write_text("First file.\n")
    b.write_text("Second file.\n")
    ref = intake.add(repo, cfg, "Two files", files=[a, b])
    assert runs_in(home) == [ref.run_id]


def test_folder_still_receiving_files_waits_for_ten_quiet_seconds(repo, cfg, tracker, home):
    folder = repo / ".factory" / "inbox" / "half-copied"
    folder.mkdir()
    (folder / "a.md").write_text("---\ntitle: Half copied\n---\nOne.\n")
    now = time.time()
    os.utime(folder / "a.md", (now, now))
    os.utime(folder, (now, now))
    assert intake.sync(repo, cfg, tracker).created == []
    assert runs_in(home) == []
    settle_folder(folder, age=11)
    assert len(intake.sync(repo, cfg, tracker).created) == 1
    assert len(runs_in(home)) == 1


# --- dedupe ---

def test_same_source_ref_and_body_never_creates_a_second_run(repo, cfg, tracker, home):
    tracker.add(issue())
    first = intake.sync(repo, cfg, tracker)
    second = intake.sync(repo, cfg, tracker)
    assert len(first.created) == 1
    assert second.created == [] and second.duplicates == ["acme/report#42"]
    assert len(runs_in(home)) == 1


def test_a_duplicate_found_in_the_archive_is_skipped(repo, cfg, tracker, home):
    body_sha = intake.normalize(issue(), cfg).body_sha
    archive = home / "archive" / KEY / "2026-10"
    archive.mkdir(parents=True)
    req = {"source": {"ref": "acme/report#42"}, "body_sha": body_sha}
    with zipfile.ZipFile(archive / "old-run-abcde.zip", "w") as z:
        z.writestr("old-run-abcde/request.json", json.dumps(req))
    tracker.add(issue())
    report = intake.sync(repo, cfg, tracker)
    assert report.created == [] and report.duplicates == ["acme/report#42"]


def test_a_markdown_status_write_does_not_change_dedupe(repo, cfg, tracker, home):
    inbox_file(repo, "stable.md", "---\ntitle: Stable\n---\nSame body.\n")
    intake.sync(repo, cfg, tracker)
    text = (repo / ".factory" / "inbox" / "processed" / "stable.md").read_text()
    assert "factory_run:" in text
    report = intake.sync(repo, cfg, tracker)
    assert report.created == [] and len(runs_in(home)) == 1


def test_a_changed_body_while_the_run_is_active_logs_and_raises_attention(repo, cfg, tracker, home):
    tracker.add(issue())
    run_id = intake.sync(repo, cfg, tracker).created[0].run_id
    tracker.items[0] = issue(body="A different body after an edit.")
    report = intake.sync(repo, cfg, tracker)
    assert report.created == [] and report.changed == ["acme/report#42"]
    assert runs_in(home) == [run_id]
    run_dir = home / "runs" / KEY / run_id
    events = [e.type for e in state.read_events(run_dir)]
    assert "request_changed" in events
    run = state.read_run(run_dir)
    assert run.attention is not None and run.attention.kind == "request_changed"
    assert run.status == "pending"


def test_the_same_ref_with_a_changed_body_never_starts_a_second_run_through_intake(repo, cfg, tracker, home):
    """Module 4: a repeat sync of the same source ref and body hash never creates a second run. A changed body is not a
    duplicate: while its run is active it is logged, and no second run starts; the body-hash half is checked here."""
    tracker.add(issue())
    first = intake.sync(repo, cfg, tracker).created[0]
    original_sha = state.read_run(first.run_dir).request.body_sha
    tracker.items[0] = issue(body="A different body after an edit.")
    second = intake.sync(repo, cfg, tracker)
    assert second.created == [] and second.duplicates == []
    assert runs_in(home) == [first.run_id]
    assert state.read_run(first.run_dir).request.body_sha == original_sha  # the run keeps the body it started with
    assert intake.normalize(issue(body="A different body after an edit."), cfg).body_sha != original_sha


def test_a_changed_body_logs_request_changed_once(repo, cfg, tracker, home):
    tracker.add(issue())
    run_id = intake.sync(repo, cfg, tracker).created[0].run_id
    tracker.items[0] = issue(body="edited")
    intake.sync(repo, cfg, tracker)
    intake.sync(repo, cfg, tracker)
    changed = [e for e in state.read_events(home / "runs" / KEY / run_id) if e.type == "request_changed"]
    assert len(changed) == 1


# --- invalid requests ---

def test_github_request_without_title_is_labelled_and_creates_no_run(repo, cfg, tracker, home):
    tracker.add(issue(title=""))
    report = intake.sync(repo, cfg, tracker)
    assert report.created == [] and report.invalid == ["acme/report#42"]
    assert tracker.last_status("acme/report#42") == "factory:invalid"
    comment = [c.comment for c in tracker.statuses if c.status == "factory:invalid"][0]
    assert "no title" in comment
    assert runs_in(home) == []


def test_invalid_github_request_is_marked_once(repo, cfg, tracker, home):
    tracker.add(issue(title=""))
    intake.sync(repo, cfg, tracker)
    # GitHub lists the label back on the issue after the status write; FakeTracker does not, so the test adds it.
    tracker.items[0] = issue(title="", labels=("bug", "factory:invalid"))
    intake.sync(repo, cfg, tracker)
    assert len([c for c in tracker.statuses if c.status == "factory:invalid"]) == 1


def test_markdown_request_without_title_gets_factory_error_and_no_run(repo, cfg, tracker, home):
    path = inbox_file(repo, "untitled.md", "Just a body, no heading or title.\n")
    report = intake.sync(repo, cfg, tracker)
    assert report.created == [] and report.invalid == [".factory/inbox/untitled.md"]
    assert "factory_error:" in path.read_text()
    assert runs_in(home) == []


def test_unknown_type_is_refused_with_the_reason(repo, cfg, tmp_path):
    path = tmp_path / "typed.md"
    path.write_text("---\ntype: weird\n---\nbody\n")
    src = Source(type="markdown", ref="typed.md", title="t", body="body", labels=[], author=None, files=[path])
    with pytest.raises(FactoryError) as e:
        intake.normalize(src, cfg)
    assert e.value.code == "intake.invalid" and "weird" in e.value.message


def test_broken_front_matter_is_invalid_and_does_not_stop_the_sync(repo, cfg, tracker, home):
    bad = inbox_file(repo, "broken.md", "---\ntitle: [unclosed\n---\nBody.\n")
    tracker.add(issue())
    report = intake.sync(repo, cfg, tracker)
    assert report.invalid == [".factory/inbox/broken.md"]
    assert len(report.created) == 1
    assert "factory_error:" in bad.read_text()


# --- the GitHub sync limit (decision issue-sync-limit-and-warning) ---

class RecordingGh:
    """A gh runner that lists `count` open issues with no title (so each is invalid and no run is made) and records every call."""

    def __init__(self, count):
        self.calls = []
        self.issues = json.dumps([{"number": n, "title": "", "body": "", "labels": [{"name": "factory"}], "author": None,
                                   "updatedAt": "2026-11-01T00:00:00Z"} for n in range(1, count + 1)])

    def __call__(self, args):
        self.calls.append(args)
        out = self.issues if args[:2] == ["issue", "list"] else ""
        return subprocess.CompletedProcess(args, 0, out, "")


def intake_events(home):
    path = home / "intake" / KEY / "events.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def test_200_issues_write_a_sync_limit_reached_line_to_the_intake_log(repo, cfg, home):
    intake.sync(repo, cfg, GitHubTracker("acme/report", RecordingGh(200)))
    [event] = [e for e in intake_events(home) if e["type"] == "sync_limit_reached"]
    assert event["data"]["limit"] == 200
    assert "200" in event["data"]["message"] and "not read" in event["data"]["message"]
    assert "acme/report" in event["data"]["message"]


def test_199_issues_write_no_sync_limit_reached_line(repo, cfg, home):
    intake.sync(repo, cfg, GitHubTracker("acme/report", RecordingGh(199)))
    assert [e for e in intake_events(home) if e["type"] == "sync_limit_reached"] == []
    assert len([e for e in intake_events(home) if e["type"] == "request_invalid"]) == 199


# --- run id ---

def test_run_id_avoids_an_existing_branch(repo, cfg, home, monkeypatch):
    git_run(repo, "branch", "fix-login-aaaaa")  # the first candidate the stub below produces is taken

    class Stub:
        def __init__(self):
            self.n = 0

        def choice(self, alphabet):
            self.n += 1
            return "a" if self.n <= 5 else "b"

    monkeypatch.setattr(state, "secrets", Stub())
    ref = intake.add(repo, cfg, "Fix login")
    assert ref.run_id == "fix-login-bbbbb"


def test_run_id_format_is_slug_then_five_characters(repo, cfg, home):
    ref = intake.add(repo, cfg, "Pink header colour!")
    assert len(ref.run_id.rsplit("-", 1)[1]) == 5
    assert ref.run_id.startswith("pink-header-colour-")


def test_a_run_id_taken_under_another_repo_key_is_avoided(repo, cfg, home, monkeypatch):
    """Acceptance (module 6A): run ids are unique across the whole factory home, not only within one repo. The
    first candidate is held by a run folder under a different repo key; the next candidate must be used."""
    (home / "runs" / "github.com/acme/other" / "fix-login-aaaaa").mkdir(parents=True)

    class Stub:
        def __init__(self):
            self.n = 0

        def choice(self, alphabet):
            self.n += 1
            return "a" if self.n <= 5 else "d"

    monkeypatch.setattr(state, "secrets", Stub())
    assert intake.add(repo, cfg, "Fix login").run_id == "fix-login-ddddd"


def test_run_id_never_matches_an_existing_run_folder(repo, cfg, tracker, home, monkeypatch):
    (home / "runs" / KEY / "fix-login-aaaaa").mkdir(parents=True)

    class Stub:
        def __init__(self):
            self.n = 0

        def choice(self, alphabet):
            self.n += 1
            return "a" if self.n <= 5 else "c"

    monkeypatch.setattr(state, "secrets", Stub())
    assert intake.add(repo, cfg, "Fix login").run_id == "fix-login-ccccc"


# --- a created run ---

def test_created_run_has_request_run_json_paths_and_the_queued_label(repo, cfg, tracker, home):
    tracker.add(issue())
    ref = intake.sync(repo, cfg, tracker).created[0]
    run_dir = home / "runs" / KEY / ref.run_id
    assert (run_dir / "request.json").is_file()
    run = state.read_run(run_dir)
    assert run.workflow is None and run.status == "pending"
    assert run.paths["run_dir"] == str(run_dir)
    assert run.paths["repo"] == str(repo)
    assert tracker.last_status("acme/report#42") == "factory:queued"
    assert run.kit_hash


def test_worktree_and_branch_are_not_created_until_triage(repo, cfg, tracker, home):
    tracker.add(issue())
    ref = intake.sync(repo, cfg, tracker).created[0]
    run = state.read_run(ref.run_dir)
    assert not run.worktree.exists()
    branches = subprocess.run(["git", "-C", str(repo), "branch", "--list", ref.run_id],
                              capture_output=True, text=True).stdout
    assert branches.strip() == ""


def test_no_skill_shims_exist_before_triage_because_no_worktree_does(repo, cfg, tracker, home):
    """Shims are generated only inside a worktree, and intake never creates one, so nothing shim-shaped exists yet:
    no `factory-*` link under the reserved worktree and no shim exclude pattern written to the repo (module 10)."""
    tracker.add(issue())
    ref = intake.sync(repo, cfg, tracker).created[0]
    run = state.read_run(ref.run_dir)
    assert not run.worktree.exists()
    shims = [p for p in repo.rglob("factory-*") if ".git" not in p.parts]
    assert shims == [], f"intake made shim-shaped folders before triage: {shims}"
    assert not (run.worktree / ".claude" / "skills").exists()
    exclude = repo / ".git" / "info" / "exclude"
    assert not exclude.exists() or ".claude/skills/factory-*" not in exclude.read_text()


def test_markdown_request_file_gets_factory_run_front_matter(repo, cfg, tracker, home):
    path = inbox_file(repo, "gets-status.md", "---\ntitle: Gets status\n---\nBody.\n")
    ref = intake.sync(repo, cfg, tracker).created[0]
    text = (path.parent / "processed" / path.name).read_text()
    assert f"factory_run: {ref.run_id}" in text and "factory_status: queued" in text


# --- triage rules ---

def make_request(*, type=None, type_source=None, labels=(), title="Plain title", body="Plain body.", runbooks=()):
    src = Source(type="github", ref="acme/report#7", title=title, body=body, labels=list(labels), author=None, files=[])
    return Request(request_id="gh-7", source=src, body_sha="abc", repo="report", title=title, type=type,
                   type_source=type_source, priority=None, acceptance=[], runbooks=list(runbooks))


def test_explicit_type_wins_over_every_other_rule(cfg):
    req = make_request(type="research", type_source="explicit", labels=("bug",), title="Fix crash")
    r = triage_rules(req, cfg)
    assert (r.type, r.workflow, r.type_source) == ("research", "research", "explicit")


def test_a_type_label_wins_over_front_matter_and_keywords(cfg):
    req = make_request(type="chore", type_source="front_matter", labels=("feature",), title="Fix crash")
    r = triage_rules(req, cfg)
    assert (r.type, r.type_source) == ("feature", "label")
    assert r.workflow == "feature-oneshot"   # no runbook is named, so the request is one-shot


# --- #476: the `architecture` label reaches the run's request from every source, and only that label asks ----------

def _request_of(home):
    return state.read_run(home / "runs" / KEY / runs_in(home)[0]).request


@pytest.mark.parametrize("source", ["github", "markdown", "add"])
def test_the_architecture_label_reaches_the_runs_request_from_each_source(repo, cfg, tracker, home, source):
    from factory_engine.triage import asks_architecture
    if source == "github":
        tracker.add(issue(title="Add the CSV export", labels=("factory", "feature", "Architecture")))
        intake.sync(repo, cfg, tracker)
    elif source == "markdown":
        inbox_file(repo, "export.md", "---\ntitle: Add the CSV export\nlabels: [feature, architecture]\n---\nBody.\n")
        intake.sync(repo, cfg, tracker)
    else:
        spec = repo / "export.md"
        spec.write_text("---\nlabels: architecture\n---\nExport it.\n")
        intake.add(repo, cfg, "Add the CSV export", files=[spec])
    request = _request_of(home)
    assert "architecture" in [lab.strip().lower() for lab in request.source.labels]
    assert asks_architecture(request)


def test_only_the_architecture_label_asks_and_it_does_not_change_the_type(cfg):
    from factory_engine.triage import asks_architecture
    req = make_request(labels=("feature", "architecture"), title="Add export", runbooks=("backend",))
    assert asks_architecture(req) and triage_rules(req, cfg).workflow == "feature"
    assert not asks_architecture(make_request(labels=("feature", "architectural")))
    assert not asks_architecture(make_request(body="We need an architecture decision."))


def test_front_matter_type_wins_over_keywords(cfg):
    req = make_request(type="chore", type_source="front_matter", title="Fix crash")
    r = triage_rules(req, cfg)
    assert (r.type, r.type_source) == ("chore", "front_matter")


def test_keyword_rule_records_its_source_and_workflow(cfg):
    r = triage_rules(make_request(title="Login fails on expired token"), cfg)
    assert (r.type, r.workflow, r.type_source) == ("bug", "bug-fix", "keyword")
    assert 0 < r.confidence < 1


def test_no_rule_decides_gives_no_type_for_the_llm_to_fill(cfg):
    r = triage_rules(make_request(title="Thoughts on the roadmap", body="Open question."), cfg)
    assert r.type is None and r.workflow is None and r.confidence == 0.0
    assert r.type_source == "keyword"


def test_several_keyword_types_do_not_guess(cfg):
    r = triage_rules(make_request(title="Investigate and fix the login bug"), cfg)
    assert r.type is None


def test_the_rules_never_return_llm(cfg):
    for req in (make_request(), make_request(title="Add a button"), make_request(type="bug", type_source="explicit")):
        assert triage_rules(req, cfg).type_source != "llm"


def test_type_resolved_gate_passes_only_with_a_type_and_workflow(tmp_path, cfg):
    out = tmp_path / "triage.json"
    spec = GateSpec(kind="check", cmd=None, check="type-resolved", schema=None, args={})

    def ctx():
        return GateContext(run=None, stage="triage", task_id="classify", worktree=tmp_path, task_dir=None,
                           artifact=out, task_base=None, scope=[], deny=[], cfg=cfg)

    assert not check_type_resolved(spec, ctx()).passed
    out.write_text(json.dumps({"type": None, "workflow": None}))
    assert not check_type_resolved(spec, ctx()).passed
    out.write_text(json.dumps({"type": "bug", "workflow": "bug-fix"}))
    assert check_type_resolved(spec, ctx()).passed


# --- triage candidates: only workflows that load ---

def _kit_loads(repo, cfg):
    """The driver's `loads`: a workflow loads when module 5's loader accepts it. Used here to test against the real kit."""
    from factory_engine.workflow import load_workflow

    def loads(wid):
        try:
            load_workflow(repo, cfg, wid)
            return True
        except FactoryError:
            return False
    return loads


def test_triage_candidates_offer_only_workflows_that_load(repo, cfg):
    from factory_engine.triage import TYPE_WORKFLOW, triage_candidates
    loads = _kit_loads(repo, cfg)
    offered = [wid for wid, _, _ in triage_candidates(make_request(title="Something vague"), loads)]
    assert offered == sorted(offered)  # equal keyword hits (none) fall back to workflow id order
    assert offered and all(loads(wid) for wid in offered)
    # the shipped kit has bug-fix, chore, research and the one-shot feature workflow (a request names no runbook, so
    # feature offers feature-oneshot); new-app is phase 1b and does not load yet
    assert set(offered) == {"bug-fix", "chore", "feature-oneshot", "research"}
    assert set(TYPE_WORKFLOW.values()) - set(offered) == {"new-app", "feature"}


def test_a_workflow_that_does_not_load_is_never_offered_even_when_its_keywords_match(repo, cfg):
    from factory_engine.triage import triage_candidates
    req = make_request(title="Scaffold a new app from scratch and investigate the options")  # new-app, research words
    ids = [wid for wid, _, _ in triage_candidates(req, _kit_loads(repo, cfg))]
    assert "new-app" not in ids and "research" in ids


def test_triage_offers_research_first_for_a_request_that_says_compare(repo, cfg):
    """AC-1 of #474: research.yaml loads, so a request that says "compare" is offered research first."""
    from factory_engine.triage import triage_candidates
    req = make_request(title="Compare the two vendors' seat prices")
    ids = [wid for wid, _, _ in triage_candidates(req, _kit_loads(repo, cfg))]
    assert ids[0] == "research"


def test_the_shipped_feature_workflow_is_offered_first_for_a_feature_request(repo, cfg):
    from factory_engine.triage import triage_candidates
    req = make_request(title="Add support for dark mode and implement the toggle")  # feature keywords only, no runbook
    ids = [wid for wid, _, _ in triage_candidates(req, _kit_loads(repo, cfg))]
    assert ids[0] == "feature-oneshot"  # no runbook named, so the feature request is one-shot
    planned = [wid for wid, _, _ in triage_candidates(make_request(title=req.title, runbooks=["backend"]),
                                                      _kit_loads(repo, cfg))]
    assert planned[0] == "feature"


def test_a_request_with_the_word_add_routes_to_the_shipped_feature_workflow(repo, cfg):
    """The route that failed before item 58: keyword triage picked `feature`, and loading it raised config.invalid."""
    from factory_engine.workflow import load_workflow
    r = triage_rules(make_request(title="Add a CSV export", runbooks=["backend"]), cfg)
    assert r.workflow == "feature"
    assert load_workflow(repo, cfg, r.workflow).name == "feature"


@pytest.mark.parametrize("how", [
    dict(type="feature", type_source="explicit"),
    dict(type="feature", type_source="front_matter"),
    dict(labels=("feature",)),
    dict(title="Add a CSV export"),
])
def test_a_feature_request_that_names_no_runbook_resolves_to_the_one_shot_workflow(cfg, how):
    """Q19, Q28, section 10A item 11: the same type `feature`, and the workflow is chosen by the `runbooks` list."""
    r = triage_rules(make_request(**how), cfg)
    assert (r.type, r.workflow) == ("feature", "feature-oneshot")


@pytest.mark.parametrize("how", [
    dict(type="feature", type_source="explicit"),
    dict(labels=("feature",)),
    dict(title="Add a CSV export"),
])
def test_a_feature_request_that_names_runbooks_resolves_to_the_planned_workflow(cfg, how):
    r = triage_rules(make_request(runbooks=["contract", "backend"], **how), cfg)
    assert (r.type, r.workflow) == ("feature", "feature")


def test_the_other_types_are_unchanged_by_the_one_shot_rule(cfg):
    assert triage_rules(make_request(type="chore", type_source="explicit"), cfg).workflow == "chore"
    assert triage_rules(make_request(title="Login fails on expired token"), cfg).workflow == "bug-fix"


def test_the_one_shot_workflow_loads_and_the_type_resolved_gate_accepts_it(repo, cfg, tmp_path):
    """triage.json keeps type `feature` and names the other workflow; the schema and the gate accept the pair."""
    from factory_engine.types import GateContext, GateSpec
    from factory_engine.workflow import load_workflow
    r = triage_rules(make_request(title="Add a CSV export"), cfg)
    assert load_workflow(repo, cfg, r.workflow).type == "feature"
    artifact = tmp_path / "triage.json"
    artifact.write_text(json.dumps({"schema_version": 1, "type": r.type, "workflow": r.workflow,
                                    "confidence": r.confidence, "type_source": r.type_source}))
    ctx = GateContext(run=None, stage="triage", task_id=None, worktree=tmp_path, task_dir=tmp_path, artifact=artifact,
                      task_base=None, scope=[], deny=[], cfg=cfg)
    assert check_type_resolved(GateSpec("check", None, "type-resolved", None, {}), ctx).passed


def test_workflow_for_names_the_one_shot_workflow_only_for_a_feature_with_no_runbook():
    from factory_engine.triage import workflow_for
    assert workflow_for("feature", make_request()) == "feature-oneshot"
    assert workflow_for("feature", make_request(runbooks=["backend"])) == "feature"
    assert workflow_for("chore", make_request()) == "chore"


def test_the_better_keyword_match_is_offered_first(cfg):
    from factory_engine.triage import triage_candidates
    req = make_request(title="Login crash after upgrade", body="It fails with an exception on every call.")
    first, second = triage_candidates(req, lambda wid: wid in {"bug-fix", "chore"})
    assert first[0] == "bug-fix" and "crash" in first[2]
    assert second[0] == "chore"


def test_candidates_never_exceed_the_packets_four_options(cfg):
    from factory_engine.triage import triage_candidates
    assert len(triage_candidates(make_request(), lambda wid: True)) == 4


def test_with_fewer_than_two_loading_workflows_the_list_is_too_short_for_a_triage_stop(cfg):
    from factory_engine.triage import triage_candidates
    assert len(triage_candidates(make_request(), lambda wid: wid == "bug-fix")) == 1
    assert triage_candidates(make_request(), lambda wid: False) == []


def test_the_candidates_make_a_valid_triage_packet(repo, cfg):
    from factory_engine import decisions as D
    from factory_engine.triage import triage_candidates
    from factory_engine.validate import validate
    packet = D.triage_packet(triage_candidates(make_request(), _kit_loads(repo, cfg)))
    validate(packet, "packet")


# --- E3 (feature-openspec.md section 6): a request names its change and its runbooks --------------------------------

def _markdown(tmp_path, text):
    path = tmp_path / "feature.md"
    path.write_text(text)
    return Source(type="markdown", ref="feature.md", title="Add CSV export", body="body", labels=[], author=None, files=[path])


def test_a_request_names_its_change_and_runbooks_from_its_front_matter(cfg, tmp_path):
    req = intake.normalize(_markdown(tmp_path, "---\nchange: add-csv-export\nrunbooks: [contract, backend]\n---\nBody.\n"), cfg)
    assert req.change == "add-csv-export"
    assert req.runbooks == ["contract", "backend"]


def test_a_request_with_no_runbooks_is_one_shot_with_empty_runbooks(cfg, tmp_path):
    req = intake.normalize(_markdown(tmp_path, "---\ntype: chore\n---\nBody.\n"), cfg)
    assert req.change is None and req.runbooks == []


def test_a_malformed_runbooks_line_is_refused_with_the_reason(cfg, tmp_path):
    with pytest.raises(FactoryError) as e:
        intake.normalize(_markdown(tmp_path, "---\nchange: add-csv-export\nrunbooks: backend\n---\nBody.\n"), cfg)
    assert e.value.code == "intake.invalid" and "runbooks" in e.value.message


def test_a_change_id_must_be_a_plain_folder_name(cfg, tmp_path):
    with pytest.raises(FactoryError) as e:
        intake.normalize(_markdown(tmp_path, "---\nchange: ../secrets\n---\nBody.\n"), cfg)
    assert e.value.code == "intake.invalid" and "change" in e.value.message


def test_change_and_runbooks_survive_a_run_json_round_trip(repo, cfg, tracker, home, tmp_path):
    """The request is written into run.json and read back, so a later stage sees what intake read."""
    path = inbox_file(repo, "csv.md", "---\ntitle: Add CSV export\nchange: add-csv-export\nrunbooks: [contract, backend]\n---\nBody.\n")
    ref = intake.sync(repo, cfg, tracker).created[0]
    run = state.read_run(ref.run_dir)
    assert run.request.change == "add-csv-export"
    assert run.request.runbooks == ["contract", "backend"]


def test_a_run_json_written_before_these_fields_still_reads(repo, cfg, tracker, home):
    """A run in flight at upgrade has no change or runbooks in run.json. It reads as a one-shot request."""
    import json
    inbox_file(repo, "plain.md", "---\ntitle: Plain request\n---\nBody.\n")
    ref = intake.sync(repo, cfg, tracker).created[0]
    doc = json.loads((ref.run_dir / "run.json").read_text())
    doc["request"].pop("change", None)
    doc["request"].pop("runbooks", None)
    (ref.run_dir / "run.json").write_text(json.dumps(doc))
    run = state.read_run(ref.run_dir)
    assert run.request.change is None and run.request.runbooks == []


# --- processed requests move out of the inbox (housekeeping, "Processed markdown requests") ---

def test_a_picked_up_markdown_request_moves_to_processed_and_a_second_sync_ignores_it(repo, cfg, tracker, home):
    inbox_file(repo, "moves.md", "---\ntitle: Moves\n---\nBody.\n")
    first = intake.sync(repo, cfg, tracker)
    inbox = repo / ".factory" / "inbox"
    assert len(first.created) == 1 and first.unmoved == []
    assert not (inbox / "moves.md").exists()
    assert f"factory_run: {first.created[0].run_id}" in (inbox / "processed" / "moves.md").read_text()
    second = intake.sync(repo, cfg, tracker)
    assert second.created == [] and second.duplicates == [] and len(runs_in(home)) == 1


def test_a_picked_up_inbox_folder_moves_whole_to_processed(repo, cfg, tracker, home):
    inbox_file(repo, "bundle/a.md", "---\ntitle: Bundle\n---\nOne.\n")
    inbox_file(repo, "bundle/b.md", "Two.\n")
    settle_folder(repo / ".factory" / "inbox" / "bundle")
    assert len(intake.sync(repo, cfg, tracker).created) == 1
    inbox = repo / ".factory" / "inbox"
    assert not (inbox / "bundle").exists() and (inbox / "processed" / "bundle" / "b.md").is_file()


def test_a_request_named_like_a_processed_one_does_not_overwrite_it(repo, cfg, tracker, home):
    inbox_file(repo, "processed/same.md", "---\ntitle: Old\n---\nOld.\n")
    inbox_file(repo, "same.md", "---\ntitle: New\n---\nNew.\n")
    assert len(intake.sync(repo, cfg, tracker).created) == 1
    processed = repo / ".factory" / "inbox" / "processed"
    assert sorted(p.name for p in processed.iterdir()) == ["same-2.md", "same.md"]
    assert "Old." in (processed / "same.md").read_text() and "New." in (processed / "same-2.md").read_text()


def test_a_request_that_cannot_be_moved_is_reported_and_intake_does_not_loop_on_it(repo, cfg, tracker, home):
    inbox = repo / ".factory" / "inbox"
    inbox_file(repo, "stuck.md", "---\ntitle: Stuck\n---\nBody.\n")
    inbox.chmod(0o500)
    try:
        first = intake.sync(repo, cfg, tracker)
        second = intake.sync(repo, cfg, tracker)
    finally:
        inbox.chmod(0o700)
    ref = ".factory/inbox/stuck.md"
    assert len(first.created) == 1 and first.unmoved == [ref]
    assert second.created == [] and second.unmoved == [ref] and len(runs_in(home)) == 1


def test_a_moved_request_is_the_file_its_run_reads_and_writes(repo, cfg, tracker, home):
    """Review of round 2: notify and the comment sink read `request.source.files`, so after the move the run must name
    the file in `processed/`, not the inbox path it was picked up from. A name already in `processed/` gets `-2`."""
    inbox_file(repo, "processed/same.md", "---\ntitle: Old\n---\nOld.\n")
    inbox_file(repo, "same.md", "---\ntitle: New\n---\nNew.\n")
    ref = intake.sync(repo, cfg, tracker).created[0]
    files = state.read_run(ref.run_dir).request.source.files
    assert [Path(f).name for f in files] == ["same-2.md"]
    assert all(Path(f).is_file() for f in files)
    assert "New." in Path(files[0]).read_text()
    assert [Path(f).name for f in json.loads((ref.run_dir / "request.json").read_text())["source"]["files"]] == ["same-2.md"]



def _left_in_the_inbox(repo, cfg, tracker, home, monkeypatch):
    """Second review of round 2: the move after `_create` fails (or the process dies before it). The next sync moves the
    file to the path the run recorded, so the run reads and writes the request it was made from."""
    src = inbox_file(repo, "same.md", "---\ntitle: New\n---\nNew.\n")
    real_rename = os.rename

    def rename(a, b):
        if Path(a) == src:
            raise PermissionError(1, "Operation not permitted")
        real_rename(a, b)

    monkeypatch.setattr(intake.os, "rename", rename)
    first = intake.sync(repo, cfg, tracker)
    monkeypatch.setattr(intake.os, "rename", real_rename)
    recorded = Path(state.read_run(first.created[0].run_dir).request.source.files[0])
    assert first.unmoved == [".factory/inbox/same.md"] and not recorded.exists()
    return src, recorded, first.created[0]


def test_a_left_request_is_moved_where_its_run_reads_it(repo, cfg, tracker, home, monkeypatch):
    src, recorded, _ = _left_in_the_inbox(
        repo, cfg, tracker, home, monkeypatch)
    second = intake.sync(repo, cfg, tracker)
    assert second.created == [] and second.unmoved == [] and not src.exists()
    assert "New." in recorded.read_text()


def test_a_left_request_whose_recorded_name_was_taken_stays_put_and_is_reported(repo, cfg, tracker, home, monkeypatch):
    """Another file takes the recorded name in `processed/` before the next sync. Moving the request to `-2` would leave
    the run pointing at that other file, so the request stays in the inbox, reported as `unmoved`, and nothing is
    overwritten."""
    src, recorded, _ = _left_in_the_inbox(
        repo, cfg, tracker, home, monkeypatch)
    recorded.write_text("Another request.\n")
    second = intake.sync(repo, cfg, tracker)
    assert second.created == [] and second.unmoved == [".factory/inbox/same.md"]
    assert src.is_file() and recorded.read_text() == "Another request.\n"
    assert not (recorded.parent / "same-2.md").exists()


def test_a_run_that_records_the_inbox_path_keeps_its_file_in_the_inbox(repo, cfg, tracker, home):
    """A run made before requests moved names the inbox file. Its duplicate sync leaves that file where the run reads
    it, rather than move it to a name the run does not know."""
    src = inbox_file(repo, "old.md", "---\ntitle: Old run\n---\nBody.\n")
    ref = intake.sync(repo, cfg, tracker).created[0]
    moved = Path(state.read_run(ref.run_dir).request.source.files[0])
    os.rename(moved, src)
    for name in ("request.json", "run.json"):
        path = ref.run_dir / name
        path.write_text(path.read_text().replace(str(moved), str(src)))
    assert [str(f) for f in state.read_run(ref.run_dir).request.source.files] == [str(src)]
    report = intake.sync(repo, cfg, tracker)
    assert report.created == [] and report.unmoved == [] and src.is_file() and not moved.exists()

def test_a_moved_folder_request_names_its_files_in_processed(repo, cfg, tracker, home):
    inbox_file(repo, "bundle/a.md", "---\ntitle: Bundle\n---\nOne.\n")
    inbox_file(repo, "bundle/b.md", "Two.\n")
    settle_folder(repo / ".factory" / "inbox" / "bundle")
    ref = intake.sync(repo, cfg, tracker).created[0]
    files = state.read_run(ref.run_dir).request.source.files
    assert files and all(Path(f).is_file() and "processed" in Path(f).parts for f in files)
