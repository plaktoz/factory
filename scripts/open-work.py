#!/usr/bin/env python3
"""Sort every open piece of work into one bucket, so the `plan-round` and `decision-sweep` skills read the same list.

    python3 -I scripts/open-work.py collect [--json]     # GitHub issues, docs/tasks.md, docs/plans, proposed ADRs
    python3 -I scripts/open-work.py lanes <items.json>   # group the ready items whose files overlap into lanes

Buckets, decided by the first rule that fits (`classify_issue` holds the order):
  skip      labelled `kiv`, or an open pull request already carries it
  decision  labelled `question`, a spec the owner has not approved (a `[Spec]` title, or a body with all four spec
            fields), a proposed ADR, or a decision-sweep answer marked NOT SURE
  blocked   names an open issue or pull request it is blocked by or depends on (a batch pull request blocks the low-risk
            work that needs an item in it), or a plan box that waits on something
  ready     everything else from GitHub: work a session can start now
  judge     a `docs/tasks.md` item; its prose says what it waits on, so the agent reads it and moves it

`lanes` reads the JSON that `collect --json` printed, after the agent has corrected each ready item's `files`. Items
that share a file, directly or through a chain, are one lane and run one after another; different lanes run in parallel.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

BUCKETS = ("ready", "decision", "blocked", "judge", "skip")
LIMIT = 500
# The comment decision-sweep writes back on an issue. The last one on an issue says whether the owner decided it.
MARKER = re.compile(r"<!-- decision-sweep: (decided|open|closed)\b[^>]*-->")
# The phrase every past approval used (#423 to #427), and the one decision-sweep writes back.
APPROVED = re.compile(r"\A\s*spec approved by the owner\b", re.I)
BLOCKED_BY = re.compile(r"\b(?:blocked (?:by|on)|depends on|waits? on) #(\d+)", re.I)
# The four fields of a spec (.github/ISSUE_TEMPLATE/spec.yml), as the form's `### Goal` heading or a `**Goal.**` lead.
SPEC_FIELDS = [re.compile(rf"^(?:#+[ \t]*{f}[ \t]*\r?$|\*\*{f}\.?\*\*)", re.I | re.M)
               for f in ("Goal", "Not included", "Contracts", "Acceptance")]
PATH = re.compile(r"`([\w./-]+\.\w+|[\w.-]+/[\w./-]+/)`")


def item(ref, kind, title, url, bucket, reason, files=()):
    return {"ref": ref, "kind": kind, "title": title, "url": url, "bucket": bucket, "reason": reason,
            "files": sorted(set(files))}


def mentioned_paths(text: str, exists) -> list[str]:
    """Paths in backticks that name a file or folder in this repo; the first draft of an item's lane files."""
    return [p for p in PATH.findall(text or "")
            if not p.startswith("/") and ".." not in p.split("/") and exists(p)]


def classify_issue(issue: dict, *, owner: str, open_issues: set[int], in_flight: dict[int, int], exists) -> dict:
    n, title, body = issue["number"], issue["title"], issue.get("body") or ""
    labels = {lbl["name"] for lbl in issue.get("labels", [])}
    comments = issue.get("comments", [])
    by_owner = [c.get("body") or "" for c in comments if (c.get("author") or {}).get("login") == owner]
    marks = [m.group(1) for b in by_owner for m in MARKER.finditer(b)]
    files = mentioned_paths(body, exists)

    def out(bucket, reason):
        return item(f"#{n}", "issue", title, issue.get("url", ""), bucket, reason, files)

    if "kiv" in labels:
        return out("skip", "kiv: the owner holds it")
    if n in in_flight:
        return out("skip", f"in flight: pull request #{in_flight[n]} carries it")
    if marks and marks[-1] == "closed":
        return out("skip", "the owner chose not to build it at decision-sweep; close the issue")
    if marks and marks[-1] == "open":
        return out("decision", "the owner was not sure at the last decision-sweep; the question is in its comment")
    decided = bool(marks)
    # A sweep removes the question label when it records a decision, so a question label on the issue is a new question.
    if "question" in labels:
        return out("decision", "labelled question")
    is_spec = title.startswith("[Spec]") or all(f.search(body) for f in SPEC_FIELDS)
    if is_spec and not decided and not any(APPROVED.search(b) for b in by_owner):
        return out("decision", "spec waits on the owner's approval")
    linked = {b["number"] for b in (issue.get("blockedBy") or {}).get("nodes") or []}
    written = {int(b) for text in [body, *(c.get("body") or "" for c in comments)] for b in BLOCKED_BY.findall(text)}
    blockers = sorted(x for x in linked | written if x in open_issues and x != n)
    if blockers:
        return out("blocked", "blocked by " + ", ".join(f"#{b}" for b in blockers))
    return out("ready", "decided by the owner at decision-sweep" if decided else "no hold, question or blocker")


