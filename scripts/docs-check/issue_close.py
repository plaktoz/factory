"""A merged pull request must not leave the issue its title names open (AGENTS.md, "Close the ticket with the work").

The title is the claim of what a pull request finishes: "Stop a task after max_interruptions crashes (#87)". A body
may name an issue it only touches, so the body is not read. A pull request that only touches an issue writes
`Refs #n` in its body and leaves the number out of the title.

`open_issue_problems` is pure. `fetch` asks GitHub through `gh` and returns `(data, None)`, or `(None, why)` when
it cannot answer, so the check is skipped with its reason on a machine with no network or no login and never fails for
that reason. It lists open issues first; with none open it reads no pull request, since no title can name one.
Otherwise it reads closed pull requests on `main` newest-updated first, a page at a time, keeps the merged ones updated
since the oldest open issue was opened, and stops at the first one updated before that: a title can only name an issue
that existed when it was written, and merging a pull request or editing its title updates it (`updated_at >= merged_at`
held on every row read on 2026-12-20). A page out of that order is a skip, not a pass. It reads the live list, not the search index, which lags a
fresh merge and stops at 1000. (A cap of 200 on the whole history skipped the check on every run once `main` had 328
merged pull requests.)
"""
from __future__ import annotations

import json
import re
import subprocess
import time

LIMIT = 1000  # how many open issues to ask GitHub for; a full list is a skip, not a pass
PAGES = 50  # pages of 100 pull requests read at most; reaching it is a skip, not a pass
DEADLINE = 120  # seconds for all the pages together; reaching it is a skip, not a pass
CLOSE_FROM = "2026-11-22"  # the day the rule was written; earlier pull requests are exempt


def open_issue_problems(merged_prs: list[dict], open_issues: set[int]) -> list[str]:
    """One problem per issue a merged pull request's title names that is still open."""
    problems = []
    for pr in merged_prs:
        if (pr.get("mergedAt") or "")[:10] < CLOSE_FROM:
            continue
        for n in sorted({int(m) for m in re.findall(r"#(\d+)", pr.get("title") or "")}):
            if n in open_issues:
                problems.append(f"PR #{pr['number']} is merged and its title names issue #{n}, which is still open: "
                                f"close it, or name it as `Refs #{n}` in the body and not in the title")
    return problems


def _gh(args: list[str], cwd: str) -> tuple[list | None, str | None]:
    """(the JSON gh printed, None), or (None, why gh gave no answer)."""
    try:
        out = subprocess.run(["gh", *args], capture_output=True, text=True, check=True, cwd=cwd, timeout=20).stdout
        return json.loads(out), None
    except subprocess.TimeoutExpired:
        return None, "timed out after 20s"
    except subprocess.CalledProcessError as e:
        return None, f"exited {e.returncode}"
    except (OSError, ValueError) as e:
        return None, type(e).__name__


def fetch(root: str) -> tuple[tuple[list[dict], set[int]] | None, str | None]:
    """((merged pull requests that could name an open issue, open issue numbers), None), or (None, why it is skipped)."""
    issues, err = _gh(["issue", "list", "--state", "open", "--limit", str(LIMIT), "--json", "number,createdAt"], root)
    if issues is None:
        return None, f"gh could not list the open issues ({err})"
    if len(issues) >= LIMIT:
        return None, f"{LIMIT} or more open issues, so the list may be cut short: raise LIMIT in issue_close.py"
    if not issues:
        return ([], set()), None
    since = max(CLOSE_FROM, min((i.get("createdAt") or "")[:10] for i in issues))
    merged: dict[int, dict] = {}  # by number: a pull request updated mid-read shifts the pages and is seen twice
    last, stop_at = "9999", time.monotonic() + DEADLINE
    for page in range(1, PAGES + 1):
        if time.monotonic() > stop_at:
            return None, f"reading the pull requests took over {DEADLINE}s"
        rows, err = _gh(["api", f"repos/{{owner}}/{{repo}}/pulls?state=closed&base=main&sort=updated&direction=desc"
                                f"&per_page=100&page={page}"], root)
        if rows is None:
            return None, f"gh could not list the merged pull requests ({err})"
        for r in rows:
            updated = r.get("updated_at") or ""
            if updated > last:
                return None, f"GitHub listed pull request #{r.get('number')} out of update order"
            last = updated
            if (r.get("merged_at") or "")[:10] >= CLOSE_FROM and updated[:10] >= since:
                merged[r["number"]] = {"number": r["number"], "title": r.get("title"), "mergedAt": r["merged_at"]}
        if len(rows) < 100 or last[:10] < since:
            return (list(merged.values()), {i["number"] for i in issues}), None
    return None, f"more than {PAGES} pages of pull requests updated since {since}: raise PAGES in issue_close.py"
