#!/usr/bin/env python3
"""Close out a merged integration batch: close each issue its item comments finish (process spec, "Closing out a
merged batch"). Run from the repo root.

    python3 -I scripts/close-batch.py [--dry-run] [--branch integration-<date>]

An item that merges into an `integration-*` branch writes `Refs #n` and names no issue in its title, and GitHub closes
an issue only for a merge into the default branch, so nothing closes the issue when the owner merges the batch. The
batch pull request carries one comment per item, by the owner's account: "Item: #<pr> (...). Finishes #a, #b and #c."
Only the `Finishes` sentence counts. A `Refs` sentence or "Finishes no issue" names nothing to close.

`parse_item` and `plan_close` are pure. `main` asks GitHub through `gh` and git, and decides nothing when `gh` fails:
an error never reads as "not merged". A second run on a closed-out batch closes nothing (every issue is already closed).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys

REPO_ITEM = re.compile(r"Item:?\s+(?:https://github\.com/([^/\s]+/[^/\s]+)/pull/|#)(\d+)")
FENCE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,}).*?^[ \t]{0,3}\1[`~]*[ \t]*$", re.DOTALL | re.MULTILINE)
SPAN = re.compile(r"(`+)[^`].*?(?<!`)\1(?!`)|(`+)`\2", re.DOTALL)
LINE_MARKUP = re.compile(r"^(?:[ \t]*>.*|(?: {4}|\t).*)$", re.MULTILINE)  # a quote line, an indented code line


# Block-level markup can hide a line from a reader: a fence, an HTML tag or comment, a quote line, an indented block.
# A comment that has any of it is ambiguous and closes nothing: a session closes its issues by hand. Inline code in
# prose is normal (four of the twelve real comments quote a commit or a path) and is only removed by `plain`.
BLOCK_MARKUP = re.compile(r"^[ \t]{0,3}(?:`{3,}|~{3,})|<(?:[A-Za-z][A-Za-z0-9-]*[\s/>]|/[A-Za-z]|!--)|^[ \t]*>"
                          r"|^(?: {4}|\t)|^[ \t]{0,3}\[[^\]\n]+\]:", re.MULTILINE)


def has_markup(body: str) -> bool:
    """True when the comment holds a fence, an HTML tag or comment, a quote line or an indented block."""
    return bool(BLOCK_MARKUP.search(body))


def plain(body: str) -> str:
    """The comment's own words: fenced code, code spans of any backtick length, blockquote lines and indented code
    lines removed. Text inside them is quoted or an example, not the item's status, and a bracket inside a code span
    would move the description's bracket depth. A fence runs to a closing fence of the same character and at least as
    long, or to the end of the comment if it is never closed; the line rules never cross a line, so a quote cannot
    swallow a later `Closes:` line."""
    body = FENCE.sub(" ", body)
    body = re.sub(r"^[ \t]{0,3}(`{3,}|~{3,}).*\Z", " ", body, flags=re.DOTALL | re.MULTILINE)  # an unclosed fence
    body = SPAN.sub(" ", body)
    return LINE_MARKUP.sub(" ", body)

# A `Finishes` sentence starts at the start of the comment or after a full stop and a space, at bracket depth zero: a
# full stop inside the item's description ("(follow-up (x). Finishes #2 later)") is not a sentence boundary, and nor is
# a closing bracket. The issues it finishes are the list right after the word, `#a`, `#b` and `#c`, joined by commas
# and "and", and the list must END the sentence (a full stop, a colon or the end of the comment follows the last
# number). Words after it ("and #2 stays open", "#2 does not finish") mean the comment is not the plain list the real
# comments use, so the whole sentence closes nothing: a missed finish leaves an issue open for a person, and a false
# one closes it wrongly. All six real positive comments of 2026-12-20 to 2026-12-31 fit this shape.
FINISHES = re.compile(r"(?:\A|(?<=\.)\s+)Finishes\s+(#\d+(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+)#\d+)*)(?=[.:](?:\s|$)|\s*$)", re.IGNORECASE)


# The machine line (process spec, "The batch pull request"): `Closes: #1 #2, #3` on a line of its own, or `Closes: none`.
# Numbers only, separated by spaces or commas. A line with any other word on it names nothing. When a comment has a
# `Closes:` line it alone decides the issues and the `Finishes` sentence is not read; a comment without one is read as
# the twelve real comments of 2026-12-20 to 2026-12-31 are, by FINISHES.
CLOSES = re.compile(r"^[ \t]*Closes:[ \t]*(.*?)[ \t]*$", re.IGNORECASE | re.MULTILINE)
CLOSES_LIST = re.compile(r"#\d+(?:(?:[ \t]*,[ \t]*|[ \t]+)#\d+)*")


def _closes_lines(text: str) -> list[int] | None:
    """The issues on the `Closes:` lines of `text`, or None when it has no such line. `text` is the comment as written,
    never the output of `plain`: removing a code span from a line could erase a qualifier the author wrote on it
    ("Closes: #9" then a code span saying "only after the live run") or the words before it, and leave a clean
    directive."""
    found = CLOSES.findall(text)
    if not found:
        return None
    issues: list[int] = []
    for line in found:
        if CLOSES_LIST.fullmatch(line):
            issues += [int(n) for n in re.findall(r"#(\d+)", line)]
    return issues


def _depth(text: str) -> int:
    """How many brackets are still open at the end of `text`."""
    depth = 0
    for ch in text:
        depth += (ch in "([{") - (ch in ")]}")
    return max(depth, 0)


def parse_item(body: str, repo: str | None = None) -> tuple[int | None, list[int]]:
    """(the item's pull request number or None, the issues its `Finishes` sentence names).

    Only a list of `#n` that starts a sentence at bracket depth zero and ends it counts (see FINISHES). A `Refs`
    sentence, a `finishes` inside another sentence or the item's description, a list followed by a clause, quoted or
    code text, and "Finishes no issue" each name nothing. An item link to another repository (`repo` is this one,
    as `owner/name`) names no item, because its number is not a pull request here."""
    original, ambiguous = body, has_markup(body)
    body = plain(body)
    m = REPO_ITEM.search(body)
    item = int(m.group(2)) if m else None
    if m and m.group(1) and repo and m.group(1).lower() != repo.lower():
        item = None
    if ambiguous:
        return item, []
    issues = _closes_lines(original)
    if issues is None:
        issues = []
        for s in FINISHES.finditer(body):
            if _depth(body[:s.start()]) == 0:
                issues += [int(n) for n in re.findall(r"#(\d+)", s.group(1))]
    return item, list(dict.fromkeys(issues))


class Plan:
    """What to close and why not. A plain class: the tests load this file by path, and `@dataclass` needs the module in
    `sys.modules`, which Python 3.13 does not find for such a load."""

    def __init__(self) -> None:
        self.close: dict[int, int] = {}  # issue -> the item pull request that finished it
        self.already: list[int] = []
        self.kept: list[int] = []  # kiv: the owner holds it
        self.missing: list[int] = []  # named by a comment, but no such issue
        self.refused: list[str] = []  # one line per comment that closes nothing, with the reason


def merged_batch(prs: list[dict], *, tip: str) -> dict | None:
    """The merged pull request into `main` whose head commit is the branch's tip, so an earlier batch of the same name
    never counts (process spec, "One at a time")."""
    return next((p for p in prs if p.get("headRefOid") == tip and p.get("mergedAt")), None)


def plan_close(*, branch: str, batch_merged_at: str, comments: list[dict], owner: str, items: dict[int, dict],
               in_main, issue_states: dict[int, str], kiv: set[int], repo: str | None = None) -> Plan:
    """Which issues to close. Only the owner's account counts. An item must be merged into `branch`, with its merge
    commit in `origin/main` (`in_main`), and before the batch did. A late item is sent back to `main`, not closed."""
    plan = Plan()
    for c in comments:
        if (c.get("author") or {}).get("login") != owner:
            continue
        number, finished = parse_item(c.get("body") or "", repo)
        if number is None:
            if finished:
                plan.refused.append(f"a comment names no item pull request: {(c.get('body') or '')[:60]!r}")
            continue
        pr = items.get(number)
        if pr is None:
            plan.refused.append(f"#{number}: no such pull request, so it closes nothing")
            continue
        if pr.get("state") != "MERGED" or pr.get("baseRefName") != branch:
            plan.refused.append(f"#{number}: not merged into {branch}, so it closes nothing")
            continue
        oid = (pr.get("mergeCommit") or {}).get("oid") or ""
        if not in_main(oid):
            plan.refused.append(f"#{number}: its merge commit is not in origin/main, so it closes nothing")
            continue
        if (pr.get("mergedAt") or "") > batch_merged_at:
            plan.refused.append(f"#{number}: late, it merged after the batch did; send it back to main")
            continue
        for n in finished:
            state = issue_states.get(n)
            if state is None:
                plan.missing.append(n)
            elif n in kiv:
                plan.kept.append(n)
            elif state != "OPEN":
                plan.already.append(n)
            elif n not in plan.close:
                plan.close[n] = number
    return plan


# --- GitHub and git: the only part that is not pure ---

def _run(args: list[str]) -> tuple[str | None, str | None]:
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, f"{args[0]} failed: {e}"
    return (r.stdout, None) if r.returncode == 0 else (None, f"{' '.join(args[:3])} failed: {r.stderr.strip()[:400]}")


NOT_FOUND = re.compile(r"Could not resolve to an? (?:issue|pull ?request|PullRequest|Issue)", re.IGNORECASE)


def lookup(run_gh, args: list[str]):
    """The JSON `gh` printed, None when GitHub says there is no such record, and a RuntimeError for any other failure
    (a rate limit, a network error, a login problem), because a failed call decides nothing (process spec)."""
    out, why = run_gh(args)
    if why is None:
        return json.loads(out or "null")
    if NOT_FOUND.search(why):
        return None
    raise RuntimeError(why)


def _json(args: list[str]):
    return lookup(_run, args)


def _owner() -> str:
    return _json(["gh", "api", "user"])["login"]


def repo_of(url: str) -> str:
    """`owner/name` from an origin URL. A URL that is not a GitHub repository raises, because without the repository an
    item link to another repository would be read as a pull request here, and a failed lookup decides nothing."""
    m = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?\s*$", (url or "").strip())
    if not m:
        raise RuntimeError(f"cannot read a GitHub repository from the URL of origin ({(url or '').strip()[:60]!r})")
    return m.group(1)


def _repo() -> str:
    out, why = _run(["git", "remote", "get-url", "origin"])
    if why:
        raise RuntimeError(why)
    return repo_of(out)


def integration_branches(ls_remote: str, *, only: str | None = None) -> list[tuple[str, str]]:
    """(branch, tip) for each `integration-<date>` branch at the top level of `git ls-remote --heads` output. The
    remote pattern `integration-*` also matches `plaktoz/integration-route-in-force`, which is not a batch."""
    found = []
    for line in ls_remote.splitlines():
        tip, _, ref = line.partition("\t")
        name = ref.removeprefix("refs/heads/")
        if re.fullmatch(r"integration-\d{4}-\d{2}-\d{2}[a-z]?", name) and only in (None, name):
            found.append((name, tip))
    return found


def batches(only: str | None) -> list[tuple[str, str]]:
    out, why = _run(["git", "ls-remote", "--heads", "origin", "integration-*"])
    if why:
        raise RuntimeError(why)
    return integration_branches(out, only=only)


def git_is_ancestor(oid: str) -> int:
    """The exit code of `git merge-base --is-ancestor <oid> origin/main`: 0 yes, 1 no, anything else is git failing."""
    return subprocess.run(["git", "merge-base", "--is-ancestor", oid, "origin/main"], capture_output=True).returncode


def run(branch: str, tip: str, *, owner: str, dry: bool, gh=None, is_ancestor=git_is_ancestor,
        repo: str | None = None) -> int:
    """Close out one branch. `gh` takes an argv and returns (stdout, None) or (None, why); `is_ancestor` takes a commit
    and returns git's exit code. Both default to the real calls, and the tests pass fakes."""
    gh_raw = gh or _run

    def gh(args):
        """Every call names the repository, so a `GH_REPO` in the environment cannot point `gh` at a fork whose
        comments and issues then pass checks made against origin's git history."""
        return gh_raw(args + ["--repo", repo]) if repo else gh_raw(args)

    def ask(args):
        return lookup(gh, args)

    prs = ask(["gh", "pr", "list", "--base", "main", "--head", branch, "--state", "merged", "--json",
               "number,headRefOid,mergedAt"])
    batch = merged_batch(prs, tip=tip)
    if batch is None:
        print(f"{branch}: not a merged batch (no merged pull request into main has its tip {tip[:7]}), left alone")
        return 0
    data = ask(["gh", "pr", "view", str(batch["number"]), "--json", "comments"])
    comments = data["comments"]
    mine = [c for c in comments if (c.get("author") or {}).get("login") == owner]  # only these can close anything
    numbers = {parse_item(c.get("body") or "", repo)[0] for c in mine}
    numbers.discard(None)
    items = {}
    for n in sorted(numbers):
        pr = ask(["gh", "pr", "view", str(n), "--json", "state,baseRefName,mergeCommit,mergedAt"])
        if pr is not None:
            items[n] = pr
    wanted = {n for c in mine for n in parse_item(c.get("body") or "", repo)[1]}
    states, kiv = {}, set()
    for n in sorted(wanted):
        d = ask(["gh", "issue", "view", str(n), "--json", "state,labels"])
        if d is not None:
            states[n] = d["state"]
            if any(label["name"] == "kiv" for label in d["labels"]):
                kiv.add(n)

    def in_main(oid: str) -> bool:
        if not oid:
            return False
        code = is_ancestor(oid)
        if code not in (0, 1):  # 1 is "not an ancestor"; anything else is git failing, which decides nothing
            raise RuntimeError(f"git merge-base failed for {oid[:7]} (exit {code}); run git fetch origin")
        return code == 0

    plan = plan_close(branch=branch, batch_merged_at=batch["mergedAt"], comments=comments, owner=owner, items=items,
                      in_main=in_main, issue_states=states, kiv=kiv, repo=repo)
    print(f"{branch}: merged batch #{batch['number']}")
    for n, item in sorted(plan.close.items()):
        print(f"  close #{n} (finished by item #{item})")
    for label, ns in (("already closed", plan.already), ("kiv, left open", plan.kept), ("no such issue", plan.missing)):
        if ns:
            print(f"  {label}: " + ", ".join(f"#{n}" for n in sorted(ns)))
    for why in plan.refused:
        print(f"  closes nothing: {why}")
    if dry:
        print("  dry run: nothing closed")
        return 0
    failed = False
    for n, item in sorted(plan.close.items()):
        out, why = gh(["gh", "issue", "close", str(n), "--comment",
                         f"Closed by hand at the close-out of batch #{batch['number']} ({branch}): finished by item "
                         f"#{item}, merged into {branch} and in origin/main."])
        print(f"  closed #{n}" if not why else f"  could not close #{n}: {why}")
        failed = failed or bool(why)
    return 2 if failed else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="print what would close, change nothing")
    ap.add_argument("--branch", help="only this integration branch")
    args = ap.parse_args(argv)
    try:
        owner = _owner()
        repo = _repo()
        found = batches(args.branch)
        if not found:
            print("no integration-* branch on origin")
        code = 0
        for branch, tip in found:
            code = max(code, run(branch, tip, owner=owner, dry=args.dry_run, repo=repo))
    except RuntimeError as e:  # a failed gh or git call decides nothing
        print(f"close-batch: {e}; nothing more was closed", file=sys.stderr)
        return 2
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
