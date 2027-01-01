"""Run from the repo root: python3 -I -m pytest scripts/test_task_record.py (or with uv: uv run --with pytest ...)."""
import importlib.util
import html
import json
import subprocess
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("task_record", Path(__file__).with_name("task-record.py"))
tr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tr)

U = {"input_tokens": 2, "output_tokens": 10, "cache_creation_input_tokens": 100, "cache_read_input_tokens": 1000}
ROOT = "/Users/x/orca/workspaces/factory/feat"


def at(s):
    return f"2026-11-23T10:{s // 60:02d}:{s % 60:02d}Z" if s < 3600 else f"2026-11-23T1{1 + (s - 3600) // 3600}:{(s % 3600) // 60:02d}:{s % 60:02d}Z"


def asst(s, mid, stop, tools=(), usage=U, text=None):
    content = [{"type": "tool_use", "id": f"{mid}-{i}", "name": n, "input": inp} for i, (n, inp) in enumerate(tools)]
    if text or not content:
        content.insert(0, {"type": "text", "text": text or "ok"})
    return json.dumps({"type": "assistant", "timestamp": at(s), "message": {
        "id": mid, "model": "m1", "stop_reason": stop, "usage": usage, "content": content}})


def prompt(s, text):
    return json.dumps({"type": "user", "timestamp": at(s), "message": {"role": "user", "content": text}})


def result(s, tid, answers=None, source=None, error=False, content="ok"):
    extra = {}
    if answers is not None:
        extra["toolUseResult"] = {"answers": answers}
    if source:
        extra["permissionDecision"] = {"decision": "accept", "source": source}
    return json.dumps({"type": "user", "timestamp": at(s), "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": tid, "content": content, "is_error": error}]}, **extra})


def hook(s, event, ms):
    return json.dumps({"type": "attachment", "timestamp": at(s), "attachment": {
        "type": "hook_success", "hookEvent": event, "durationMs": ms}})


def write(tmp_path, name, lines):
    p = tmp_path / name
    p.write_text("\n".join(lines) + "\n")
    return p


def bash(cmd):
    return ("Bash", {"command": cmd})


def read(tmp_path, lines, subs=()):
    return tr.read_session(write(tmp_path, "s.jsonl", lines), list(subs))


def test_every_second_lands_in_one_bucket_and_waits_are_told_apart(tmp_path):
    s = read(tmp_path, [
        prompt(0, "go"),
        asst(10, "a", "tool_use", [bash("uv run pytest -q")]), result(70, "a-0"),
        asst(80, "b", "end_turn"),
        prompt(680, "continue"),
        asst(690, "c", "tool_use", [("AskUserQuestion", {"questions": []})]), result(990, "c-0", answers={}),
        asst(1000, "d", "end_turn"),
        prompt(3000, "back"),
        asst(3010, "e", "end_turn"),
    ])
    b = s["time"]["buckets"]
    assert s["time"]["wall_s"] == 3010
    assert b["run_tests"] == 10 + 60
    assert b["wait_reply"] == 600
    assert b["wait_question"] == 300
    assert b["ask_owner"] == 10
    assert b["think_reply"] == 10 + 10 + 10
    assert b["away"] == 2000
    assert sum(b.values()) == 3010