def in_flight_issues(prs: list[dict]) -> dict[int, int]:
    """Issue number -> the open pull request that closes it, by GitHub's own closing link. Prose such as "does not
    close #5" or `Refs #n` leaves the issue open work."""
    out = {}
    for pr in prs:
        for x in {i["number"] for i in pr.get("closingIssuesReferences") or []}:
            out.setdefault(x, pr["number"])
    return out


def classify_adr(path: str, text: str, pr_paths: dict[str, int]) -> dict | None:
    if not re.search(r"^status:\s*proposed\s*$", text, re.M):
        return None
    title = next((ln[2:].strip() for ln in text.splitlines() if ln.startswith("# ")), Path(path).stem)
    ref = Path(path).stem
    if path in pr_paths:
        return item(ref, "adr", title, path, "skip", f"in flight: pull request #{pr_paths[path]} changes it")
    return item(ref, "adr", title, path, "decision", "a proposed ADR is a question for the owner")


def classify_plan(path: str, text: str, exists) -> list[dict]:
    """Each open box of a plan. A box that waits on something other than "nothing" is blocked on it."""
    out = []
    boxes = [ln for ln in text.splitlines() if re.match(r"- \[[ x~-]\] ", ln)]
    for k, ln in enumerate(boxes, 1):
        m = re.match(r"- \[[ ~]\] (.*)", ln)
        if not m:
            continue
        box = m.group(1)
        wait = re.search(r"Waits on: ([^.]*)", box)
        files = mentioned_paths(box, exists)
        ref = f"{Path(path).stem} box {k}"
        if wait and not wait.group(1).strip().lower().startswith("nothing") and wait.group(1).strip():
            out.append(item(ref, "plan", box[:120], path, "blocked", "waits on " + wait.group(1).strip(), files))
        else:
            out.append(item(ref, "plan", box[:120], path, "judge", "an open plan box", files))
    return out


def classify_tasks(text: str, exists) -> list[dict]:
    """Each `[ ]` or `[~]` item in the Not done list. Free prose, so the agent judges which bucket it belongs in."""
    if "**Not done:**" not in text:
        sys.exit("open-work: docs/tasks.md has no '**Not done:**' line, so its open items cannot be found")
    section = text.split("**Not done:**", 1)[1].split("\n## ", 1)[0]
    out = []
    for chunk in re.split(r"\n(?=\d+\. )", section):
        m = re.match(r"(\d+)\. (.*)", chunk.strip(), re.S)
        marks = re.findall(r"`\[([ x~-])\]`", chunk)
        if not m or not marks or marks[0] not in (" ", "~"):
            continue
        head = re.sub(r"\*\*", "", m.group(2).split("\n", 1)[0])[:120]
        out.append(item(f"tasks.md {m.group(1)}", "task", head, "docs/tasks.md", "judge",
                        "started, read what is left" if marks[0] == "~" else "open", mentioned_paths(chunk, exists)))
    return out


