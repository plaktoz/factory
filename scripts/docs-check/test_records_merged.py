"""records.py check 4 on a scratch repo. Run: python3 -m pytest scripts/docs-check/test_records_merged.py"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def test_a_pull_request_that_reached_main_through_a_batch_is_not_called_open(tmp_path):
    root = tmp_path / "repo"
    shutil.copytree(HERE.parents[1], root, ignore=shutil.ignore_patterns(".git", ".venv", "node_modules", ".scratch",
                                                                         "__pycache__", ".claude"))

    def git(*a):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=root, check=True,
                       capture_output=True)
    git("init", "-q", "-b", "main"); git("add", "."); git("commit", "-q", "-m", "base")
    git("checkout", "-q", "-b", "integration-2026-12-20"); git("checkout", "-q", "-b", "item", "main")
    git("commit", "-q", "--allow-empty", "-m", "item")
    git("checkout", "-q", "integration-2026-12-20")
    git("merge", "-q", "--no-ff", "-m", "Merge pull request #9001 from x/item", "item")
    git("checkout", "-q", "main")
    git("merge", "-q", "--no-ff", "-m", "Merge pull request #9002 from x/integration-2026-12-20", "integration-2026-12-20")
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    tasks = root / "docs" / "tasks.md"
    tasks.write_text(tasks.read_text() + "\n**Item.** PR #9001 is open and not merged.\n")
    r = subprocess.run([sys.executable, "-I", str(root / "scripts/docs-check/records.py"), str(root)],
                       capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "HOME": str(tmp_path)})
    assert "PR #9001 is called open or blocked but is merged on origin/main" in r.stdout, r.stdout[-800:]
