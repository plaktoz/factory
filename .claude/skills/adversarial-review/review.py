"""Adversarial review: run reviewers on another model, and gate a turn's end on a reviewed diff.

  python3 -I review.py run "<intent>"   snapshot the branch's diff, run one reviewer per lens, print the folder
  python3 -I review.py gate             Claude Stop hook: block while the diff differs from the last reviewed one

The diff is everything on this branch since origin/main: commits, staged and unstaged edits, and untracked
files that git does not ignore. Its fingerprint is a hash of that diff. `run` writes the fingerprint after
the reviewers finish, so `gate` lets a turn end only on a diff some review has seen.

Reviewers run on Codex first (`codex exec`, read-only sandbox). A lens whose Codex run fails or writes
nothing runs again on `claude -p` with read-only tools, and meta.json records which CLI each lens used.
A failed lens leaves the stamp unwritten, so the gate keeps asking.
Environment: REVIEW_CODEX_ARGS (default "-p openai", the owner's gateway profile), REVIEW_TIMEOUT seconds (default 900).
"""
import hashlib, json, os, shlex, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LENSES = ("skeptic", "architect", "minimalist")
GUARD = "ADVERSARIAL_REVIEWER"  # set for reviewer processes, so a nested Claude's Stop hook never gates it


def git(cwd, *args, check=True):
    p = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and p.returncode:
        raise RuntimeError(p.stderr.strip())
    return p.stdout


UNSENT = (".env", ".pem", ".key", ".p12", "id_rsa", "id_ed25519", "credentials")  # untracked names never sent
MAX_UNTRACKED = 200_000  # bytes; a larger untracked file is reviewed by name only
SKIP = ":(exclude)docs/retro/"  # the cost file is written after the review, so it never counts as a change


def snapshot(cwd):
    """The branch's diff as one text (tracked changes, then each untracked file), and its line and file counts.

    Always taken from the repository root, so a Stop event from a subfolder sees the same diff as `run`."""
    cwd = git(cwd, "rev-parse", "--show-toplevel").strip()
    base = git(cwd, "merge-base", "HEAD", "origin/main").strip()  # no origin/main: raise, never review only edits
    tracked = git(cwd, "diff", "--binary", base, "--", ".", SKIP)
    stat = git(cwd, "diff", "--numstat", base, "--", ".", SKIP)
    lines = sum(int(a) + int(d) for a, d, *_ in (r.split("\t") for r in stat.splitlines()) if a != "-")
    files = len(stat.splitlines())
    parts = [tracked]
    for name in git(cwd, "ls-files", "-o", "--exclude-standard", "-z", "--", ".", SKIP).split("\0"):
        if not name:
            continue
        path = Path(cwd, name)
        if any(t in path.name for t in UNSENT) or not path.is_file() or path.stat().st_size > MAX_UNTRACKED:
            size = path.stat().st_size if path.is_file() else 0
            body = f"untracked {name}: not sent ({size} bytes; a secret-like name, not a file, or too large)\n"
        else:
            p = subprocess.run(["git", "diff", "--no-index", "--binary", "/dev/null", name],
                               cwd=cwd, capture_output=True, text=True)
            body = p.stdout if p.returncode in (0, 1) else f"untracked {name}: unreadable ({p.stderr.strip()})\n"
        parts.append(body)
        lines += body.count("\n")
        files += 1
    return "".join(parts), lines, files, base


def stamp_path(cwd):
    return Path(git(cwd, "rev-parse", "--absolute-git-dir").strip(), "adversarial-review-stamp")


def fingerprint(diff):
    return hashlib.sha256(diff.encode()).hexdigest()


def lenses_for(lines, files):
    if lines < 50 and files <= 2:
        return LENSES[:1]
    if lines <= 200 and files <= 5:
        return LENSES[:2]
    return LENSES


def prompt(lens, intent, folder, lines, files):
    lens_text = (HERE / "lenses" / f"{lens}.md").read_text()
    return (
        f"You are an adversarial reviewer with the {lens} lens. Find real problems; do not validate the work.\n\n"
        f"Intent of the change (judge whether the work achieves it, not whether it is the right intent):\n{intent}\n\n"
        f"{lens_text}\n"
        f"The change: {folder}/diff.patch ({lines} lines in {files} files), from the repository in the current "
        "directory. Read the files it touches, and AGENTS.md and docs/vision.md section 5 for this repo's rules "
        "and ranked principles. You may read anything in the repository; change nothing.\n\n"
        "Output: a numbered markdown list. Each finding: severity (high blocks the hand-off, medium should be "
        "fixed, low is worth noting), file:line, the concrete failure (input or state, then the wrong result), "
        "and the evidence you checked. Write 'No findings.' if you find none. Nothing else."
    )


