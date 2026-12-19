"""A pull request that changes what only the owner decides waits for the owner to merge it (AGENTS.md, "Delivering").

Sessions turn on auto-merge for their own pull requests (process row 2026-12-19-unattended-sessions D4). Three kinds of
change still wait for a person, because each is a stop trigger or the owner's own setting:

- a `proposed` ADR in `docs/adr/` (a question for the owner),
- anything under `.github/` (CI, the required check, the issue form),
- a dependency manifest or lock file (a new dependency is a stop trigger).

`owner_reasons` is pure. The command prints one reason per path and exits 1 when any path matches, so the required
`docs-checks` job fails and GitHub's auto-merge never merges the pull request; the owner merges it by hand.

    python3 -I scripts/docs-check/owner_merge.py --base origin/main   # the paths this branch changes
    python3 -I scripts/docs-check/owner_merge.py --paths <path>...    # named paths, for tests
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import PurePosixPath

DEPENDENCY_FILES = {"pyproject.toml", "uv.lock", "requirements.txt", "package.json", "package-lock.json"}


def owner_reasons(paths: list[str]) -> list[str]:
    """One reason per changed path that only the owner may merge, in the order given."""
    reasons = []
    for path in paths:
        p = PurePosixPath(path)
        if p.parts[:2] == ("docs", "adr") and p.name != "README.md" and p.suffix == ".md":
            reasons.append(f"{path}: a proposed ADR is a question for the owner")
        elif p.parts[:1] == (".github",):
            reasons.append(f"{path}: CI, the issue form and repo settings are the owner's")
        elif p.name in DEPENDENCY_FILES or p.name.startswith("requirements"):
            reasons.append(f"{path}: a dependency change is a stop trigger")
    return reasons


def changed_paths(base: str) -> list[str]:
    """Paths this branch changes since its merge base with `base`, deleted files included."""
    out = subprocess.run(["git", "diff", "--name-only", f"{base}...HEAD"], capture_output=True, text=True, check=True)
    return [line for line in out.stdout.splitlines() if line]


def main(argv: list[str]) -> int:
    if argv[:1] == ["--paths"]:
        paths = argv[1:]
    elif argv[:1] == ["--base"] and len(argv) == 2:
        paths = changed_paths(argv[1])
    else:
        print(__doc__)
        return 2
    reasons = owner_reasons(paths)
    for reason in reasons:
        print(f"owner-merge: {reason}")
    if reasons:
        print(f"owner-merge: {len(reasons)} path(s) need the owner to merge this pull request by hand")
        return 1
    print("owner-merge: 0 paths need the owner; auto-merge may merge this pull request")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
