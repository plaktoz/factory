"""The `test guard` step of docs-checks.yml: run scripts/test-guard.py against the right base and decide whether a loss
is waived. Run from the repo root: BASE=<base_ref> BEFORE=<event.before> python3 -I scripts/test-guard-ci.py

It is a script, not shell in the workflow, because the #574 reviews found five bugs in the shell version, most of them
filename handling (word splitting, a newline in a name). Here git's NUL-separated list is read as it is.

Base: a pull request (BASE set) is judged against the merge base with its own base branch, so an item merged into an
integration batch with a waived loss does not count against the next item. A push (BASE empty) is judged against
github.event.before, because its checkout makes origin/main the pushed commit and the guard's default would compare the
tree with itself. An all-zero BEFORE (a new branch, a tag) has nothing to compare. Anything else fails closed.

Waiver: a loss passes only when the guard finished (exit 1, a `tests:` line, a `LOST` line, no Traceback) and a file
`docs/retro/<name>.json` that this pull request adds or changes has a non-empty `test_loss_allowed`. A push has no pull
request to carry a reason, so a loss on a push always fails. Exit 0 passes, 1 fails.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ZEROS = "0" * 40
COST_FILE = re.compile(r"docs/retro/[^/\n]+\.json")  # matched whole; a name with a newline or another folder never fits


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
        return before, None
    return None, f"test guard: the push event gave no usable before commit ({before!r}); failing closed"


def cost_files(base: str) -> list[str]:
    """The cost files this change adds or modifies, read NUL-separated so no name is ever split or re-joined."""
    raw = git("diff", "-z", "--name-only", "--diff-filter=AM", base, "HEAD", "--", "docs/retro")
    names = [n.decode("utf-8", "surrogateescape") for n in raw.split(b"\0") if n]
    return [n for n in names if COST_FILE.fullmatch(n)]


def reason(path: str) -> str:
    try:
        recorded = json.loads(Path(path).read_text(encoding="utf-8")).get("test_loss_allowed")
    except (OSError, ValueError, AttributeError):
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
    if not base_ref:
        print("test guard: a push lost tests or assertions; only a pull request can carry a reason")
        return 1
    waived = [p for p in cost_files(base) if reason(p)]
    if waived:
        print("test guard: the losses are waived by the reason recorded in: " + ", ".join(waived))
        return 0
    print("test guard: tests were lost and no cost file in this pull request records a test_loss_allowed reason")
    return 1


if __name__ == "__main__":
    sys.exit(main())