def test_a_message_split_over_entries_opens_every_tool_it_holds(tmp_path):
    # Claude Code logs one message as several entries that share its id. Each entry has one content block, so a
    # second tool use in the same message arrives on its own entry and must open its own span.
    first = json.dumps({"type": "assistant", "timestamp": at(10), "message": {
        "id": "m", "model": "m1", "stop_reason": "tool_use", "usage": U,
        "content": [{"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "uv run pytest"}}]}})
    second = json.dumps({"type": "assistant", "timestamp": at(10), "message": {
        "id": "m", "model": "m1", "stop_reason": "tool_use", "usage": U,
        "content": [{"type": "tool_use", "id": "t2", "name": "Bash", "input": {"command": "uv run pytest"}}]}})
    s = read(tmp_path, [prompt(0, "go"), first, second,
                        result(70, "t1"), result(130, "t2"), asst(131, "z", "end_turn")])
    assert s["time"]["buckets"]["run_tests"] == 10 + 60 + 60


def test_a_background_notification_gap_is_machine_wait_not_owner_wait(tmp_path):
    s = read(tmp_path, [
        prompt(0, "go"), asst(10, "a", "end_turn"),
        prompt(400, "<task-notification><task-id>x</task-id></task-notification>"),
        asst(410, "b", "end_turn"),
    ])
    assert s["time"]["buckets"]["wait_machine"] == 390
    assert "wait_reply" not in s["time"]["buckets"]


def test_time_spent_writing_a_message_goes_to_the_activity_that_message_performs(tmp_path):
    # The 10s before the edit is the model writing the edit, so it is building product, not thinking.
    edit = ("Edit", {"file_path": f"{ROOT}/factory/engine/factory_engine/engine.py"})
    s = read(tmp_path, [
        prompt(0, "go"),
        asst(10, "a", "tool_use", [edit]), result(11, "a-0"),
        asst(20, "b", "tool_use", [bash("uv run pytest")]), result(80, "b-0"),
        asst(85, "c", "end_turn"),
    ])
    b = s["time"]["buckets"]
    assert b["build_product"] == 10 + 1
    assert b["run_tests"] == 60 + 9
    assert b["think_reply"] == 5


def test_commit_and_push_time_is_the_tool_span_so_hook_cost_is_visible(tmp_path):
    s = read(tmp_path, [
        prompt(0, "go"),
        asst(5, "a", "tool_use", [bash("git add -A && git commit -q -m x")]), result(25, "a-0"),
        asst(30, "b", "tool_use", [bash("git push -u origin HEAD")]), result(36, "b-0"),
        asst(40, "c", "end_turn"),
    ])
    b = s["time"]["buckets"]
    assert b["commit_hooks"] == 5 + 20
    assert b["push_hooks"] == 5 + 6
    assert b["think_reply"] == 4


def test_a_permission_the_config_did_not_allow_is_owner_wait(tmp_path):
    s = read(tmp_path, [
        prompt(0, "go"),
        asst(5, "a", "tool_use", [bash("rm -rf x")]), result(65, "a-0", source="user_temporary"),
        asst(70, "b", "tool_use", [bash("ls")]), result(71, "b-0", source="config"),
        asst(72, "c", "end_turn"),
    ])
    assert s["time"]["buckets"]["wait_permission"] == 60


def test_tokens_count_each_message_once_and_split_by_activity(tmp_path):
    edit = ("Edit", {"file_path": f"{ROOT}/factory/engine/factory_engine/engine.py"})
    note = ("Edit", {"file_path": f"{ROOT}/docs/tasks.md"})
    s = read(tmp_path, [
        prompt(0, "go"),
        asst(5, "a", "tool_use", [edit]), asst(6, "a", "tool_use", [edit], text="again"), result(8, "a-0"),
        asst(9, "b", "tool_use", [note]), result(10, "b-0"),
        asst(11, "c", "end_turn"),
    ])
    t = s["tokens"]
    assert t["main"]["output"] == 30
    assert t["by_activity"]["build_product"] == {"new": 112, "reread": 1000}
    assert t["by_activity"]["edit_records"]["new"] == 112
    assert t["by_activity"]["think_reply"]["new"] == 112


def test_subagent_tokens_are_counted_apart_but_share_the_activity_table(tmp_path):
    sub = write(tmp_path, "agent-1.jsonl", [asst(1, "s1", "end_turn")])
    s = read(tmp_path, [prompt(0, "go"), asst(5, "a", "end_turn")], [sub])
    assert s["tokens"]["subagent"]["output"] == 10
    assert s["tokens"]["main"]["output"] == 10
    assert s["tokens"]["by_activity"]["think_reply"]["new"] == 224


def test_tools_map_to_activities():
    cases = {
        ("Bash", "git -C /x commit -m y"): "commit_hooks",
        ("Bash", "cd /x && git push origin HEAD"): "push_hooks",
        ("Bash", "gh pr create --fill"): "github",
        ("Bash", "cd factory/engine && uv run pytest -n 8"): "run_tests",
        ("Bash", "python3 -I scripts/docs-check/records.py ."): "records_checks",
        ("Bash", "sleep 240"): "wait_machine",
        ("Bash", "git log --oneline"): "investigate",
        ("Read", ""): "investigate",
        ("AskUserQuestion", ""): "ask_owner",
        ("Agent", ""): "delegate",
    }
    for (name, cmd), want in cases.items():
        assert tr.tool_activity(name, {"command": cmd}) == want, (name, cmd)
    skill = lambda n: tr.tool_activity("Skill", {"skill": n})
    assert skill("decision-page") == "decision_pages"
    assert skill("revise-spec") == "records_checks"


def test_edits_are_sorted_by_where_the_file_lives():
    edit = lambda p: tr.tool_activity("Edit", {"file_path": p})
    assert edit(f"{ROOT}/factory/engine/factory_engine/engine.py") == "build_product"
    assert edit(f"{ROOT}/factory/skills/own/fix/SKILL.md") == "build_product"
    assert edit(f"{ROOT}/openspec/specs/engine-core/spec.md") == "write_spec"
    assert edit(f"{ROOT}/docs/decisions.md") == "edit_records"
    assert edit(f"{ROOT}/AGENTS.md") == "edit_records"
    assert edit("docs/retro/x.json") == "edit_records"
    assert edit(f"{ROOT}/docs/plans/issue-366-plan-files.md") == "edit_records"  # #366: a plan is a task record
    assert edit(f"{ROOT}/docs/planning.md") == "write_spec"
    assert edit("/Users/x/.claude/projects/memory/m.md") == "investigate"
    assert edit("/Users/x/Developer/factory/factory/engine/a.py") == "build_product"


def test_a_message_takes_its_most_admin_activity():
    assert tr.message_activity([]) == "think_reply"
    assert tr.message_activity([("Read", {}), ("Edit", {"file_path": "docs/tasks.md"})]) == "edit_records"
    assert tr.message_activity([("Bash", {"command": "sleep 5"})]) == "wait_machine"


def test_a_decision_is_filed_by_category_and_stop_trigger():
    c = tr.classify_decision
    assert c("Token rotation: has the gateway token been rotated?") == {
        "category": "security and ops", "importance": "high", "trigger": "costly-to-reverse"}
    assert c("D5 would reopen a Decisions row in module 8")["importance"] == "high"
    assert c("D5 would reopen a Decisions row in module 8")["trigger"] == "reopens-decision"
    assert c("Move the codex adapter to phase 2 scope")["importance"] == "medium"
    low = c("Which languages get a test task")
    assert (low["category"], low["importance"], low["trigger"]) == ("code", "low", "routine")
    assert c("Scorecard wording for module 5")["category"] == "spec and design"
    assert c("How should tasks.md Log lines be merged?")["category"] == "process and records"


def test_question_answers_are_followed_overridden_or_custom(tmp_path):
    def ask(header, rec_first=True):
        return ("AskUserQuestion", {"questions": [{"question": f"{header}?", "header": header, "options": [
            {"label": "Do A (Recommended)", "description": "x"}, {"label": "Do B", "description": "y"}]}]})
    s = read(tmp_path, [
        prompt(0, "go"),
        asst(1, "a", "tool_use", [ask("One")]), result(2, "a-0", answers={"One?": "Do A (Recommended)"}),
        asst(3, "b", "tool_use", [ask("Two")]), result(4, "b-0", answers={"Two?": "Do B"}),
        asst(5, "c", "tool_use", [ask("Three")]), result(6, "c-0", answers={"Three?": "something else"}),
        asst(7, "d", "end_turn"),
    ])
    out = {d["header"]: d["outcome"] for d in s["owner_decisions"]}
    assert out == {"One": "followed", "Two": "overridden", "Three": "custom"}
    assert all(d["source"] == "question" for d in s["owner_decisions"])


def test_decision_page_answers_are_read_from_pasted_lines_but_not_from_skill_text(tmp_path):
    text = ("Task: apply\n- D1 Task list merge conflicts: Only the merger edits [integrator-writes] (not the recommendation)\n"
            "- D2 Pilot start day: Start now [start-now] (recommended)\n"
            "D3 Scope: NOT SURE. Question: what does it cost?\n"
            "The page makes `D3 <title>: <option name> [<option id>] (recommended)` per card.\n")
    s = read(tmp_path, [prompt(0, text), asst(1, "a", "end_turn"), prompt(9, text), asst(10, "b", "end_turn")])
    got = {(d["id"], d["outcome"]) for d in s["owner_decisions"]}
    assert got == {("D1", "overridden"), ("D2", "followed"), ("D3", "unsure")}
    assert len(s["owner_decisions"]) == 3


def test_page_answers_from_two_sessions_on_one_branch_are_both_kept(tmp_path):
    """#451: every decision page numbers its cards D1..D5, so the card id alone merged answers from different pages."""
    def session(name, day, text):
        def on_day(line):
            return line.replace("2026-11-23", day)
        return tr.read_session(write(tmp_path, name, [on_day(prompt(0, text)), on_day(asst(1, "a", "end_turn")),
                                                     on_day(prompt(9, text)), on_day(asst(10, "b", "end_turn"))]), [])
    first = session("one.jsonl", "2026-12-02", "- D1 Pilot start day: Start now [start-now] (recommended)\n")
    second = session("two.jsonl", "2026-12-19", "- D1 Task list merge conflicts: Only the merger edits [integrator-writes] (not the recommendation)\n")
    owner = tr.combine_sessions([first, second])["owner_decisions"]
    assert sorted((d["day"], d["id"], d["outcome"]) for d in owner) == [
        ("2026-12-02", "D1", "followed"), ("2026-12-19", "D1", "overridden")]



def test_one_page_pasted_again_on_a_later_day_counts_once(tmp_path):
    """The key leaves out the prompt's day, so a page re-pasted after midnight is one answer, not two."""
    text = "- D1 Pilot start day: Start now [start-now] (recommended)\n"
    lines = [prompt(0, text), asst(1, "a", "end_turn")]
    later = [line.replace("2026-11-23", "2026-11-24") for line in (prompt(9, text), asst(10, "b", "end_turn"))]
    owner = tr.combine_sessions([tr.read_session(write(tmp_path, "s.jsonl", lines + later), [])])["owner_decisions"]
    assert [(d["id"], d["outcome"]) for d in owner] == [("D1", "followed")]

def test_human_prompts_are_sorted_by_what_they_cost_in_supervision():
    k = tr.classify_prompt
    assert k("how much longer") == k("is it done?") == k("what is the status?") == k("why is it taking so long?") == "poll"
    assert k("continue") == k("yes") == "approve"
    assert k("push and PR") == k("yes. push and then create PR") == k("commit, PR for me to merge to main") == "deliver"
    assert k("issue #56 pattern is incorrect. it needs to be designed so that it can start earlier") == "steer"
    assert k("work on @openspec/specs/roadmap-phase-2/spec.md P2-1") == "instruction"
    assert k("Task: Apply four decisions to the spec") == "handoff"
    assert k("<task-notification><task-id>a</task-id></task-notification>") == "harness"
    assert k("<command-name>/clear</command-name>") == "harness"


def test_friction_counts_errors_interrupts_slow_commands_and_secret_scans(tmp_path):
    scan = "Block Secrets: commit scanned, no secrets found."
    s = read(tmp_path, [
        prompt(0, "go"),
        asst(1, "a", "tool_use", [bash("make slow-thing")]), result(200, "a-0", error=True),
        asst(201, "b", "tool_use", [bash("git commit -q -m x")]), result(204, "b-0", content=scan),
        prompt(210, "[Request interrupted by user]"),
        hook(211, "PreToolUse", 93), hook(212, "PreToolUse", 107), hook(213, "Stop", 1000),
        asst(214, "c", "end_turn"),
    ])
    f = s["friction"]
    assert f["tool_errors"] == 1
    assert f["interrupts"] == 1
    assert f["slow"] == [[199, "make slow-thing"]]
    assert f["secret_scans"] == 1
    assert s["hooks"] == {"PreToolUse": 0.2, "Stop": 1.0}


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout.strip()


def test_git_side_rates_each_agent_decision_by_where_it_was_recorded(tmp_path):
    repo = tmp_path / "r"
    for d in ("docs/adr", "openspec/specs", "factory/engine"):
        (repo / d).mkdir(parents=True)
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.email", "a@b")
    _git(repo, "config", "user.name", "a")
    (repo / "docs/decisions.md").write_text("# d\n")
    (repo / "openspec/specs/x").mkdir(parents=True)
    (repo / "openspec/specs/x/spec.md").write_text("## Decisions\n\n| Rule | Why | Not chosen | Id |\n| --- | --- | --- | --- |\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "base")
    _git(repo, "checkout", "-q", "-b", "feat/x")

    def commit(files, subject, trailer):
        for name, text in files.items():
            (repo / name).write_text(text, encoding="utf-8")
        _git(repo, "add", ".")
        _git(repo, "commit", "-q", "-m", subject, "-m", f"Agent-Run: r1\n{trailer}")

    commit({"openspec/specs/x/spec.md": "## Decisions\n\n| Rule | Why | Not chosen | Id |\n| --- | --- | --- | --- |\n| a | b | c | 2026-11-23-big |\n"},
           "spec row", "Decision: 2026-11-23-big")
    commit({"docs/decisions.md": "# d\n- 2026-11-23 `small`: x. Undo: y.\n"}, "log line", "Decision: small")
    commit({"factory/engine/a.py": "a\nb\nc\n"}, "code", "Decision: mid")
    g = tr.read_git(repo, "main")
    got = {d["id"]: d["importance"] for d in g["agent_decisions"]}
    assert got == {"2026-11-23-big": "high", "small": "low", "mid": "medium"}
    assert g["commits"] == 3
    assert g["decision_trailers"] == 3
    assert g["lines"]["product"] == 3
    assert g["agent_runs"] == ["r1"]


def test_a_chained_shell_command_is_not_charged_to_the_hooks_it_contains(tmp_path):
    s = read(tmp_path, [
        prompt(0, "go"),
        asst(5, "a", "tool_use", [bash("cd e && uv run pytest -q && git add -A && git commit -q -m x")]), result(65, "a-0"),
        asst(70, "b", "tool_use", [bash("git commit -q -m y && git push -u origin HEAD && gh pr create --fill")]), result(80, "b-0"),
        asst(85, "c", "end_turn"),
    ])
    b = s["time"]["buckets"]
    assert b["mixed_shell"] == 5 + 60
    assert b["deliver_chain"] == 5 + 10
    assert "commit_hooks" not in b


def test_commands_report_own_time_apart_from_chained_time_and_gh_by_subcommand(tmp_path):
    s = read(tmp_path, [
        prompt(0, "go"),
        asst(5, "a", "tool_use", [bash("gh pr view 5")]), result(8, "a-0"),
        asst(20, "b", "tool_use", [bash("gh pr view 5")]), result(22, "b-0"),
        asst(30, "c", "tool_use", [bash("git push origin HEAD && gh pr create --fill")]), result(40, "c-0"),
        asst(50, "d", "tool_use", [bash("git commit -q -m x")]), result(52, "d-0"),
        asst(60, "e", "end_turn"),
    ])
    c = s["commands"]
    assert c["gh pr view"] == {"calls": 2, "s": 5, "pure_calls": 2, "pure_s": 5}
    assert c["gh"] == {"calls": 3, "s": 15, "pure_calls": 2, "pure_s": 5}
    assert c["git push"] == {"calls": 1, "s": 10, "pure_calls": 0, "pure_s": 0}
    assert c["git commit"] == {"calls": 1, "s": 2, "pure_calls": 1, "pure_s": 2}
    assert s["gh_repeat_reads"] == {"n": 1, "s": 2}


def test_a_reply_gap_is_filed_by_what_the_agent_ended_its_turn_with(tmp_path):
    def turn(start, mid, text):
        return [asst(start, mid, "end_turn", text=text)]
    s = read(tmp_path, [
        prompt(0, "go"),
        *turn(5, "a", "Which option do you want?"), prompt(65, "A"),
        *turn(70, "b", "Opened https://github.com/o/r/pull/9"), prompt(100, "ok"),
        *turn(105, "c", "All 12 tests passed."), prompt(125, "ok"),
        *turn(130, "d", "Still working through the second module."), prompt(190, "ok"),
        *turn(195, "e", "Which option do you want?"), prompt(5000, "back"),
        *turn(5005, "f", "done"),
    ])
    g = s["reply_gaps"]
    assert g["asked"] == {"n": 1, "s": 60}
    assert g["delivered"] == {"n": 1, "s": 30}
    assert g["finished"] == {"n": 1, "s": 20}
    assert g["status"] == {"n": 1, "s": 60}
    assert sum(v["n"] for v in g.values()) == 4


def test_question_waits_are_kept_one_by_one_so_a_few_open_questions_cannot_pose_as_the_total(tmp_path):
    ask = ("AskUserQuestion", {"questions": []})
    s = read(tmp_path, [
        prompt(0, "go"),
        asst(1, "a", "tool_use", [ask]), result(31, "a-0", answers={}),
        asst(32, "b", "tool_use", [ask]), result(3032, "b-0", answers={}),
        asst(3033, "c", "end_turn"),
    ])
    assert s["question_wait_s"] == [30, 3000]


def test_a_question_has_a_theme_and_a_day_so_repeats_and_surges_show():
    t = tr.question_theme
    assert t("Push and open the PR now?") == "push, PR and merge approval"
    assert t("Token rotation: has the gateway token been rotated?") == "token and secret rotation"
    assert t("Stalled ADR: fix it now or record a task?") == "fix now or later"
    assert t("Which file should hold the index?") == "where it lives"
    assert t("Spec wording for module 9") == "spec wording"
    assert t("Something unrelated") == "other"


def _rec(tmp, **over):
    base = {"task": "t", "time": {"wall_s": 0, "buckets": {}}, "tokens": {"main": {}, "subagent": {}, "by_activity": {}},
            "prompts": {}, "owner_decisions": [], "agent_decisions": [], "hooks": {}, "commands": {},
            "reply_gaps": {}, "question_wait_s": [], "gh_repeat_reads": {"n": 0, "s": 0},
            "friction": {"tool_errors": 0, "interrupts": 0, "secret_scans": 0, "slow": []}}
    base.update(over)
    return base


def test_signals_fire_only_on_the_numbers_that_justify_them():
    def q(theme, outcome, day="2026-11-22"):
        return {"source": "question", "header": theme, "theme": theme, "outcome": outcome, "day": day}
    quiet = _rec(None)
    assert tr.signals(tr.facts([quiet])) == []
    loud = _rec(
        None,
        reply_gaps={"status": {"n": 20, "s": 3000}, "asked": {"n": 5, "s": 300}},
        question_wait_s=[10, 20, 4000],
        gh_repeat_reads={"n": 30, "s": 90},
        commands={"gh auth status": {"calls": 10, "s": 400, "pure_calls": 10, "pure_s": 400}},
        owner_decisions=[q("token and secret rotation", "followed", f"2026-11-{d}") for d in (15, 16, 17, 18, 21)]
        + [q("fix now or later", "overridden", "2026-11-22") for _ in range(30)],
        time={"wall_s": 0, "buckets": {"think_reply": 1000, "wait_machine": 600}},
    )
    got = {s["id"] for s in tr.signals(tr.facts([loud]))}
    assert got == {"stops-without-asking", "repeated-question", "open-questions-inflate-wait", "gh-polling",
                   "gh-slow-call", "question-surge", "background-waits"}


def test_facts_cap_open_questions_and_name_repeated_themes():
    rec = _rec(None, question_wait_s=[30, 60, 3000],
               owner_decisions=[{"source": "question", "header": "Token", "theme": "token and secret rotation",
                                 "outcome": "followed", "day": "2026-11-21"}] * 2)
    f = tr.facts([rec])
    w = f["waiting"]["question"]
    assert (w["n"], w["total_s"], w["long_n"], w["long_s"], w["capped_s"]) == (3, 3090, 1, 3000, 30 + 60 + 1800)
    assert f["decisions"]["themes"]["token and secret rotation"]["n"] == 2
    assert f["decisions"]["repeated_headers"] == [["token", 2]]


def test_the_html_report_has_the_new_sections(tmp_path):
    rec = _rec(None, reply_gaps={"status": {"n": 2, "s": 120}}, question_wait_s=[10],
               commands={"gh": {"calls": 2, "s": 6, "pure_calls": 2, "pure_s": 6},
                         "gh pr view": {"calls": 2, "s": 6, "pure_calls": 2, "pure_s": 6}},
               time={"wall_s": 100, "buckets": {"think_reply": 100}})
    page = tr.render_html([rec])
    for needle in ("Waiting on you, taken apart", "Repeated questions", "Commands: own time and chained time", "gh pr view"):
        assert needle in page


def test_a_command_with_a_pipe_or_chain_is_never_an_own_call(tmp_path):
    s = read(tmp_path, [
        prompt(0, "go"),
        asst(5, "a", "tool_use", [bash("git status --short && gh auth status")]), result(36, "a-0"),
        asst(40, "b", "end_turn"),
    ])
    c = s["commands"]
    assert c["gh"]["pure_calls"] == 0
    assert c["gh auth status"]["pure_calls"] == 0


def test_the_slow_gh_signal_ignores_calls_chained_with_other_commands():
    chained = {"gh auth status": {"calls": 10, "s": 400.0, "pure_calls": 0, "pure_s": 0.0}}
    own = {"gh auth status": {"calls": 10, "s": 400.0, "pure_calls": 10, "pure_s": 400.0}}
    base = _rec(None, commands=chained)
    assert [s for s in tr.signals(tr.facts([base])) if s["id"] == "gh-slow-call"] == []
    base = _rec(None, commands=own)
    assert [s["command"] for s in tr.signals(tr.facts([base])) if s["id"] == "gh-slow-call"] == ["gh auth status"]


def test_the_facts_command_writes_facts_and_signals_for_a_folder(tmp_path):
    (tmp_path / "a.json").write_text(json.dumps(_rec(None, reply_gaps={"status": {"n": 20, "s": 3000},
                                                                        "asked": {"n": 5, "s": 300}})))
    out = tmp_path / "facts.json"
    assert tr.main(["facts", str(tmp_path), "--out", str(out)]) == 0
    bundle = json.loads(out.read_text())
    assert set(bundle) == {"facts", "signals", "records"}
    assert bundle["records"] == 1
    assert [s["id"] for s in bundle["signals"]] == ["stops-without-asking"]
    assert "waiting" in bundle["facts"]


def test_the_records_folder_is_not_read_back_into_itself(tmp_path):
    (tmp_path / "a.json").write_text(json.dumps(_rec(None)))
    (tmp_path / "facts.json").write_text(json.dumps({"facts": {}, "signals": [], "records": 0}))
    assert len(tr.load_records(tmp_path)) == 1


def test_a_final_message_that_lists_what_waits_on_the_owner_is_blocked_not_status():
    k = tr.gap_kind
    assert k("- **C9, B7, D12:** waiting on your answers, as before.") == "blocked"
    assert k("Item 16 (the auto-merge call) needs your decision.") == "blocked"
    assert k("Committing needs the trailer, and pushing needs your go-ahead.") == "blocked"
    assert k("Pick option 1, 2 or 3 and I will continue.") == "blocked"
    assert k("Item 34 is still unticked. Nothing is committed.") == "status"
    assert k("Which option do you want?") == "asked"


def test_an_output_filter_or_a_status_echo_does_not_make_a_command_a_chain(tmp_path):
    s = read(tmp_path, [
        prompt(0, "go"),
        asst(5, "a", "tool_use", [bash("gh pr view 5 2>&1 | head -20")]), result(8, "a-0"),
        asst(10, "b", "tool_use", [bash("git commit -q -m x; echo \"exit=$?\"")]), result(14, "b-0"),
        asst(20, "c", "tool_use", [bash("git commit -q -m x && git log --oneline -1 | cat")]), result(23, "c-0"),
        asst(30, "d", "tool_use", [bash("gh pr view 5 && uv run pytest")]), result(90, "d-0"),
        asst(95, "e", "end_turn"),
    ])
    c = s["commands"]
    assert c["gh pr view"]["pure_calls"] == 1
    assert c["git commit"]["pure_calls"] == 2
    assert c["git commit"]["calls"] == 2
    assert c["gh"]["pure_calls"] == 1


def test_setup_steps_and_log_lines_around_a_command_do_not_make_it_a_chain(tmp_path):
    s = read(tmp_path, [
        prompt(0, "go"),
        asst(5, "a", "tool_use", [bash("cd /w/x && git add -A && git commit -q -m x && git log --oneline -1 && git status -sb")]),
        result(9, "a-0"),
        asst(15, "b", "tool_use", [bash("export A=1; git add f && git commit -q -m y && git push -u origin HEAD")]),
        result(25, "b-0"),
        asst(30, "c", "tool_use", [bash("git add f && git commit -q -m y && uv run pytest -q")]), result(90, "c-0"),
        asst(95, "d", "end_turn"),
    ])
    c = s["commands"]
    assert c["git commit"]["pure_calls"] == 1
    assert c["git commit"]["calls"] == 3
    assert c["git push"]["pure_calls"] == 0


def test_the_ranking_leaves_out_hooks_and_counts_open_questions_apart():
    rec = _rec(None, time={"wall_s": 100, "buckets": {
        "commit_hooks": 30, "push_hooks": 10, "wait_machine": 60, "wait_question": 3000, "think_reply": 900}},
        question_wait_s=[30, 3000])
    names = [label for label, _, _ in tr.ranked_non_dev([rec])]
    assert not any("hook" in n for n in names)
    assert "waiting on your answer (capped at 30 min each)" in names
    assert "questions left open over 30 min" in names
    capped = dict((l, hm) for l, hm, _ in tr.ranked_non_dev([rec]))
    assert capped["waiting on your answer (capped at 30 min each)"] == "0h30m"
    assert capped["questions left open over 30 min"] == "0h20m"




def test_a_gap_before_a_background_notification_is_idle_when_the_agent_called_no_tool(tmp_path):
    note = "<task-notification><task-id>x</task-id></task-notification>"
    s = read(tmp_path, [
        prompt(0, "go"), asst(10, "a", "end_turn"),
        prompt(400, note), asst(410, "b", "end_turn"),
        prompt(2400, note), asst(2410, "c", "end_turn"),
    ])
    w = s["notify_gaps"]
    assert w["idle"] == {"n": 2, "s": 390 + 1990}
    assert w["over_30min"] == {"n": 1, "s": 1990}


def test_a_gap_where_the_agent_kept_working_is_not_idle(tmp_path):
    note = "<task-notification><task-id>x</task-id></task-notification>"
    s = read(tmp_path, [
        prompt(0, "go"), asst(10, "a", "end_turn"),
        prompt(100, note), asst(105, "b", "tool_use", [bash("ls")]), result(110, "b-0"), asst(115, "c", "end_turn"),
        prompt(400, note), asst(405, "d", "end_turn"),
    ])
    w = s["notify_gaps"]
    assert w["idle"]["n"] == 2


def test_a_closing_line_that_asks_for_a_reply_is_asked_even_when_it_does_not_end_in_a_question_mark():
    k = tr.gap_kind
    assert k("It changes the contract for every command.\n\nReply with 1, 2 or 3, or your own option, and I'll build it.") == "asked"
    assert k("Say (a), (b) or (c), and I'll start W0.1.") == "asked"
    assert k("Open the page and answer the cards. Paste the prompt it builds back here.") == "asked"
    assert k("Paste the page's prompt back and I will apply your choices.") == "asked"
    assert k("Tell me which one to take first.") == "asked"
    assert k("Once you answer, I'll write the ADR.") == "asked"


def test_an_offer_the_owner_may_ignore_is_still_a_status():
    k = tr.gap_kind
    assert k("The worktree is clean. It can be deleted if you want.") == "status"
    assert k("I'll start with item 2. Tell me if you'd rather take 33 first.") == "status"
    assert k("Nothing is committed. I haven't run the suite. Tell me if you want a commit.") == "status"


def test_a_finish_that_also_asks_is_asked_not_finished():
    assert tr.gap_kind("All checks passed. Paste the prompt back when you've answered.") == "asked"
    assert tr.gap_kind("All checks passed and the work is complete.") == "finished"


def test_a_theme_needs_the_thing_not_a_word_it_shares_with_other_things():
    t = tr.question_theme
    assert t("Token usage: two bugs in how a usage line is read") == "other"
    assert t("Item 8: the gateway token was printed into a transcript") == "token and secret rotation"
    assert t("The merge rule fails review_findings_at_or_above for a run") == "other"
    assert t("merge.json has no JSON Schema") == "other"
    assert t("Should I merge the PR now?") == "push, PR and merge approval"
    assert t("Push once this page is done") == "push, PR and merge approval"
    assert t("Decision 4: two exit codes differ in module 8") == "other"
    assert t("The wording of the AGENTS.md pointer") == "spec wording"


GUARD_TESTS = "def test_a():\n    assert 1\n\n\ndef test_b():\n    assert 2\n"


def _guard_repo(tmp_path, monkeypatch, after):
    """A repo whose main has two tests in factory/engine/tests and whose branch `feat/x` then holds `after`."""
    repo = tmp_path / "r"
    (repo / "factory/engine/tests").mkdir(parents=True)
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.email", "a@b")
    _git(repo, "config", "user.name", "a")
    (repo / "factory/engine/tests/test_x.py").write_text(GUARD_TESTS)
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "base")
    _git(repo, "checkout", "-q", "-b", "feat/x")
    (repo / "factory/engine/tests/test_x.py").write_text(after)
    _git(repo, "commit", "-q", "-am", "change", "-m", "Agent-Run: r1")
    monkeypatch.chdir(repo)
    return repo


def _write(tmp_path, *extra):
    return tr.main(["write", "--base", "main", "--sessions-root", str(tmp_path / "none"), *extra])


def test_write_refuses_and_names_the_test_a_branch_deleted(tmp_path, monkeypatch, capsys):
    repo = _guard_repo(tmp_path, monkeypatch, "def test_a():\n    assert 1\n")
    assert _write(tmp_path) == 1
    out = capsys.readouterr()
    assert "test_b" in out.out
    assert not (repo / "docs/retro").exists()


def test_write_writes_the_cost_file_when_the_branch_keeps_its_tests(tmp_path, monkeypatch):
    repo = _guard_repo(tmp_path, monkeypatch, GUARD_TESTS + "\n\ndef test_c():\n    assert 3\n")
    assert _write(tmp_path) == 0
    assert (repo / "docs/retro/feat-x.json").exists()


def test_write_allows_a_test_loss_with_a_reason_and_says_it(tmp_path, monkeypatch, capsys):
    repo = _guard_repo(tmp_path, monkeypatch, "def test_a():\n    assert 1\n")
    assert _write(tmp_path, "--allow-test-loss", "dead code removed") == 0
    out = capsys.readouterr().out
    assert "test_b" in out and "dead code removed" in out
    assert (repo / "docs/retro/feat-x.json").exists()


def test_write_stops_when_the_guard_crashes_instead_of_reading_it_as_no_loss(tmp_path, monkeypatch, capsys):
    """A test file that does not parse makes the guard raise, which Python reports as exit 1 with no LOST line. That is
    a crash, not a pass, so write stops and writes no cost file."""
    repo = _guard_repo(tmp_path, monkeypatch, "def test_a(:\n")
    with pytest.raises(SystemExit) as stop:
        _write(tmp_path)
    assert "test guard failed to run" in str(stop.value)
    assert not (repo / "docs/retro/feat-x.json").exists()


# ---- #403: the lookup and the dropped fields --------------------------------------------------------------------------

def _on_branch(s, branch, text="hi", cwd="/gone"):
    """A prompt line that names the branch and the checkout, as Claude writes `gitBranch` and `cwd` on each entry."""
    return json.dumps({"type": "user", "timestamp": at(s), "gitBranch": branch, "cwd": str(cwd),
                       "message": {"role": "user", "content": text}})


def _repo_with_worktree(tmp_path):
    main = tmp_path / "factory"
    main.mkdir()
    _git(main, "init", "-q", "-b", "main")
    _git(main, "config", "user.email", "a@b")
    _git(main, "config", "user.name", "a")
    _git(main, "commit", "-q", "--allow-empty", "-m", "base")
    wt = tmp_path / "factory-feat"
    _git(main, "worktree", "add", "-q", "-b", "feat/x", str(wt))
    return main, wt


def test_a_session_on_the_branch_is_found_from_the_main_checkouts_folder(tmp_path):
    """#403 defect 1: a session run from the main checkout lives in another project folder than the worktree's."""
    main, wt = _repo_with_worktree(tmp_path)
    root = tmp_path / "sessions"
    (root / "-main").mkdir(parents=True)
    (root / "-main" / "aaaa1111-0000.jsonl").write_text(_on_branch(1, "feat/x", cwd=main) + "\n")
    (root / "-main" / "bbbb2222-0000.jsonl").write_text(_on_branch(1, "main", cwd=main) + "\n")
    assert sorted(tr.find_sessions(wt, "feat/x", [], root)) == ["aaaa1111-0000"]


def test_another_repos_branch_of_the_same_name_is_not_this_branch(tmp_path):
    """#403 review: matching a branch name across every folder must not charge another repo's `feat/x`."""
    _, wt = _repo_with_worktree(tmp_path)
    other = tmp_path / "other"
    other.mkdir()
    _git(other, "init", "-q", "-b", "main")
    root = tmp_path / "sessions"
    (root / "-other").mkdir(parents=True)
    (root / "-other" / "dddd4444-0000.jsonl").write_text(_on_branch(1, "feat/x", cwd=other) + "\n")
    (root / "-gone").mkdir()
    (root / "-gone" / "eeee5555-0000.jsonl").write_text(_on_branch(1, "feat/x", cwd=tmp_path / "deleted") + "\n")
    assert tr.find_sessions(wt, "feat/x", [], root) == {}


def test_a_session_in_the_worktrees_own_folder_counts_though_its_checkout_is_gone(tmp_path):
    _, wt = _repo_with_worktree(tmp_path)
    root = tmp_path / "sessions"
    own = tr._project_dir(wt, root)
    own.mkdir(parents=True)
    (own / "ffff6666-0000.jsonl").write_text(_on_branch(1, "feat/x", cwd=tmp_path / "deleted") + "\n")
    assert sorted(tr.find_sessions(wt, "feat/x", [], root)) == ["ffff6666-0000"]


def test_an_agent_run_trailer_matches_a_session_by_its_id_prefix(tmp_path):
    """#403 defect 1: trailers hold `session-20389553` or the whole id; a label like `item-58-go-srt` matches nothing."""
    root = tmp_path / "sessions"
    (root / "-p").mkdir(parents=True)
    (root / "-p" / "20389553-60bd-4530.jsonl").write_text(_on_branch(1, "other") + "\n")
    (root / "-p" / "75919a50-7d3d-406e.jsonl").write_text(_on_branch(1, "other") + "\n")
    found = tr.find_sessions(Path("/x"), "feat/x", ["session-20389553", "75919a50-7d3d-406e", "item-58-go-srt"], root)
    assert sorted(found) == ["20389553-60bd-4530", "75919a50-7d3d-406e"]


def test_an_agent_run_prefix_shorter_than_eight_characters_matches_nothing(tmp_path):
    root = tmp_path / "sessions"
    (root / "-p").mkdir(parents=True)
    (root / "-p" / "2038abcd-0000.jsonl").write_text(_on_branch(1, "other") + "\n")
    assert tr.find_sessions(Path("/x"), "feat/x", ["2038"], root) == {}


def test_the_cost_file_keeps_the_wait_and_command_fields_the_session_read(tmp_path, monkeypatch):
    """#403 defect 3: build_record copied none of read_session's wait and command fields, so facts() saw no waits."""
    repo = _guard_repo(tmp_path, monkeypatch, GUARD_TESTS + "\n\ndef test_c():\n    assert 3\n")
    sid = "cccc3333-0000"
    folder = tmp_path / "sessions" / "-anywhere"
    folder.mkdir(parents=True)
    (folder / f"{sid}.jsonl").write_text("\n".join([
        _on_branch(0, "feat/x", "go", cwd=repo),
        asst(5, "m1", "tool_use", [("AskUserQuestion", {"questions": [{"question": "Which?", "options": []}]})]),
        result(65, "m1-0", answers={"Which?": "A"}),
        asst(70, "m2", "tool_use", [bash("gh pr view 1")]),
        result(72, "m2-0"),
        asst(80, "m3", "end_turn", text="Done."),
        _on_branch(200, "feat/x", "next", cwd=repo),
    ]) + "\n")
    assert tr.main(["write", "--base", "main", "--sessions-root", str(tmp_path / "sessions")]) == 0
    rec = json.loads((repo / "docs/retro/feat-x.json").read_text())
    assert rec["sessions"] == [sid]
    assert rec["question_wait_s"] == [60]
    assert "gh pr view" in rec["commands"]
    assert sum(v["n"] for v in rec["reply_gaps"].values()) == 1
    assert {"gh_repeat_reads", "notify_gaps"} <= set(rec)
    f = tr.facts([rec])
    assert f["waiting"]["question"]["n"] == 1


def test_write_warns_when_it_finds_no_session(tmp_path, monkeypatch, capsys):
    _guard_repo(tmp_path, monkeypatch, GUARD_TESTS + "\n\ndef test_c():\n    assert 3\n")
    repo = Path.cwd()
    assert _write(tmp_path) == 0
    assert "no session" in capsys.readouterr().err
    assert json.loads((repo / "docs/retro/feat-x.json").read_text())["no_session"] is True


def test_an_agent_run_prefix_takes_every_session_it_names(tmp_path):
    """An 8-hex prefix shared by two transcripts names both; each was a session this commit's author ran."""
    root = tmp_path / "sessions"
    (root / "-p").mkdir(parents=True)
    for sid in ("abcdef12-0001", "abcdef12-0002"):
        (root / "-p" / f"{sid}.jsonl").write_text(_on_branch(1, "other") + "\n")
    assert sorted(tr.find_sessions(Path("/x"), "feat/x", ["session-abcdef12"], root)) == ["abcdef12-0001", "abcdef12-0002"]


def test_two_sessions_wait_and_command_fields_are_summed(monkeypatch):
    one = {"reply_gaps": {"status": {"n": 1, "s": 10.0}}, "question_wait_s": [60], "commands": {"gh pr view": {"n": 1, "s": 2.0}},
           "gh_repeat_reads": {"n": 1, "s": 3.0}, "notify_gaps": {"idle": {"n": 1, "s": 4.0}}}
    two = {"reply_gaps": {"status": {"n": 2, "s": 5.5}}, "question_wait_s": [30], "commands": {"gh pr view": {"n": 2, "s": 1.5}},
           "gh_repeat_reads": {"n": 2, "s": 1.0}, "notify_gaps": {}}
    assert tr._sum_gaps([one["reply_gaps"], two["reply_gaps"]]) == {"status": {"n": 3, "s": 15.5}}
    assert tr._sum_commands([one["commands"], two["commands"]]) == {"gh pr view": {"n": 3, "s": 3.5}}


# ---- each session once across the cost files (ADR retro-counts-each-session-once) ------------------------------------

def _session_store(tmp_path, sid="99991111-0000"):
    """One transcript under a sessions root: 80 s of activity and one answered question."""
    root = tmp_path / "sessions"
    (root / "-p").mkdir(parents=True)
    (root / "-p" / f"{sid}.jsonl").write_text("\n".join([
        prompt(0, "go"),
        asst(5, "m1", "tool_use", [("AskUserQuestion", {"questions": [
            {"question": "Which one?", "options": [{"label": "A (Recommended)"}, {"label": "B"}]}]})]),
        result(65, "m1-0", answers={"Which one?": "A (Recommended)"}),
        asst(80, "m2", "end_turn", text="Done."),
    ]) + "\n")
    return root, sid


def _cost_file(root, sid, branch):
    """A cost file for a branch whose only session is `sid`: that session's figures, as build_record sums them."""
    return {**tr.read_session(root / "-p" / f"{sid}.jsonl", []),
            "task": branch, "branch": branch, "sessions": [sid], "agent_decisions": []}


def test_a_session_named_by_two_cost_files_counts_once(tmp_path):
    root, sid = _session_store(tmp_path)
    one = tr.facts([_cost_file(root, sid, "a")], root)
    two = tr.facts([_cost_file(root, sid, "a"), _cost_file(root, sid, "b")], root)
    assert one["active_s"] == two["active_s"] == 80
    assert one["decisions"]["answered"] == two["decisions"]["answered"] == 1
    assert two["waiting"]["question"]["n"] == 1
    assert two["sessions"] == {"unique": 1, "read_once": 1, "files_counted_as_written": 0}


def test_a_cost_file_whose_session_is_not_on_this_machine_is_counted_as_written(tmp_path):
    root, sid = _session_store(tmp_path)
    away = _rec(None, sessions=["77770000-0000"], time={"wall_s": 50, "buckets": {"think_reply": 50}},
                owner_decisions=[{"source": "question", "header": "Elsewhere", "outcome": "followed", "day": "2026-11-21"}])
    empty = _rec(None, sessions=[], no_session=True, time={"wall_s": 7, "buckets": {"think_reply": 7}})
    f = tr.facts([_cost_file(root, sid, "a"), away, empty], root)
    assert f["active_s"] == 80 + 50 + 7
    assert f["decisions"]["answered"] == 2
    assert f["sessions"] == {"unique": 2, "read_once": 1, "files_counted_as_written": 2}



def test_a_session_shared_with_a_file_counted_as_written_is_not_counted_again(tmp_path):
    """Review of the fold: a file whose other session is not here is counted as written, and it holds the shared
    session in full. A second file naming only that shared session adds nothing, so the session counts once."""
    root, sid = _session_store(tmp_path)
    both = _cost_file(root, sid, "a")
    both = {**both, "sessions": [sid, "77770000-0000"]}
    only = _cost_file(root, sid, "b")
    f = tr.facts([both, only], root)
    assert f["sessions"] == {"unique": 2, "read_once": 0, "files_counted_as_written": 1}
    assert f["active_s"] == 80


def test_the_report_page_counts_sessions_once_as_the_facts_command_does(tmp_path):
    """Review of the fold: the retro skill reads the page's facts sections beside facts.json, so both count alike."""
    root, sid = _session_store(tmp_path)
    retro = tmp_path / "retro"
    retro.mkdir()
    for branch in ("a", "b"):
        (retro / f"{branch}.json").write_text(json.dumps(_cost_file(root, sid, branch)))
    page = tmp_path / "data.html"
    assert tr.main(["report", str(retro), "--html", str(page), "--sessions-root", str(root)]) == 0
    once = tr._new_sections(tr.facts(tr.load_records(retro), root), html.escape)
    assert once in page.read_text()
    assert "in the TOTAL row more than once" in page.read_text()

def test_the_facts_command_counts_sessions_from_the_sessions_root(tmp_path):
    root, sid = _session_store(tmp_path)
    retro = tmp_path / "retro"
    retro.mkdir()
    for branch in ("a", "b", "c"):
        (retro / f"{branch}.json").write_text(json.dumps(_cost_file(root, sid, branch)))
    out = tmp_path / "facts.json"
    assert tr.main(["facts", str(retro), "--out", str(out), "--sessions-root", str(root)]) == 0
    f = json.loads(out.read_text())["facts"]
    assert f["sessions"] == {"unique": 1, "read_once": 1, "files_counted_as_written": 0}
    assert f["active_s"] == 80


def test_a_question_that_is_a_plain_string_is_read_as_its_text():
    """#533: a string question has no .get, so task-record write crashed and wrote no cost file."""
    rec = tr._question_record("Which option?", "yes", "2027-01-01")
    assert rec["question"] == "Which option?"
    assert rec["source"] == "question" and rec["outcome"] != "unanswered"


def test_a_session_with_string_or_odd_questions_is_read_without_raising(tmp_path):
    ask = ("AskUserQuestion", {"questions": ["Which option?", None, 7, {"question": "Dict?", "header": "H"}]})
    s = read(tmp_path, [
        prompt(0, "go"),
        asst(1, "a", "tool_use", [ask]), result(2, "a-0", answers={"Which option?": "yes", "7": "no"}),
        asst(3, "b", "end_turn"),
    ])
    got = {d["question"]: d["outcome"] for d in s["owner_decisions"]}
    assert set(got) == {"Which option?", "7", "Dict?"}
    assert got["Dict?"] == "unanswered"


def test_none_and_int_questions_do_not_crash():
    assert tr._question_record(42, None)["question"] == "42"
    assert tr._question_record(None, None)["question"] == ""
    assert tr._questions(["a", None, 3, ["x"]]) == [{"question": "a"}, {"question": "3"}, {"question": "['x']"}]
    assert tr._questions("not a list") == []


def test_a_real_transcript_with_a_plain_string_question_reads_without_a_crash():
    """#533 and plan step 4: the fixture is a transcript line in the shape Claude Code writes, with a string question.
    The session reader must read it and keep the question it asked, not crash (the pre-#533 behaviour)."""
    fixture = Path(__file__).with_name("fixtures") / "askuserquestion-plain-string.jsonl"
    session = tr.read_session(fixture, [])
    assert "Which option should the branch use?" in json.dumps(session), "the asked question is lost"
