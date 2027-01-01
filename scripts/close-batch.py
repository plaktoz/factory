#!/usr/bin/env python3
"""Close out a merged integration batch: close each issue its item comments finish (process spec, "Closing out a
merged batch"). Run from the repo root.

    python3 -I scripts/close-batch.py [--branch integration-<date>]

The script only reads. It lists each issue a merged batch finished and prints the command that closes it; a session
reads the list and runs each `gh issue close` itself. A comment the parser misreads can then put a wrong line in the
list, and nothing more: no code path in this file writes to GitHub, and `run` refuses any write verb (`read_only`).

An item that merges into an `integration-*` branch writes `Refs #n` and names no issue in its title, and GitHub closes
an issue only for a merge into the default branch, so nothing closes the issue when the owner merges the batch. The
batch pull request carries one comment per item, by the owner's account: "Item: #<pr> (...). Finishes #a, #b and #c."
Only the `Finishes` sentence counts. A `Refs` sentence or "Finishes no issue" names nothing to close.

`parse_item` and `plan_close` are pure. `main` asks GitHub through `gh` and git, and decides nothing when `gh` fails:
an error never reads as "not merged". A second run on a closed-out batch lists nothing (every issue is already closed).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys

REPO_ITEM = re.compile(r"Item:?\s+(?:https://github\.com/([^/\s]+/[^/\s]+)/pull/|#)(\d+)")
# The comment is read exactly as written, and nothing is removed from it: removing a code span can erase a qualifier or
# create a directive, and a construct can hide a line from a reader. So anything a reader might not see as plain text
# makes the comment AMBIGUOUS, and an ambiguous comment closes nothing (a session closes its issues by hand):
#   a fence, an HTML tag or comment, a quote line, an indented block, a reference definition,
#   or a line with an odd number of backticks (a code span that crosses a line break leaves one on each line it touches).
# A complete code span inside the item's description is normal (four of the twelve real comments quote a commit or a
# path); it is harmless because a directive is read only from a part of the text that has no backtick (see below).
BLOCK_MARKUP = re.compile(r"^[ \t]{0,3}(?:`{3,}|~{3,})|<(?:[A-Za-z][A-Za-z0-9-]*[\s/>]|/[A-Za-z]|!--)|^[ \t]*>"
                          r"|^(?: {4}|\t)|^[ \t]{0,3}\[[^\]\n]+\]:", re.MULTILINE)


def has_markup(body: str) -> bool:
    """True when the comment is ambiguous: block markup, or a line with an odd number of backticks."""
    return bool(BLOCK_MARKUP.search(body)) or any(line.count("`") % 2 for line in body.split("\n"))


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
    """The issues on the `Closes:` lines of `text`, or None when it has no such line. The comment as written: a code
    span on the line is a word on it, so `CLOSES_LIST` does not match and the line names nothing."""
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
    """(the item's pull request number or None, the issues it finishes), read from the comment exactly as written.

    The item is named on the first line. The issues come from a `Closes: #a #b` line if there is one, else from a
    `Finishes #a, #b.` sentence (see FINISHES). Nothing is rewritten before reading. An ambiguous comment (see
    `has_markup`) names no issue, and a directive line or sentence with a backtick on it names none either, so a code
    span can neither hold a qualifier nor create a boundary. An item link to another repository (`repo` is this one,
    as `owner/name`) names no item, because its number is not a pull request here."""
    first = body.split("\n", 1)[0]
    m = REPO_ITEM.search(first) if "`" not in first.split("(", 1)[0] else None
    item = int(m.group(2)) if m else None
    if m and m.group(1) and repo and m.group(1).lower() != repo.lower():
        item = None
    if has_markup(body):
        return item, []
    issues = _closes_lines(body)
    if issues is None:
        issues = []
        for sentence in FINISHES.finditer(body):
            line_start = body.rfind("\n", 0, sentence.start()) + 1
            line_end = body.find("\n", sentence.end())
            line = body[line_start:line_end if line_end >= 0 else len(body)]
            head = line[:sentence.start() - line_start]
            # a backtick after the description means a span could hold a qualifier or create a boundary
            if _depth(body[:sentence.start()]) == 0 and "`" not in line[sentence.start() - line_start:] \
                    and "`" not in head.rsplit(")", 1)[-1]:
                issues += [int(n) for n in re.findall(r"#(\d+)", sentence.group(1))]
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
               in_main, issue_states: dict[int, str], kiv: set[int], repo: str | None = None,
               reverted=lambda oid: False, batch_merge: str | None = None) -> Plan:
    """Which issues to close. Only the owner's account counts. An item must be merged into `branch`, with its merge
    commit in `origin/main` (`in_main`), and before the batch did. A late item is sent back to `main`, not closed."""
    plan = Plan()
    if batch_merge and reverted(batch_merge):
        plan.refused.append(f"the batch's own merge {batch_merge[:7]} was reverted on main, so every item in it was "
                            "undone and nothing closes")
        return plan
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
        if reverted(oid):
            plan.refused.append(f"#{number}: reverted on main after it merged, so the issue it finished was undone")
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


def _owner(gh=None) -> str:
    """The logged-in account on github.com. `--hostname` pins the host: `gh api user` takes its host from GH_HOST, so
    an Enterprise host in the environment would return that server's login and authorize the wrong comments."""
    return lookup(gh or _run, OWNER_ARGV)["login"]


def flag_repo(repo: str) -> str:
    """The value for `--repo`: the host too. `--repo owner/name` takes its host from GH_HOST, so a session whose
    environment names an Enterprise server would otherwise act there while the script checked github.com."""
    return repo if "/" not in repo or repo.count("/") > 1 else f"github.com/{repo}"


GITHUB_HOSTS = {"github.com", "www.github.com"}
SCP_URL = re.compile(r"^(?:[\w.-]+@)?([\w.-]+):(?!//)([^/\s][^\s]*)$")  # git@github.com:owner/name.git


def repo_of(url: str) -> str:
    """`owner/name` from an origin URL on github.com. The host is parsed and compared whole: `enterprise-github.com`,
    `github.com.evil.io` and a path that merely contains `github.com` are refused. Anything that is not a GitHub
    repository raises, because without the repository an item link to another repository would be read as a pull
    request here, and a failed lookup decides nothing."""
    from urllib.parse import urlsplit
    url = (url or "").strip()
    host = path = scheme = ""
    m = SCP_URL.match(url)
    if m and "://" not in url:  # git@github.com:o/r.git is ssh
        host, path, scheme = m.group(1), m.group(2), "ssh"
    else:
        parts = urlsplit(url)
        host, path, scheme = (parts.hostname or ""), parts.path, parts.scheme.lower()
    # Only the transports that reach GitHub over the network. git reads file://, ftp://, git:// and http:// by their own
    # rules, and file://github.com/o/r is the LOCAL path /o/r, whatever its host says.
    if scheme not in ("https", "ssh"):
        raise RuntimeError(f"origin uses {scheme or 'no'} transport, not https or ssh ({url[:60]!r})")
    path = path.lstrip("/").removesuffix(".git").rstrip("/")
    if host.lower() not in GITHUB_HOSTS or not re.fullmatch(r"[\w.-]+/[\w.-]+", path):
        raise RuntimeError(f"cannot read a GitHub repository from the URL of origin ({url[:60]!r})")
    return path


# git config that changes where an https push goes or whether its server is checked. `get-url` shows none of them.
HTTP_KEYS_THAT_MOVE_A_PUSH = {"http.curloptresolve", "http.sslverify", "http.proxy", "http.sslcainfo", "http.sslcapath",
                              "http.sslcert", "http.sslkey", "http.sslcertpasswordprotected", "http.proxysslcainfo"}


def push_repo_matches(repo: str, *, cwd: str | None = None) -> bool:
    """True when EVERY push destination of origin is the repository the script checked. `git push origin --delete`
    pushes to every push URL, and `get-url --push` prints only the first, so each one is read with `--all`. One
    destination elsewhere, or one that is not a GitHub https or ssh URL, makes the check false."""
    out = subprocess.run(["git", "remote", "get-url", "--push", "--all", "origin"], capture_output=True, text=True,
                         cwd=cwd)
    if out.returncode != 0 or not out.stdout.strip():
        raise RuntimeError("git could not read origin's push URLs")
    # One accepted form, and everything else is refused. A list of transports to refuse lost a form each round: an scp
    # form with no user, a remote helper that git reads by remote.origin.vcs, an ssh URL whose host ssh config moves.
    # The transport is https only when the URL is https AND no remote helper is selected for origin.
    helper = subprocess.run(["git", "config", "--get", "remote.origin.vcs"], capture_output=True, text=True, cwd=cwd)
    if helper.returncode == 0 and helper.stdout.strip():
        return False
    # An http setting can send an https push elsewhere (curloptResolve), route it (proxy) or accept any server
    # (sslVerify). The key names are matched case-insensitively, since git config keys are.
    keys = subprocess.run(["git", "config", "--get-regexp", r"^http\."], capture_output=True, text=True, cwd=cwd)
    if any(line.split()[0].lower() in HTTP_KEYS_THAT_MOVE_A_PUSH for line in keys.stdout.splitlines() if line.strip()):
        return False
    for url in out.stdout.split():
        if not url.startswith("https://") or "@" in url.split("/")[2]:
            return False  # not plain https, or a credential is in the host part
        try:
            if repo_of(url) != repo:
                return False
        except RuntimeError:
            return False
    return True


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


READ_VERBS = {("pr", "view"), ("pr", "list"), ("issue", "view"), ("issue", "list")}
# `gh api` can write (`-X POST`), so it is never allowed by verb. The one call the script makes, the owner lookup, is
# allowed by its exact argv.
OWNER_ARGV = ["gh", "api", "--hostname", "github.com", "user"]


def read_only(gh):
    """`gh` that refuses any argv that is not a read. A parser bug can change what the script prints, and nothing it
    prints is acted on by the script, but this also stops a later edit from adding a write without a test failing."""
    def guarded(args):
        if args != OWNER_ARGV and (len(args) < 3 or (args[1], args[2]) not in READ_VERBS):
            raise RuntimeError(f"close-batch is read-only and will not run: {' '.join(args[:3])}")
        return gh(args)
    return guarded


def make_gh(gh, repo: str | None):
    """The `gh` that `run` uses: read-only, and naming the repository on every call, so a `GH_REPO` in the environment
    cannot point `gh` at a fork whose comments and issues then pass checks made against origin's git history."""
    guarded = read_only(gh)
    return lambda args: guarded(args + ["--repo", repo]) if repo else guarded(args)


def is_reverted(oid: str, *, cwd: str | None = None) -> bool:
    """True when a commit on origin/main reverts `oid` (git's standard revert message names it). Ancestry alone cannot
    tell a merge that stands from one undone later: both stay in origin/main."""
    out = subprocess.run(["git", "log", "origin/main" if cwd is None else "HEAD", "-F", f"--grep=This reverts commit {oid}",
                          "--format=%H"], capture_output=True, text=True, cwd=cwd)
    if out.returncode != 0:
        raise RuntimeError(f"git log failed while checking for a revert of {oid[:7]}")
    return bool(out.stdout.strip())


def git_is_ancestor(oid: str) -> int:
    """The exit code of `git merge-base --is-ancestor <oid> origin/main`: 0 yes, 1 no, anything else is git failing."""
    return subprocess.run(["git", "merge-base", "--is-ancestor", oid, "origin/main"], capture_output=True).returncode


def batch_base(batch_merge: str, *, cwd: str | None = None) -> str | None:
    """`main` as it was before the batch merged: the first parent of the batch pull request's merge commit. The
    integration branch's own commits (an item, and a commit that undoes it by hand) lie between this and the merge, so
    a range that starts at the merge commit hides them."""
    out = subprocess.run(["git", "rev-parse", f"{batch_merge}^1"], capture_output=True, text=True, cwd=cwd)
    return out.stdout.strip() or None if out.returncode == 0 else None


def run(branch: str, tip: str, *, owner: str, gh=None, is_ancestor=git_is_ancestor, repo: str | None = None,
        base_of=batch_base, push_matches=push_repo_matches) -> int:
    """List what one merged batch finished. `gh` takes an argv and returns (stdout, None) or (None, why); `is_ancestor`
    takes a commit and returns git's exit code. Both default to the real calls, and the tests pass fakes. Nothing is
    written to GitHub."""
    gh = make_gh(gh or _run, flag_repo(repo) if repo else None)

    def ask(args):
        return lookup(gh, args)

    prs = ask(["gh", "pr", "list", "--base", "main", "--head", branch, "--state", "merged", "--json",
               "number,headRefOid,mergedAt,mergeCommit"])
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
                      in_main=in_main, issue_states=states, kiv=kiv, repo=repo, reverted=is_reverted,
                      batch_merge=(batch.get("mergeCommit") or {}).get("oid"))
    print(f"{branch}: merged batch #{batch['number']}")
    flag = f" --repo {flag_repo(repo)}" if repo else ""  # the commands a session runs name the repository the script checked
    print(f"  Read with: gh pr view {batch['number']}{flag} --comments")
    merge = (batch.get("mergeCommit") or {}).get("oid")
    base = base_of(merge) if merge else None
    if base:  # the whole history a revert could sit in: main before the batch, to now
        print(f"  Check history: git log --oneline {base[:12]}..origin/main")
    else:  # say so: a skipped check that prints nothing is a check nobody notices is missing
        print("  Check history: the batch's merge commit or its first parent cannot be found, so the range cannot be "
              "printed; read `git log origin/main` since the branch was made")
    print(f"  Open pull requests on the branch: gh pr list --base {branch}{flag}")
    print(f"  For each one, turn auto-merge off then move it to main: gh pr merge <n>{flag} --disable-auto; "
          f"gh pr edit <n>{flag} --base main")
    for n, item in sorted(plan.close.items()):
        print(f"  close #{n}: finished by item #{item}. Read its comment, then run: gh issue close {n}{flag} --comment "
              f"\"Closed by hand at the close-out of batch #{batch['number']} ({branch}): finished by item #{item}.\"")
    if repo:
        if push_matches(repo):
            print(f"  Delete the branch, only after the owner says so: git push origin --delete {branch}")
        else:
            print(f"  Do not delete the branch: origin's push URL is not {repo}. `git push origin --delete` goes to the "
                  "push URL, which this script did not check, so the deletion would land in another repository.")
    for label, ns in (("already closed", plan.already), ("kiv, left open", plan.kept), ("no such issue", plan.missing)):
        if ns:
            print(f"  {label}: " + ", ".join(f"#{n}" for n in sorted(ns)))
    for why in plan.refused:
        print(f"  closes nothing: {why}")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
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
            code = max(code, run(branch, tip, owner=owner, repo=repo))
    except RuntimeError as e:  # a failed gh or git call decides nothing
        print(f"close-batch: {e}", file=sys.stderr)
        return 2
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
