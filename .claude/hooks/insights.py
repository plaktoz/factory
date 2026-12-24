"""Capture the `★ Insight` blocks a session writes into a spool, for the daily run to judge (issue #458).

  python3 -I insights.py                                    Claude Stop and SessionEnd hook (async): reads the hook's
                                                            JSON on stdin, spools new blocks from transcript_path
  python3 -I insights.py take <repo> <batch>                move the spool into <batch>; print how many entries
  python3 -I insights.py back <repo> <batch> [<verdicts> <outcome>]
                                                            put back every batch entry the run did not settle

The spool sits in the common git folder (`git rev-parse --git-common-dir`)/factory-insights, so `git worktree remove`
does not lose it: `spool.jsonl` (one entry per block), `seen` (the hash of every block ever spooled, so a block is
spooled once), `positions.json` (how far each transcript was read) and `log` (errors). The hook never fails or blocks
a session: any error is written to `log` and it exits 0. It reads only assistant text, needs no model, and skips
reviewer, factory worker and judging-run sessions.

`back` settles an entry whose verdict drops it (`"file": null`) or whose file the outcome file marks `ok`. An entry
whose file the outcome marks with a reason goes back with `"refused": "<file>: <reason>"`. Any other entry goes back
as it was, so a failed run loses nothing.
"""
import fcntl, hashlib, json, os, re, subprocess, sys, time
from pathlib import Path

SKIP_ENV = ("ADVERSARIAL_REVIEWER", "FACTORY_TASK_DIR", "INSIGHTS_JUDGE")
RULE = re.compile(r"^`?\s*─{5,}\s*`?$")


def spool_dir(cwd):
    p = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=cwd,
                       capture_output=True, text=True, timeout=10)
    if p.returncode or not p.stdout.strip():
        return None
    return Path(p.stdout.strip(), "factory-insights")


def blocks(text):
    """The body of each whole `★ Insight` block in one assistant text. A block with no closing rule is left out."""
    found, body = [], None
    for line in text.split("\n"):
        if "★ Insight" in line:
            body = []  # a new opening line drops a block that was never closed
        elif body is not None and RULE.match(line.strip()):
            if "\n".join(body).strip():
                found.append("\n".join(body).strip())
            body = None
        elif body is not None:
            body.append(line)
    return found


def digest(text):
    return hashlib.sha256(" ".join(text.lower().split()).encode()).hexdigest()[:32]


class Locked:
    """The spool's lock, so a Stop and a SessionEnd hook, or a hook and the daily run, never write at once."""
    def __init__(self, folder):
        folder.mkdir(parents=True, exist_ok=True)
        self.f = open(folder / "lock", "w")

    def __enter__(self):
        fcntl.flock(self.f, fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc):
        fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()


def capture(event, folder):
    transcript = Path(event["transcript_path"])
    key = hashlib.sha256(str(transcript).encode()).hexdigest()[:32]
    with Locked(folder):
        pos_file, seen_file = folder / "positions.json", folder / "seen"
        positions = json.loads(pos_file.read_text()) if pos_file.exists() else {}
        start = positions.get(key, 0)
        with transcript.open("rb") as f:
            if start > os.fstat(f.fileno()).st_size:
                start = 0  # the transcript was rewritten: read it again; `seen` keeps it from spooling twice
            f.seek(start)
            data = f.read()
        end = data.rfind(b"\n") + 1  # a half-written last line waits for the next sweep
        seen = set(seen_file.read_text().split()) if seen_file.exists() else set()
        new = []
        for line in data[:end].decode("utf-8", "replace").splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if not isinstance(e, dict) or e.get("type") != "assistant":
                continue
            content = (e.get("message") or {}).get("content")
            for b in content if isinstance(content, list) else []:
                if not isinstance(b, dict) or b.get("type") != "text":
                    continue
                for text in blocks(b.get("text") or ""):
                    h = digest(text)
                    if h not in seen:
                        seen.add(h)
                        new.append({"hash": h, "session_id": event.get("session_id") or e.get("sessionId"),
                                    "branch": e.get("gitBranch"), "timestamp": e.get("timestamp"), "text": text})
        if new:
            with (folder / "spool.jsonl").open("a") as f:
                f.writelines(json.dumps(n) + "\n" for n in new)
            with seen_file.open("a") as f:
                f.writelines(n["hash"] + "\n" for n in new)
        positions[key] = start + end
        tmp = pos_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(positions))
        tmp.replace(pos_file)


def take(repo, batch):
    folder = spool_dir(repo)
    with Locked(folder):
        spool = folder / "spool.jsonl"
        lines = spool.read_text().splitlines(keepends=True) if spool.exists() else []
        with Path(batch).open("a") as f:
            f.writelines(lines)
        spool.write_text("")
    print(len(Path(batch).read_text().splitlines()))
    return 0


def back(repo, batch, verdicts=None, outcome=None):
    batch = Path(batch)
    if not batch.exists():
        return 0
    entries = [json.loads(l) for l in batch.read_text().splitlines() if l.strip()]
    judged = {}
    if verdicts and Path(verdicts).exists():
        judged = {v["hash"]: v for v in json.loads(Path(verdicts).read_text()) if isinstance(v, dict) and "hash" in v}
    results = {}
    if outcome and Path(outcome).exists():
        for line in Path(outcome).read_text().splitlines():
            if "\t" in line:
                f, why = line.split("\t", 1)
                results[f] = why
    keep = []
    for e in entries:
        v = judged.get(e["hash"])
        if v is not None and not v.get("file"):
            continue  # dropped by the judge: settled
        if v is not None and results.get(v["file"]) == "ok":
            continue  # its file went out: settled
        if v is not None and v["file"] in results:
            e = {**e, "refused": f"{v['file']}: {results[v['file']]}"}
        keep.append(e)
    folder = spool_dir(repo)
    with Locked(folder):
        with (folder / "spool.jsonl").open("a") as f:
            f.writelines(json.dumps(e) + "\n" for e in keep)
        batch.unlink()
    return 0


def hook():
    if any(os.environ.get(v) for v in SKIP_ENV):
        return 0  # a reviewer, a factory worker or the judging run: not a session whose insights are captured
    folder = None
    try:
        event = json.load(sys.stdin)
        if not isinstance(event, dict) or not event.get("transcript_path"):
            return 0
        folder = spool_dir(event.get("cwd") or os.getcwd())
        if folder is None:
            return 0  # not a git repo: nowhere to keep a spool
        capture(event, folder)
    except Exception as e:  # noqa: BLE001 - a capture hook never fails a session
        if folder is not None:
            try:
                folder.mkdir(parents=True, exist_ok=True)
                with (folder / "log").open("a") as f:
                    f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {type(e).__name__}: {e}\n")
            except OSError:
                pass
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1:]
    if cmd[:1] == ["take"] and len(cmd) == 3:
        sys.exit(take(cmd[1], cmd[2]))
    if cmd[:1] == ["back"] and len(cmd) in (3, 5):
        sys.exit(back(*cmd[1:]))
    if cmd:
        sys.exit("usage: insights.py | insights.py take <repo> <batch> | insights.py back <repo> <batch> [<verdicts> <outcome>]")
    sys.exit(hook())
