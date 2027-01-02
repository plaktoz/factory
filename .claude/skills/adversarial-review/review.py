"""Adversarial review: run reviewers on another model, and gate a turn's end on a reviewed diff.

  python3 -I review.py run "<intent>"   snapshot the branch's diff, run one reviewer per lens, print the folder
  python3 -I review.py gate             Claude Stop hook: block while the diff differs from the last reviewed one

The diff is everything on this branch since origin/main: commits, staged and unstaged edits, and untracked
files that git does not ignore. Its fingerprint is a hash of that diff. `run` writes the fingerprint after
the reviewers finish, so `gate` lets a turn end only on a diff some review has seen.

Reviewers run on Codex first (`codex exec`, read-only sandbox). A lens whose Codex run fails or writes
nothing runs again on `claude -p` with read-only tools, and meta.json records which CLI each lens used.
A failed lens leaves the stamp unwritten, so the gate keeps asking. A Claude lens killed at the time limit keeps
what it wrote in <lens>.md under a PARTIAL line, and meta.json marks it timed_out.
Environment: REVIEW_CODEX_ARGS (default "-p openai", the owner's gateway profile), REVIEW_TIMEOUT seconds
(default: grows with the diff's size, see time_limit).
"""
import hashlib, json, os, shlex, signal, subprocess, sys, time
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


def time_limit(diff):
    """Seconds each batch of lenses may run (Codex, then the Claude fallback, each get it). One skeptic took about
    33 minutes on a 144 KB diff (issue #398), about 14 s per KB; 20 s per KB gives that case 1.5x headroom. The floor
    is the old fixed limit. The ceiling caps a batch at an hour; a Claude lens cut there keeps its partial output."""
    if os.environ.get("REVIEW_TIMEOUT"):
        return float(os.environ["REVIEW_TIMEOUT"])
    return min(3600.0, max(900.0, 20 * len(diff.encode()) / 1024))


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
    stream = None
    if cli == "codex":
        extra = shlex.split(os.environ.get("REVIEW_CODEX_ARGS", "-p openai"))
        # A reviewer runs unattended: exec rejects approval requests, so the policy is set to never. It comes after *extra
        # because the last -c wins (checked with codex doctor), so REVIEW_CODEX_ARGS cannot turn it back on. The sandbox stays read-only.
        argv = ["codex", "exec", *extra, "-c", 'approval_policy="never"', "-s", "read-only", "--skip-git-repo-check",
                "-C", cwd, "-o", str(out), text]
        stdout = log
    else:
        # Text output arrives only when claude exits, so a kill would leave nothing; stream-json flushes each message.
        stream = folder / f"{lens}.claude.jsonl"
        argv = ["claude", "-p", "--output-format", "stream-json", "--verbose", "--tools", "Read,Grep,Glob",
                "--permission-mode", "dontAsk", "--no-session-persistence",
                text + "\nWrite each finding once, in its own message, as soon as you have checked it. Do not repeat them in a "
                "closing list."]
        stdout = open(stream, "w")
    try:
        # Its own session, so a timeout kills the lens and every tool process it started (killpg in wait_all).
        proc = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=stdout, stderr=log,
                                start_new_session=True)
    except OSError as e:  # CLI not installed: a failed lens, not a crash
        log.write(f"{e}\n")
        proc = None
    return proc, (log, stdout), out, stream


def claude_review(stream):
    """The review in claude's stream-json: its final result, or every text it wrote before it was killed."""
    texts, result = [], None
    for line in stream.read_text().splitlines():
        try:
            event = json.loads(line)
        except ValueError:  # a kill can cut the last line
            continue
        if event.get("type") == "assistant":
            texts += [b.get("text", "") for b in event.get("message", {}).get("content", []) if b.get("type") == "text"]
        elif event.get("type") == "result" and isinstance(event.get("result"), str):
            result = event["result"]
    if result is None:
        return "\n\n".join(texts)
    # The findings are the streamed messages (the prompt asks for each once); the result is added unless it repeats one.
    kept = [t for t in texts if t.strip()]
    return "\n\n".join(kept + ([result] if result.strip() and result.strip() not in (k.strip() for k in kept) else []))


def kill_group(proc):
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def wait_all(runs, limit):
    """Wait for {lens: start(...)} and return {lens: (ok, timed_out)}. ok: it exited 0 and wrote a non-empty file.

    Each lens runs in its own session, so Ctrl-C does not reach it; on any exit from here (an interrupt included),
    every lens group still running is killed."""
    try:
        return _wait_all(runs, limit)
    finally:
        for proc, *_ in runs.values():
            if proc and proc.poll() is None:
                kill_group(proc)


