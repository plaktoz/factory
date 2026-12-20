"""A pull request that changes what only the owner decides waits for the owner to merge it (AGENTS.md, "Delivering").

Sessions turn on auto-merge for their own pull requests (process row 2026-12-19-unattended-sessions D4) unless this
script names a path only the owner merges. `owner_reasons` holds the list; every other document points here.

A stop trigger that no path shows, such as a changed `Decisions` row, is the adversarial review's to catch.

The gate is the session: it runs this before it turns on auto-merge, and on exit 1 it sends the pull request to the
integration branch (process spec, "Integration branch"). The `docs-checks` job also runs `main`'s copy, as a signal on
the pull request: while auto-merge is on for a pull request into `main`, and always for an item into `integration-*`.
That run is not a guarantee: GitHub can merge on an earlier green run, and a pull request can edit its own workflow.
The owner chose to keep the session as the gate while sessions work under the owner's account (process row
`2026-12-19-github-enforces-owner-only-merges`).

Exits 1 when a path matches, 2 when git cannot list the paths. `--item` is for a pull request into `integration-*`,
with `--base` the integration branch, so only the commits it adds to the batch count: exit 0 when one of its paths
matches or it is a catch-up (it only merges `origin/main` into the batch), exit 1 otherwise, since low-risk work goes
to `main`. `--head` names the pull request's own commit, because CI checks out a merge ref. The process spec,
"Integration branch", gives the route.

    python3 -I scripts/docs-check/owner_merge.py --base origin/main                     # the paths this branch changes
    python3 -I scripts/docs-check/owner_merge.py --base origin/<integration> --head <rev> --item   # CI, for an item
    python3 -I scripts/docs-check/owner_merge.py --paths <path>...                      # named paths, for tests
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import PurePosixPath

DEPENDENCY_FILES = {"pyproject.toml", "uv.lock", "package.json", "package-lock.json"}  # the ecosystems this repo uses
# The rules a session works by, and the checks and review that hold it to them: a session never merges its own change.
RULE_PATHS = ("AGENTS.md", "docs/vision.md", "docs/approvals.md", "scripts/docs-check/", ".claude/settings",
              ".claude/hooks/", ".claude/skills/adversarial-review/")


def owner_reasons(paths: list[str]) -> list[str]:
    """One reason per changed path that only the owner may merge, in the order given."""
    reasons = []
    for path in paths:
        p = PurePosixPath(path)
        if p.parts[:2] == ("docs", "adr") and p.name != "README.md" and p.suffix == ".md":
            reasons.append(f"{path}: a proposed ADR is a question for the owner")
        elif p.parts[:1] == (".github",):
            reasons.append(f"{path}: CI, the issue form and repo settings are the owner's")
        elif p.name in DEPENDENCY_FILES or (p.name.startswith("requirements") and p.suffix in (".txt", ".in")):
            reasons.append(f"{path}: a dependency change is a stop trigger")
        elif p.parts[:2] == ("factory", "schemas"):
            reasons.append(f"{path}: a state file's schema is a data format other work reads")
        elif path.startswith(RULE_PATHS):
            reasons.append(f"{path}: a rule, check or setting sessions work by; a session does not merge its own change")
    return reasons


def changed_paths(base: str, head: str = "HEAD") -> list[str] | None:
    """Every path `head` touches since its merge base with `base`: added, changed, deleted, and both ends of a
    rename (`--no-renames`), so moving an ADR out of `docs/adr/` still names it. None when git cannot answer."""
    p = subprocess.run(["git", "diff", "--name-only", "--no-renames", "-z", f"{base}...{head}"],
                       capture_output=True, text=True)
    if p.returncode:
        print(f"owner-merge: git could not list the changed paths: {p.stderr.strip()}")
        return None
    return [name for name in p.stdout.split("\0") if name]  # -z: no quoting, so an odd file name cannot slip past


def is_catch_up(batch: str, head: str) -> bool:
    """`head` only brings `origin/main` into `batch`: its tree is the clean merge of the two, apart from its own cost
    file under `docs/retro/` (every pull request keeps one, process row `2026-12-19-trim-agents-md D4`)."""
    merged = subprocess.run(["git", "merge-tree", "--write-tree", batch, "origin/main"], capture_output=True, text=True)
    if merged.returncode:
        return False
    extra = subprocess.run(["git", "diff", "--name-only", "-z", merged.stdout.split()[0], head, "--", ".",
                            ":(exclude)docs/retro/"], capture_output=True, text=True)
    return not extra.returncode and not extra.stdout


def main(argv: list[str]) -> int:
    item = "--item" in argv
    argv = [a for a in argv if a != "--item"]
    if argv[:1] == ["--paths"]:
        paths = argv[1:]
    elif argv[:1] == ["--base"] and len(argv) in (2, 4) and argv[2:3] in ([], ["--head"]):
        paths = changed_paths(argv[1], *argv[3:])
        if paths is None:
            return 2
    else:
        print(__doc__)
        return 2
    if item and paths and is_catch_up(argv[1], argv[3] if len(argv) == 4 else "HEAD"):
        print("owner-merge: a catch-up: the head is the batch with origin/main merged in and nothing else")
        return 0
    reasons = owner_reasons(paths)
    for reason in reasons:
        print(f"owner-merge: {reason}")
    if item:
        if reasons:
            print(f"owner-merge: {len(reasons)} path(s) need the owner, so this item belongs on an integration "
                  "branch; the owner reviews it in the batch")
            return 0
        print("owner-merge: this pull request changes no owner-only path, so it goes to `main`, not an integration branch")
        return 1
    if reasons:
        print(f"owner-merge: {len(reasons)} path(s) need the owner to merge this pull request by hand. To merge it "
              "yourself, turn auto-merge off first (`gh pr merge <n> --disable-auto`), then merge.")
        return 1
    print("owner-merge: 0 paths need the owner; auto-merge may merge this pull request")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