def start(cli, lens, text, folder, cwd):
    out = folder / f"{lens}.md"
    env = {**os.environ, GUARD: "1"}
    log = open(folder / f"{lens}.{cli}.log", "w")
    if cli == "codex":
        extra = shlex.split(os.environ.get("REVIEW_CODEX_ARGS", "-p openai"))
        argv = ["codex", "exec", *extra, "-s", "read-only", "--skip-git-repo-check", "-C", cwd, "-o", str(out), text]
        stdout = log
    else:
        argv = ["claude", "-p", "--tools", "Read,Grep,Glob", "--permission-mode", "dontAsk",
                "--no-session-persistence", text]
        stdout = open(out, "w")
    try:
        proc = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=stdout, stderr=log)
    except OSError as e:  # CLI not installed: a failed lens, not a crash
        log.write(f"{e}\n")
        proc = None
    return proc, (log, stdout), out


def wait_all(runs):
    """Wait for {lens: (proc, sink, out)} and return {lens: True when it exited 0 and wrote a non-empty file}."""
    limit = float(os.environ.get("REVIEW_TIMEOUT", "900"))
    deadline = time.monotonic() + limit
    done = {}
    for lens, (proc, sinks, out) in runs.items():
        code = None
        if proc:
            try:
                code = proc.wait(timeout=max(1, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                proc.kill(); proc.wait()
                sinks[0].write(f"timed out after {limit:.0f}s\n")
        for s in set(sinks):
            s.close()
        done[lens] = code == 0 and out.exists() and out.read_text().strip() != ""
    return done


def run(intent):
    cwd = os.getcwd()
    try:
        diff, lines, files, base = snapshot(cwd)
    except RuntimeError as e:
        sys.exit(f"Cannot find the branch's base on origin/main ({e}). Run `git fetch origin` first.")
    if not diff:
        print("No change since origin/main: nothing to review.")
        return 0
    folder = Path(cwd, ".scratch", "adversarial-review", f"{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}")
    folder.mkdir(parents=True)
    (folder / "diff.patch").write_text(diff)
    lenses = lenses_for(lines, files)
    texts = {lens: prompt(lens, intent, folder, lines, files) for lens in lenses}
    used = dict.fromkeys(lenses, "codex")
    ok = wait_all({lens: start("codex", lens, texts[lens], folder, cwd) for lens in lenses})
    retry = [lens for lens in lenses if not ok[lens]]
    if retry:
        used.update(dict.fromkeys(retry, "claude"))
        ok.update(wait_all({lens: start("claude", lens, texts[lens], folder, cwd) for lens in retry}))
    meta = {"intent": intent, "base": base, "lines": lines, "files": files,
            "reviewers": {lens: {"cli": used[lens], "ok": ok[lens]} for lens in lenses}}
    (folder / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    if all(ok.values()):
        stamp, tmp = stamp_path(cwd), stamp_path(cwd).with_suffix(".tmp")
        tmp.write_text(fingerprint(diff) + "\n")
        tmp.replace(stamp)
    print(folder)
    for lens in lenses:
        print(f"  {lens}: {used[lens]} {'ok' if ok[lens] else 'FAILED (no output)'}")
    return 0 if all(ok.values()) else 1


def gate():
    """Stop hook. Reads the hook's JSON on stdin, prints a block decision or nothing."""
    try:
        event = json.load(sys.stdin)
    except ValueError:
        event = {}
    if os.environ.get(GUARD) or os.environ.get("FACTORY_TASK_DIR"):
        return 0  # a reviewer, or a factory worker inside a run: the engine's own gates review its work
    cwd = event.get("cwd") or os.getcwd()
    if subprocess.run(["git", "rev-parse", "--git-dir"], cwd=cwd, capture_output=True).returncode:
        return 0  # not a git repo: nothing to gate
    try:
        diff, *_ = snapshot(cwd)
        stamp = stamp_path(cwd)
    except RuntimeError:
        print(json.dumps({"systemMessage": "Adversarial review gate: no origin/main to diff against, so nothing was checked."}))
        return 0
    if not diff or (stamp.exists() and stamp.read_text().strip() == fingerprint(diff)):
        return 0
    if event.get("stop_hook_active"):
        print(json.dumps({"systemMessage": "Adversarial review: this turn ended on a diff no review has seen."}))
        return 0
    print(json.dumps({"decision": "block", "reason": (
        "This branch has changes no adversarial review has seen. Run the adversarial-review skill "
        "(.claude/skills/adversarial-review/SKILL.md) before handing control back. If the turn only answered "
        "a question and the diff is someone else's unfinished work, say so in one line and stop.")}))
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "run" and len(sys.argv) == 3:
        sys.exit(run(sys.argv[2]))
    if cmd == "gate":
        sys.exit(gate())
    sys.exit(__doc__)