def _wait_all(runs, limit):
    deadline = time.monotonic() + limit
    done = {}
    for lens, (proc, sinks, out, stream) in runs.items():
        code, timed_out = None, False
        if proc:
            try:
                code = proc.wait(timeout=max(1, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                kill_group(proc)
                proc.wait()
                timed_out = True
                sinks[0].write(f"timed out after {limit:.0f}s\n")
        for s in set(sinks):
            s.close()
        if stream:
            head = f"PARTIAL: this lens timed out after {limit:.0f}s; the review below is incomplete.\n\n"
            out.write_text((head if timed_out else "") + claude_review(stream))
        done[lens] = (code == 0 and out.exists() and out.read_text().strip() != "", timed_out)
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
    limit = time_limit(diff)
    result = wait_all({lens: start("codex", lens, texts[lens], folder, cwd) for lens in lenses}, limit)
    retry = [lens for lens in lenses if not result[lens][0]]
    if retry:
        used.update(dict.fromkeys(retry, "claude"))
        result.update(wait_all({lens: start("claude", lens, texts[lens], folder, cwd) for lens in retry}, limit))
    ok = {lens: result[lens][0] for lens in lenses}
    meta = {"intent": intent, "base": base, "lines": lines, "files": files, "time_limit": limit,
            "reviewers": {lens: {"cli": used[lens], "ok": ok[lens], "timed_out": result[lens][1]} for lens in lenses}}
    (folder / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    if all(ok.values()):
        stamp, tmp = stamp_path(cwd), stamp_path(cwd).with_suffix(".tmp")
        tmp.write_text(fingerprint(diff) + "\n")
        tmp.replace(stamp)
    print(folder)
    for lens in lenses:
        state = "ok" if ok[lens] else "TIMED OUT (partial)" if result[lens][1] else "FAILED (no output)"
        print(f"  {lens}: {used[lens]} {state}")
    # #359: Codex failed for two weeks, every lens ran on Claude, and only meta.json said so. The cross-model check is
    # the point of this review, so say plainly when it did not happen. The folder stays the first line of output.
    for lens in lenses:
        if used[lens] == "claude":
            print(f"WARNING: {lens} ran on Claude, not a different model: see {lens}.codex.log for why Codex failed. "
                  "Say so in the verdict.")
    return 0 if all(ok.values()) else 1


def _is_catch_up(cwd):
    """True when HEAD is a merge commit whose parents are an origin/integration-* tip and origin/main, its tree is their
    clean merge, and nothing is uncommitted (as snapshot sees it): a catch-up adds no work to review. A catch-up that
    resolves a conflict is reviewed. Any git failure: not a catch-up."""
    try:
        cwd = git(cwd, "rev-parse", "--show-toplevel").strip()
        if git(cwd, "diff", "HEAD", "--", ".", SKIP) or git(cwd, "ls-files", "-o", "--exclude-standard", "--", ".", SKIP):
            return False
        head = git(cwd, "rev-parse", "HEAD^{tree}").strip()
        parents = git(cwd, "rev-list", "--parents", "-n", "1", "HEAD").split()[1:]
        main = git(cwd, "rev-parse", "origin/main").strip()
        refs = git(cwd, "for-each-ref", "--format=%(refname) %(objectname)", "refs/remotes/origin/integration-*")
    except RuntimeError:
        return False
    for ref, tip in (line.split() for line in refs.splitlines()):
        if parents != [tip, main]:  # HEAD is the merge of origin/main into this batch's tip, and nothing else
            continue
        try:  # exits 1 on a conflict, which git() raises: a hand-resolved catch-up is work, and is reviewed
            if git(cwd, "merge-tree", "--write-tree", "origin/main", ref).strip() == head:
                return True
        except RuntimeError:
            continue
    return False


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
    # At most one block per chain of stops (docs/decisions.md `stop-hooks-block-once-per-chain`). A stop with
    # stop_hook_active false starts a chain: the gate's record of its last block is cleared before anything else.
    session = hashlib.sha256(str(event.get("session_id") or "").encode()).hexdigest()[:16]
    blocked = stamp_path(cwd).with_name(f"adversarial-review-blocked-{session}")  # a chain is one session's
    chained = bool(event.get("stop_hook_active"))
    if not chained:
        try:
            blocked.unlink(missing_ok=True)
        except OSError:
            pass
    try:
        diff, *_ = snapshot(cwd)
        stamp = stamp_path(cwd)
    except RuntimeError:
        print(json.dumps({"systemMessage": "Adversarial review gate: no origin/main to diff against, so nothing was checked."}))
        return 0
    if not diff or (stamp.exists() and stamp.read_text().strip() == fingerprint(diff)) or _is_catch_up(cwd):
        return 0
    if chained and blocked.exists():
        print(json.dumps({"systemMessage": "Adversarial review: this turn ended on a diff no review has seen."}))
        return 0
    try:
        blocked.write_text("blocked\n")
    except OSError:
        if chained:  # no record can be kept, so block only a chain's first stop: never an endless loop
            print(json.dumps({"systemMessage": "Adversarial review: this turn ended on a diff no review has seen "
                                               "(the gate could not write its record in the git folder)."}))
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
