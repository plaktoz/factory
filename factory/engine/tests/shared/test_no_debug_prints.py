"""#356: a debug print was left on the stage-gate routing path of engine.py. The engine's modules write their facts to
events and the run record, never to stdout or stderr. Two things may print: the CLI modules, as their interface, and
an `if __name__ == "__main__":` block, which is a module's command-line entry point (schemagen's regenerate command).
"""
import ast
from pathlib import Path

import pytest

import factory_engine

ENGINE_DIR = Path(factory_engine.__file__).parent
PRINTING_MODULES = {"cli.py", "plugin_runner.py"}


def _is_main_guard(node: ast.AST) -> bool:
    """Exactly `if __name__ == "__main__":` (not `!=`, not another string, not another name)."""
    test = node.test if isinstance(node, ast.If) else None
    return (isinstance(test, ast.Compare) and isinstance(test.left, ast.Name) and test.left.id == "__name__"
            and len(test.ops) == 1 and isinstance(test.ops[0], ast.Eq)
            and len(test.comparators) == 1 and isinstance(test.comparators[0], ast.Constant)
            and test.comparators[0].value == "__main__")


def _is_print(func: ast.expr) -> bool:
    """`print(...)`, or `builtins.print(...)` through the module name (the usual way to reach it past a local name)."""
    if isinstance(func, ast.Name):
        return func.id == "print"
    return isinstance(func, ast.Attribute) and func.attr == "print" and isinstance(func.value, ast.Name) \
        and func.value.id == "builtins"


def _print_calls(path: Path) -> list[int]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    # Only the body of a top-level entry point is exempt. Its `else` runs on import and is not exempt, and a
    # main-style test inside a function is a debug branch.
    in_main = {id(n) for top in tree.body if _is_main_guard(top) for stmt in top.body for n in ast.walk(stmt)}
    return [n.lineno for n in ast.walk(tree)
            if id(n) not in in_main and isinstance(n, ast.Call) and _is_print(n.func)]


def test_no_engine_module_outside_the_cli_calls_print():
    offenders = {
        f"{p.relative_to(ENGINE_DIR)}:{line}"
        for p in sorted(ENGINE_DIR.rglob("*.py"))
        if p.name not in PRINTING_MODULES
        for line in _print_calls(p)
    }
    assert not offenders, f"debug print left in the engine: {sorted(offenders)}"


def test_the_check_sees_a_print_when_there_is_one(tmp_path):
    """The check must not pass by finding nothing: a planted print is reported with its line."""
    planted = tmp_path / "planted.py"
    planted.write_text("x = 1\nprint('GATE_FAIL', x)\n", encoding="utf-8")
    assert _print_calls(planted) == [2]


def test_a_print_inside_a_main_block_is_the_entry_point_and_is_allowed(tmp_path):
    entry = tmp_path / "entry.py"
    entry.write_text('if __name__ == "__main__":\n    print("regenerated")\n', encoding="utf-8")
    assert _print_calls(entry) == []


def test_a_print_in_a_function_beside_a_main_block_is_still_a_debug_print(tmp_path):
    mixed = tmp_path / "mixed.py"
    mixed.write_text('def route():\n    print("GATE_FAIL")\n\nif __name__ == "__main__":\n    print("ok")\n',
                     encoding="utf-8")
    assert _print_calls(mixed) == [2]


# The near misses: each one looks like an entry point and must still be reported.
@pytest.mark.parametrize("guard", [
    'if __name__ == "foo":',            # another string
    'if __name__ != "__main__":',       # negated
    'if __name__ in ("__main__",):',    # membership, not equality
    'if "__main__" == __name__ == "x":',  # chained comparison
    'if other == "__main__":',          # another name
])
def test_a_near_miss_of_the_main_guard_is_not_exempt(tmp_path, guard):
    f = tmp_path / "near.py"
    f.write_text(f'{guard}\n    print("debug")\n', encoding="utf-8")
    assert _print_calls(f) == [2]


def test_the_else_of_a_main_guard_runs_on_import_and_is_not_exempt(tmp_path):
    f = tmp_path / "else.py"
    f.write_text('if __name__ == "__main__":\n    pass\nelse:\n    print("import-time")\n', encoding="utf-8")
    assert _print_calls(f) == [4]


def test_a_print_reached_through_the_builtins_module_is_a_debug_print(tmp_path):
    """The #574 review: `builtins.print(...)` writes to stdout and a bare-name check missed it."""
    f = tmp_path / "qualified.py"
    f.write_text('import builtins\n\ndef route():\n    builtins.print("GATE_FAIL")\n', encoding="utf-8")
    assert _print_calls(f) == [4]


def test_an_attribute_named_print_on_another_object_is_not_a_debug_print(tmp_path):
    f = tmp_path / "other.py"
    f.write_text('def route(report):\n    report.print("ok")\n    logger.print("ok")\n', encoding="utf-8")
    assert _print_calls(f) == []


def test_a_main_guard_nested_in_a_function_is_not_exempt(tmp_path):
    f = tmp_path / "nested.py"
    f.write_text('def d():\n    if __name__ == "__main__":\n        print("hidden")\n', encoding="utf-8")
    assert _print_calls(f) == [3]
