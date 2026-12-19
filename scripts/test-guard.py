"""Check that a branch keeps every test and assertion its base had.

Run from the repo root: python3 -I scripts/test-guard.py [base]   (base defaults to the merge-base with origin/main,
so tests main gained after the branch point do not read as lost)
For each test file under factory/engine/tests and factory/launcher/tests, it reads the base's copy and the working
tree's copy with `ast`, and fails when a test function the base had is gone, or when a file has fewer `assert`
statements, `pytest.raises` blocks or `pytest.fail` calls than the base. A renamed test reads as a removed one, which
is on purpose: a rename breaks the `(test: ...)` evidence in the specs. Exits 1 on any loss and names each one.
"""
import ast
import subprocess
import sys
from pathlib import Path

ROOTS = ("factory/engine/tests", "factory/launcher/tests")
SKIP = "fixtures/bugfix-target"  # a target repo the tests copy; its own tests are fixture data


def _files(ref: str | None) -> dict[str, str]:
    out = {}
    if ref is None:
        for root in ROOTS:
            for p in Path(root).rglob("test_*.py"):
                if SKIP not in str(p):
                    out[str(p)] = p.read_text(encoding="utf-8")
        return out
    names = subprocess.run(["git", "ls-tree", "-r", "--name-only", ref, "--", *ROOTS], capture_output=True, text=True,
                           check=True).stdout.split()
    for n in names:
        if Path(n).name.startswith("test_") and n.endswith(".py") and SKIP not in n:
            out[n] = subprocess.run(["git", "show", f"{ref}:{n}"], capture_output=True, text=True, check=True).stdout
    return out


def _measure(src: str) -> tuple[set[str], int]:
    tree = ast.parse(src)
    tests = {f"{c.name}::{f.name}" if c else f.name
             for c, f in _functions(tree) if f.name.startswith("test_")}
    checks = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert):
            checks += 1
        elif isinstance(node, ast.Call):
            fn = node.func
            name = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", "")
            if name in ("raises", "fail"):
                checks += 1
    return tests, checks


def _functions(tree):
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield None, node
        elif isinstance(node, ast.ClassDef):
            for f in node.body:
                if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    yield node, f


def main() -> int:
    base = sys.argv[1] if len(sys.argv) > 1 else subprocess.run(
        ["git", "merge-base", "HEAD", "origin/main"], capture_output=True, text=True, check=True).stdout.strip()
    before, after = _files(base), _files(None)
    lost = []
    total_b = total_a = tests_b = tests_a = 0
    for name, src in sorted(before.items()):
        tb, cb = _measure(src)
        tests_b += len(tb)
        total_b += cb
        if name not in after:
            lost.append(f"{name}: the file is gone ({len(tb)} tests)")
            continue
        ta, ca = _measure(after[name])
        for t in sorted(tb - ta):
            lost.append(f"{name}::{t}: the test is gone")
        if ca < cb:
            lost.append(f"{name}: {cb} checks before, {ca} now")
    for src in after.values():
        ta, ca = _measure(src)
        tests_a += len(ta)
        total_a += ca
    print(f"tests: {tests_b} at {base}, {tests_a} now; checks: {total_b} at {base}, {total_a} now")
    for line in lost:
        print("LOST", line)
    return 1 if lost else 0


if __name__ == "__main__":
    sys.exit(main())
