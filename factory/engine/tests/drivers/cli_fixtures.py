"""A seeded repo for the CLI tests: a git repo with an origin, a services file and a copy of the kit.

It is what `factory init` leaves behind, so `add`, `run` and the other commands work on it as they would in a repo.
"""

import shutil
from pathlib import Path

from repo_template import seeded_repo

KIT = Path(__file__).resolve().parents[3]  # factory/
_SKIP = {"engine", ".venv", "__pycache__", "tests"}  # top level of the kit only, as `factory init` leaves it


def _seed(src: Path) -> None:
    (src / "services").mkdir()
    (src / "services" / "api.py").write_text("x = 1\n")
    shutil.copytree(KIT, src / "factory", symlinks=True,
                    ignore=lambda d, names: _SKIP & set(names) if Path(d) == KIT else set())


def seed_repo(tmp_path: Path) -> Path:
    return seeded_repo(tmp_path, "cli-kit", _seed)