def lanes(items: list[dict]) -> list[list[dict]]:
    """Ready items grouped so that no two lanes share a file. `main` refuses an item with no files before this."""
    ready = [it for it in items if it["bucket"] == "ready"]
    parent = list(range(len(ready)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    owner_of: dict[str, int] = {}
    for i, it in enumerate(ready):
        for f in it["files"]:
            # A folder and a file under it are the same lane.
            for g, j in list(owner_of.items()):
                if f == g or f.startswith(g.rstrip("/") + "/") or g.startswith(f.rstrip("/") + "/"):
                    parent[find(i)] = find(j)
            owner_of.setdefault(f, i)
    groups: dict[int, list[dict]] = {}
    for i, it in enumerate(ready):
        groups.setdefault(find(i), []).append(it)
    return sorted(groups.values(), key=lambda g: (-len(g), g[0]["ref"]))


def gh(*args) -> list | dict:
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"open-work: gh {' '.join(args[:2])} failed: {r.stderr.strip()[:300]}")
    return json.loads(r.stdout)


def collect(root: Path) -> list[dict]:
    def exists(p):
        return (root / p).exists()

    # The account sessions and the owner both post as; only its comments approve a spec or carry a sweep marker.
    owner = gh("api", "user")["login"]
    issues = gh("issue", "list", "--state", "open", "--limit", str(LIMIT),
                "--json", "number,title,labels,body,comments,url,blockedBy")
    prs = gh("pr", "list", "--state", "open", "--limit", str(LIMIT),
             "--json", "number,body,closingIssuesReferences,files")
    for name, got in (("issues", issues), ("pull requests", prs)):
        if len(got) >= LIMIT:
            sys.exit(f"open-work: {LIMIT} open {name} or more; raise LIMIT so none is left out")
    flight = in_flight_issues(prs)
    pr_paths = {f["path"]: pr["number"] for pr in prs for f in pr.get("files") or []}
    # An open pull request can block an issue too: low-risk work that needs an item still in the integration batch waits for
    # that batch's pull request to merge (process spec, "Low-risk work stays off it"), and a batch is a pull request.
    open_nums = {i["number"] for i in issues} | {pr["number"] for pr in prs}
    out = [classify_issue(i, owner=owner, open_issues=open_nums, in_flight=flight, exists=exists) for i in issues]
    flag_open_pr_files(out, pr_paths)
    for adr in sorted((root / "docs/adr").glob("*.md")):
        a = classify_adr(f"docs/adr/{adr.name}", adr.read_text(encoding="utf-8"), pr_paths)
        if a:
            out.append(a)
    for plan in sorted((root / "docs/plans").glob("*.md")):
        out += classify_plan(f"docs/plans/{plan.name}", plan.read_text(encoding="utf-8"), exists)
    tasks = root / "docs/tasks.md"
    if not tasks.exists():
        sys.exit(f"open-work: no docs/tasks.md under {root}; run it inside this repo")
    out += classify_tasks(tasks.read_text(encoding="utf-8"), exists)
    skip_open_rounds(out, round_claims(open_round_plans(root)))
    return carry_plan_waits(out)


def open_round_plans(root: Path) -> dict[str, tuple[str, bool]]:
    """Branch -> (plan text, delivered), for each pushed `round-` branch that `origin/main` has not merged. Such a
    round is still being worked, often with no pull request yet, so its items are not free for a new round. The round's
    pull request deletes its plan, and an item pull request into an integration branch closes nothing, so a branch
    whose plan is gone is a delivered round: its plan is read from the last commit that had it, and it still claims
    its items until `origin/main` merges it. Run `git fetch --prune origin` first, so a deleted branch claims nothing."""
    def git(*args):
        r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else None

    refs = git("for-each-ref", "--no-merged", "origin/main", "--format=%(refname:short)", "refs/remotes/origin")
    if refs is None:
        sys.exit("open-work: git cannot list the branches origin/main has not merged; run `git fetch origin` first")
    out = {}
    for ref in refs.split():
        branch = ref.removeprefix("origin/")
        if not re.search(r"(?:^|/)round-", branch):
            continue
        path = f"docs/plans/{branch.replace('/', '-')}.md"
        plan = git("show", f"{ref}:{path}")
        if plan is not None:
            out[branch] = (plan, False)
            continue
        last = (git("log", "-1", "--format=%H", ref, "--not", "origin/main", "--", path) or "").strip()
        plan = git("show", f"{last}^:{path}") if last else None
        if plan is None:
            print(f"open-work: round branch {branch} has no {path}, so it claims nothing", file=sys.stderr)
        else:
            out[branch] = (plan, True)
    return out


def round_claims(plans: dict[str, tuple[str, bool]]) -> dict[int, tuple[str, bool]]:
    """Issue number -> (round branch, delivered), for each box of that branch's plan: the issues named before the
    box's first colon (`- [ ] A1 (#475): ...`), whether open, started or ticked. A parked `[-]` box leaves its issue
    free. A box is a line that starts `- [`, as `classify_plan` and the plan check read it."""
    out = {}
    for branch, (text, delivered) in plans.items():
        for m in re.finditer(r"^- \[[ x~]\] ([^:\n]*):", text, re.M):
            for n in re.findall(r"#(\d+)", m.group(1)):
                out.setdefault(int(n), (branch, delivered))
    return out


def skip_open_rounds(items: list[dict], claims: dict[int, tuple[str, bool]]) -> None:
    """An issue an open round plans is in flight there. A skip keeps its own reason, and a decision stays one, so
    `decision-sweep` still sees a new question."""
    for it in items:
        n = int(it["ref"][1:]) if it["kind"] == "issue" else None
        if n in claims and it["bucket"] not in ("skip", "decision"):
            branch, delivered = claims[n]
            why = "delivered it; it waits on that round's merge" if delivered else "plans it; resume that round"
            it["bucket"], it["reason"] = "skip", f"in flight: round branch {branch} {why}"


def flag_open_pr_files(items: list[dict], pr_paths: dict[str, int]) -> None:
    """A ready item whose files an open pull request also changes would conflict with it; say which, so a lane waits."""
    for it in items:
        hits = sorted({pr_paths[f] for f in it["files"] if f in pr_paths})
        if it["bucket"] == "ready" and hits:
            it["reason"] += "; open pull request " + ", ".join(f"#{n}" for n in hits) + " changes its files"


def carry_plan_waits(items: list[dict]) -> list[dict]:
    """A blocked plan box that opens with an issue number blocks that issue too, unless the issue is held or asked."""
    by_ref = {it["ref"]: it for it in items if it["kind"] == "issue"}
    for box in items:
        m = re.match(r"#(\d+)\b", box["title"])
        target = by_ref.get(f"#{m.group(1)}") if m and box["kind"] == "plan" and box["bucket"] == "blocked" else None
        if target and target["bucket"] == "ready":
            target["bucket"], target["reason"] = "blocked", f"{box['ref']} {box['reason']}"
    return items


def print_table(items: list[dict]) -> None:
    for b in BUCKETS:
        rows = [it for it in items if it["bucket"] == b]
        print(f"\n## {b} ({len(rows)})")
        for it in rows:
            print(f"- {it['ref']}  {it['title'][:80]}  ({it['reason']})")


def main(argv: list[str]) -> int:
    if argv[:1] == ["collect"]:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
        items = collect(Path(top.stdout.strip()) if top.returncode == 0 else Path.cwd())
        print(json.dumps(items, indent=1)) if "--json" in argv else print_table(items)
        return 0
    if argv[:1] == ["lanes"] and len(argv) == 2:
        items = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        bare = [it["ref"] for it in items if it["bucket"] == "ready" and not it["files"]]
        if bare:
            print(f"open-work: no files for {', '.join(bare)}; a lane with no files cannot be shown to share none. "
                  "List each item's files (plan-round step 3) and run this again.", file=sys.stderr)
            return 1
        groups = lanes(items)
        for k, g in enumerate(groups):
            files = sorted({f for it in g for f in it["files"]})
            print(f"Lane {chr(65 + k)}: {', '.join(it['ref'] for it in g)}  files: {', '.join(files) or 'none named'}")
        return 0
    print(__doc__.split("\n\n")[1], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
