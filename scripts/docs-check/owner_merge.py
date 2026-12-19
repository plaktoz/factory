"""A pull request that changes what only the owner decides waits for the owner to merge it (AGENTS.md, "Delivering").

Sessions turn on auto-merge for their own pull requests (process row 2026-12-19-unattended-sessions D4). A change to
any of these still waits for a person, because it is a stop trigger or one of the rules sessions themselves follow:

- a `proposed` ADR in `docs/adr/` (a question for the owner);
- a dependency manifest or lock file (a new dependency);
- `factory/schemas/` (a data format other work reads);
- `.github/`, `.claude/settings*.json`, `AGENTS.md`, `docs/vision.md` and this script (CI, the sandbox and harness
  settings, and the rules a session works by: a session must not merge its own change to them).

A stop trigger that no path shows, such as a changed `Decisions` row, is the adversarial review's to catch.

`owner_reasons` is pure. The command prints one reason per path and exits 1 when any path matches, and 2 when git
cannot list the paths. It runs twice: a session runs it before it turns on auto-merge, and the required `docs-checks`
job runs it on every push while auto-merge is on, so GitHub cannot merge such a pull request on its own.

    python3 -I scripts/docs-check/owner_merge.py --base origin/main   # the paths this branch changes
    python3 -I scripts/docs-check/owner_merge.py --paths <path>...    # named paths, for tests
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import PurePosixPath

DEPENDENCY_FILES = {"pyproject.toml", "uv.lock", "poetry.lock", "Pipfile", "Pipfile.lock", "setup.py", "setup.cfg",
                    "package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "go.mod", "go.sum",
                    "Cargo.toml", "Cargo.lock"}
RULE_FILES = {"AGENTS.md", "docs/vision.md", "scripts/docs-check/owner_merge.py"}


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
        elif path in RULE_FILES or (p.parts[:1] == (".claude",) and p.name.startswith("settings") and p.suffix == ".json"):
            reasons.append(f"{path}: a rule or setting sessions work by; a session does not merge its own change to it")
    return reasons


def changed_paths(base: str) -> list[str] | None:
    """Every path this branch touches since its merge base with `base`: added, changed, deleted, and both ends of a
    rename (`--no-renames`), so moving an ADR out of `docs/adr/` still names it. None when git cannot answer."""
    p = subprocess.run(["git", "diff", "--name-only", "--no-renames", f"{base}...HEAD"], capture_output=True, text=True)
    if p.returncode:
        print(f"owner-merge: git could not list the changed paths: {p.stderr.strip()}")
        return None
    return [line for line in p.stdout.splitlines() if line]


def main(argv: list[str]) -> int:
    if argv[:1] == ["--paths"]:
        paths = argv[1:]
    elif argv[:1] == ["--base"] and len(argv) == 2:
        paths = changed_paths(argv[1])
        if paths is None:
            return 2
    else:
        print(__doc__)
        return 2
    reasons = owner_reasons(paths)
    for reason in reasons:
        print(f"owner-merge: {reason}")
    if reasons:
        print(f"owner-merge: {len(reasons)} path(s) need the owner to merge this pull request by hand. To merge it "
              "yourself, turn auto-merge off first (`gh pr merge <n> --disable-auto`), then merge.")
        return 1
    print("owner-merge: 0 paths need the owner; auto-merge may merge this pull request")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
