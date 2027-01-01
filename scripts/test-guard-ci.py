"""The `test guard` step of docs-checks.yml: run scripts/test-guard.py against the right base and decide whether a loss
is waived. Run from the repo root: BASE=<base_ref> BEFORE=<event.before> python3 -I scripts/test-guard-ci.py

It is a script, not shell in the workflow, because the #574 reviews found five bugs in the shell version, most of them
filename handling (word splitting, a newline in a name). Here git's NUL-separated list is read as it is.

Base: a pull request (BASE set) is judged against the merge base with its own base branch, so an item merged into an
integration batch with a waived loss does not count against the next item. A push (BASE empty) is judged against
github.event.before, because its checkout makes origin/main the pushed commit and the guard's default would compare the
tree with itself. An all-zero BEFORE (a new branch, a tag) has nothing to compare. Anything else fails closed.

Waiver: a loss passes only when the guard finished (exit 1, a `tests:` line, a `LOST` line, no Traceback) and a file
`docs/retro/<name>.json` that the change adds or modifies has a non-empty `test_loss_allowed`. A push is judged the same
way over the commits it pushes: the pull request that merged those commits carried the same reason, and a push that
refused it would turn `main` red after a merge its own waiver authorized (#574 re-review). Exit 0 passes, 1 fails.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ZEROS = "0" * 40
COST_FILE = re.compile(r"docs/retro/[^/]+\.json")  # matched whole: one file directly in that folder; NUL keeps names whole


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], capture_output=True, check=True).stdout


def choose_base(base_ref: str, before: str) -> tuple[str | None, str | None]:
    """(base, stop message). A base of None with no message means there is nothing to compare."""
    if base_ref:
        try:
            return git("merge-base", "HEAD", f"origin/{base_ref}").decode().strip(), None
        except subprocess.CalledProcessError:
            return None, f"test guard: no merge base with origin/{base_ref}"
    if before == ZEROS:
        return None, None
    if re.fullmatch(r"[0-9a-f]{40}", before):
        # A force push replaces history: `before` is not an ancestor of HEAD, and the diff from it would show an old
        # cost file the rewritten history restored as added, so its old reason would waive a new loss (#574 review).
        if subprocess.run(["git", "merge-base", "--is-ancestor", before, "HEAD"], capture_output=True).returncode != 0:
            return None, (f"test guard: the push rewrote history ({before[:12]} is not an ancestor of HEAD); "
                          "a rewritten push is not judged, so it fails")
        return before, None
    return None, f"test guard: the push event gave no usable before commit ({before!r}); failing closed"


def cost_files(base: str) -> list[str]:
    """The cost files this change adds or modifies, as regular files only. A symlink (mode 120000) is refused: read
    through, it would borrow the reason of an older file it points at (#574 re-review, three lenses)."""
    raw = git("diff", "-z", "--raw", "--no-renames", "--diff-filter=AM", base, "HEAD", "--", "docs/retro")
    fields = raw.split(b"\0")
    out = []
    for meta, name in zip(fields[0::2], fields[1::2]):
        mode_new = meta.split()[1].decode() if meta.startswith(b":") else ""
        path = name.decode("utf-8", "surrogateescape")
        if mode_new in ("100644", "100755") and COST_FILE.fullmatch(path):
            out.append(path)
    return out


def reason_at_head(path: str) -> str:
    """The reason as committed at HEAD, read from git's object store: the working tree is not consulted."""
    try:
        blob = git("show", f"HEAD:{path}")
        recorded = json.loads(blob.decode("utf-8")).get("test_loss_allowed")
    except (subprocess.CalledProcessError, ValueError, AttributeError):
        return ""
    return recorded.strip() if isinstance(recorded, str) else ""


def finished_loss_report(rc: int, out: str) -> bool:
    """A loss the guard reported to the end. A crash after a LOST line, or any exit other than 1, is not one."""
    lines = out.splitlines()
    return (rc == 1 and any(l.startswith("tests: ") for l in lines) and any(l.startswith("LOST ") for l in lines)
            and not any(l.startswith("Traceback") for l in lines))


def main() -> int:
    base_ref, before = os.environ.get("BASE", ""), os.environ.get("BEFORE", "")
    base, stop = choose_base(base_ref, before)
    if stop:
        print(stop)
        return 1
    if base is None:
        print("test guard: no base to compare against (a new branch or a tag push)")
        return 0
    guard = Path(__file__).with_name("test-guard.py")
    done = subprocess.run([sys.executable, "-I", str(guard), base], capture_output=True, text=True)
    out = done.stdout + done.stderr
    print(out, end="" if out.endswith("\n") or not out else "\n")
    if done.returncode == 0:
        return 0
    if not finished_loss_report(done.returncode, out):
        print("test guard: the guard failed to run to completion")
        return 1
    waived = [p for p in cost_files(base) if reason_at_head(p)]
    if waived:
        print("test guard: the losses are waived by the reason recorded in: " + ", ".join(waived))
        return 0
    print("test guard: tests were lost and no cost file in this pull request records a test_loss_allowed reason")
    return 1


if __name__ == "__main__":
    sys.exit(main())
