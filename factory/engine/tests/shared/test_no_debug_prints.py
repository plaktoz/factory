"""#356: a debug print was left on the stage-gate routing path of engine.py. The engine's modules write their facts to
events and the run record, never to stdout or stderr. Two things may print: the CLI modules, as their interface, and
an `if __name__ == "__main__":` block, which is a module's command-line entry point (schemagen's regenerate command).
"""
import ast
from pathlib import Path

import factory_engine

ENGINE_DIR = Path(factory_engine.__file__).parent
PRINTING_MODULES = {"cli.py", "plugin_runner.py"}


def _is_main_guard(node: ast.AST) -> bool:
    return (isinstance(node, ast.If) and isinstance(node.test, ast.Compare)
            and isinstance(node.test.left, ast.Name) and node.test.left.id == "__name__")


def _print_calls(path: Path) -> list[int]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    in_main = {id(n) for top in ast.walk(tree) if _is_main_guard(top) for n in ast.walk(top)}
    return [n.lineno for n in ast.walk(tree)
            if id(n) not in in_main
            and isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "print"]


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
