"""`factory change validate`: the `spec` stage's command (feature-openspec.md section 4B.1; Q8, Q10, E4).

The engine copies the run's request.json into a deterministic task's folder before the command starts, as it does
for `factory triage`. The command reads the request's `change`, checks that openspec/changes/<id>/ is in the task's
worktree, then runs `openspec validate <id> --strict` there and writes its output to validate.log. Each check before
the CLI names its own fix, so the owner sees the factory's reason and not OpenSpec's.
"""

from __future__ import annotations

import os
import subprocess
from collections.abc import Callable
from pathlib import Path

from .errors import FactoryError
from .triage_cli import REQUEST_FILE, TASK_DIR_VAR, read_request

WORKTREE_VAR = "FACTORY_WORKTREE"
LOG_FILE = "validate.log"

Runner = Callable[[list[str], Path], tuple[int, str]]


def _run(args: list[str], cwd: Path) -> tuple[int, str]:
    """Run the OpenSpec CLI in the worktree and return its exit code and its stdout and stderr together."""
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def _env_path(var: str) -> Path:
    raw = os.environ.get(var)
    if not raw:
        raise FactoryError("config.invalid", f"{var} is not set",
                           hint="factory change validate runs as a task of the spec stage; the engine sets it")
    return Path(raw)


def run_validate(*, runner: Runner | None = None) -> int:
    """Validate the change the request names. Returns OpenSpec's exit code: 0 when the change is valid."""
    task, worktree = _env_path(TASK_DIR_VAR), _env_path(WORKTREE_VAR)
    request = read_request(task / REQUEST_FILE)
    if not request.change:
        raise FactoryError("change.not_named", "the request names no OpenSpec change",
                           hint="add change: <id> to the request's front matter, the folder name under openspec/changes/")
    if not (worktree / "openspec").is_dir():
        raise FactoryError("change.no_openspec", "this repo has no openspec/ folder",
                           hint="run openspec init --tools claude --scope project, commit it, and start the run again")
    folder = worktree / "openspec" / "changes" / request.change
    if not folder.is_dir():
        raise FactoryError("change.missing", f"openspec/changes/{request.change}/ is not in the base branch",
                           hint="merge the spec pull request that adds the change before the feature run starts")
    args = ["openspec", "validate", request.change, "--strict"]
    try:
        code, output = (runner or _run)(args, worktree)
    except FileNotFoundError as e:
        raise FactoryError("change.openspec_missing", "the openspec command is not on PATH",
                           hint="install the pinned OpenSpec version; factory doctor checks it") from e
    (task / LOG_FILE).write_text(output)
    return code


if __name__ == "__main__":
    raise SystemExit(run_validate())
