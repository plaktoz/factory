"""A pull request that changes what only the owner decides waits for the owner to merge it (AGENTS.md, "Delivering").

Sessions turn on auto-merge for their own pull requests (process row 2026-12-19-unattended-sessions D4) unless this
script names a path only the owner merges; those go to the integration branch (process spec, "Integration branch").
`owner_reasons` holds the list; every other document points here.

A stop trigger that no path shows, such as a changed `Decisions` row, is the adversarial review's to catch.

The gate is the session: it runs this before it turns on auto-merge, and on exit 1 it sends the pull request to the
integration branch (process spec, "Integration branch"). The `docs-checks` job also runs `main`'s copy, as a signal on
the pull request: while auto-merge is on for a pull request into `main`, and always for an item into `integration-*`.
That run is not a guarantee: GitHub can merge on an earlier green run, and a pull request can edit its own workflow.
The owner chose to keep the session as the gate while sessions work under the owner's account (process row
`2026-12-19-github-enforces-owner-only-merges`).

Exits 1 when a path matches, 2 when git cannot list the paths. `--item <batch>` runs in CI on a pull request into
`integration-*` and flips the answer: exit 0 when a path matches or it is a catch-up, exit 1 otherwise, since low-risk
work goes to `main`. `item_paths` says which paths count; the process spec, "Integration branch", gives the route.

    python3 -I scripts/docs-check/owner_merge.py --base origin/main               # the paths this branch changes
    python3 -I scripts/docs-check/owner_merge.py --item origin/<integration>      # CI, for a pull request into a batch
    python3 -I scripts/docs-check/owner_merge.py --paths <path>...                # named paths, for tests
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


def changed_paths(base: str) -> list[str] | None:
    """Every path this branch touches since its merge base with `base`: added, changed, deleted, and both ends of a
    rename (`--no-renames`), so moving an ADR out of `docs/adr/` still names it. None when git cannot answer."""
    return _diff_names([f"{base}...HEAD"])


def item_paths(batch: str) -> list[str] | None:
    """Every path HEAD (CI's merge ref: the pull request merged onto the batch) changes against its first parent, with
    both first brought up to date with `origin/main`. So neither the batch's earlier items nor what `main` gained since
    count as this pull request's own, and a catch-up (it only merges `origin/main` into the batch) changes nothing.
    The first parent is the batch as GitHub merged onto it: `batch`'s tip, or a commit only the batch has (it moved on
    after the merge ref was built). Otherwise HEAD is no merge ref and the paths cannot be told apart. None then, when
    git cannot answer, or when a merge with `origin/main` conflicts, except a catch-up resolving the batch's conflict."""
    if not _is_batch_commit("HEAD^1", batch):
        print(f"owner-merge: HEAD is not a merge onto {batch} (CI's merge ref), so the paths cannot be told apart")
        return None
    trees = []
    for rev in ("HEAD^1", "HEAD"):
        merged = subprocess.run(["git", "merge-tree", "--write-tree", "--name-only", "-z", rev, "origin/main"],
                                capture_output=True, text=True)
        if merged.returncode not in (0, 1):
            print(f"owner-merge: git could not merge {rev} with origin/main: {merged.stderr.strip()[:200]}")
            return None
        tree, *rest = merged.stdout.split("\0")
        conflicted = set(rest[:rest.index("")] if "" in rest else rest)
        if merged.returncode and not (rev == "HEAD^1" and _ok("merge-base", "--is-ancestor", "origin/main", "HEAD")):
            print(f"owner-merge: {rev} and origin/main do not merge cleanly: {sorted(conflicted)[:5]}")
            return None
        trees.append((tree, conflicted))
    (batch_tree, resolved), (head_tree, _) = trees
    changed = _diff_names([batch_tree, head_tree])
    # A catch-up that resolves a conflict between the batch and main: the paths it resolved by hand are its only own
    # change, and resolving them is what brings main in, so they do not count.
    return None if changed is None else [p for p in changed if p not in resolved]


def _ok(*args: str) -> bool:
    return subprocess.run(["git", *args], capture_output=True).returncode == 0


def _is_batch_commit(rev: str, batch: str) -> bool:
    tip = subprocess.run(["git", "rev-parse", rev, batch], capture_output=True, text=True).stdout.split()
    if len(tip) == 2 and tip[0] == tip[1]:
        return True
    return _ok("merge-base", "--is-ancestor", rev, batch) and not _ok("merge-base", "--is-ancestor", rev, "origin/main")


def _diff_names(revs: list[str]) -> list[str] | None:
    p = subprocess.run(["git", "diff", "--name-only", "--no-renames", "-z", *revs],
                       capture_output=True, text=True)
    if p.returncode:
        print(f"owner-merge: git could not list the changed paths: {p.stderr.strip()}")
        return None
    return [name for name in p.stdout.split("\0") if name]  # -z: no quoting, so an odd file name cannot slip past


def main(argv: list[str]) -> int:
    if argv[:1] == ["--paths"]:
        paths = argv[1:]
    elif argv[:1] in (["--base"], ["--item"]) and len(argv) == 2:
        paths = (changed_paths if argv[0] == "--base" else item_paths)(argv[1])
        if paths is None:
            return 2
    else:
        print(__doc__)
        return 2
    reasons = owner_reasons(paths)
    for reason in reasons:
        print(f"owner-merge: {reason}")
    if argv[0] == "--item":
        if not paths:
            print("owner-merge: a catch-up: this pull request only brings origin/main into the batch")
            return 0
        if reasons:
            print(f"owner-merge: {len(reasons)} path(s) need the owner, so this item belongs on an integration "
                  "branch; the owner reviews it in the batch")
            return 0
        print("owner-merge: this pull request changes no owner-only path, so it goes to `main`, "
              "not an integration branch")
        return 1
    if reasons:
        print(f"owner-merge: {len(reasons)} path(s) need the owner to merge this pull request by hand. To merge it "
              "yourself, turn auto-merge off first (`gh pr merge <n> --disable-auto`), then merge.")
        return 1
    print("owner-merge: 0 paths need the owner; auto-merge may merge this pull request")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
