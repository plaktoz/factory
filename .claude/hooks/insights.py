"""Capture the `★ Insight` blocks a session writes into a spool, for the daily run to judge (issue #458).

  python3 -I insights.py                               Claude Stop and SessionEnd hook (async): reads the hook's JSON
                                                       on stdin, spools new blocks from transcript_path
  python3 -I insights.py take <repo> <copy-to>         move the spool into the batch; copy the batch to <copy-to> and
                                                       print how many entries it holds
  python3 -I insights.py write <repo> <judge.json> <date>
                                                       write one docs/insights file per kept verdict of the judging
                                                       run (`claude -p --output-format json` output) into <repo>
  python3 -I insights.py back <repo> [--finished] [<outcome.tsv>]
                                                       put back every batch entry the run did not settle. The judge's
                                                       drops count as settled only with --finished: the run judged and
                                                       checked to the end (it may have had nothing to push)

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
            _append(folder / "spool.jsonl", [json.dumps(n) + "\n" for n in new])
            with seen_file.open("a") as f:
                f.writelines(n["hash"] + "\n" for n in new)
        positions[key] = start + end
        tmp = pos_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(positions))
        tmp.replace(pos_file)


def take(repo, copy_to):
    """Move the spool into the batch (kept in the spool folder, so a crashed run hands it back) and copy it out."""
    folder = spool_dir(repo)
    with Locked(folder):
        spool, batch = folder / "spool.jsonl", folder / "batch.jsonl"
        lines = spool.read_text().splitlines(keepends=True) if spool.exists() else []
        _append(batch, lines)
        spool.write_text("")
        text = batch.read_text()
    Path(copy_to).write_text(text)
    print(len(text.splitlines()))
    return 0


def _append(path: Path, lines: list[str]) -> None:
    """Append whole lines to a spool or batch file. A file that ends mid-line, because a hook was killed mid-append,
    gets a newline first, so the first appended line is not glued onto the torn one (fifteenth review)."""
    torn = path.exists() and path.stat().st_size > 0 and not path.read_bytes().endswith(b"\n")
    with path.open("a") as f:
        if torn:
            f.write("\n")
        f.writelines(lines)


def _entries(text):
    """The whole JSON objects in a spool or batch text. A line a killed hook left torn is not an entry, so it is skipped
    rather than failing every later run (fourteenth review)."""
    out = []
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if isinstance(e, dict) and "hash" in e:
            out.append(e)
    return out


def _judged(result):
    """The verdict list in the judging run's final text: the first JSON array of objects in it, fenced or not. None when
    the text holds no such array, so a run that answered in prose settles nothing."""
    dec = json.JSONDecoder()
    for m in re.finditer(r"\[", result):
        try:
            data, _ = dec.raw_decode(result, m.start())
        except ValueError:
            continue
        if isinstance(data, list) and all(isinstance(v, dict) for v in data):
            return [v for v in data if isinstance(v.get("hash"), str)]
    return None


def insight_text(v, date, run):
    """The file for one kept verdict. Code writes the front matter, so the model only judges and rewrites."""
    evidence = ", ".join(str(e).replace(",", " ").replace("]", ")") for e in v.get("evidence") or [])
    status = v.get("status") if v.get("status") in ("observed", "encoded") else "observed"
    front = [f"date: {date}", f"agent_run: {run}", f"evidence: [{evidence}]", f"status: {status}"]
    if status == "encoded":
        front.append(f"encoded_in: {v.get('encoded_in') or ''}")
    body = " ".join(str(v.get("body") or "").split())
    rule = " ".join(str(v.get("candidate_rule") or "").split())
    return "---\n" + "\n".join(front) + "\n---\n" + body + "\n" + (f"Candidate rule: {rule}\n" if rule else "")


def write(repo, judge_out, date):
    """Write one docs/insights/<date>-<slug>.md per kept verdict in <repo>, the verdicts to the spool folder, and print
    each file written. Only a verdict on an entry of the batch counts. A slug that is not kebab-case, or whose file
    exists, is refused there and then. Exits 1, writing nothing, when the run failed or gave no verdict list."""
    out = json.loads(Path(judge_out).read_text())
    judged = _judged(str(out.get("result") or "")) if isinstance(out, dict) and not out.get("is_error") else None
    if judged is None:
        print("insights: the judging run failed or gave no JSON list of verdicts", file=sys.stderr)
        return 1
    folder = spool_dir(repo)
    batch = folder / "batch.jsonl"
    hashes = {e["hash"] for e in _entries(batch.read_text())} if batch.exists() else set()
    run = out.get("session_id") or "unknown"
    verdicts, written = [], set()
    for v in judged:
        if v["hash"] not in hashes or any(x["hash"] == v["hash"] for x in verdicts):
            continue  # not an entry of this batch, or judged twice: the first verdict counts
        if not v.get("keep"):
            verdicts.append({"hash": v["hash"], "file": None, "reason": v.get("reason") or "dropped"})
            continue
        slug = str(v.get("slug") or "")
        rel = f"docs/insights/{date}-{slug}.md"
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", slug) or rel in written or (Path(repo) / rel).exists():
            verdicts.append({"hash": v["hash"], "file": rel, "error": "the slug is not kebab-case or the file exists"})
            continue
        (Path(repo) / "docs/insights").mkdir(parents=True, exist_ok=True)
        (Path(repo) / rel).write_text(insight_text(v, date, run), encoding="utf-8")
        written.add(rel)
        verdicts.append({"hash": v["hash"], "file": rel})
        print(rel)
    (folder / "verdicts.json").write_text(json.dumps(verdicts))
    return 0


def back(repo, outcome=None, finished=False):
    """Put every batch entry the run did not settle back in the spool, and clear the batch. A judge's drop verdict is
    settled only when `finished`: a run that failed, changed a file outside docs/insights/ or could not push hands the
    drops back with the rest (issue #522, decision insights-drop-settles-only-on-a-finished-run)."""
    folder = spool_dir(repo)
    with Locked(folder):
        batch, vfile = folder / "batch.jsonl", folder / "verdicts.json"
        entries = _entries(batch.read_text()) if batch.exists() else []
        judged = {v["hash"]: v for v in json.loads(vfile.read_text())} if vfile.exists() else {}
        results = {}
        if outcome and Path(outcome).exists():
            for line in Path(outcome).read_text().splitlines():
                if "\t" in line:
                    f, why = line.split("\t", 1)
                    results[f] = why
        keep = []
        for e in entries:
            v = judged.get(e["hash"])
            if v is not None and not v.get("file") and finished:
                continue  # dropped by the judge in a run that finished: settled
            if v is not None and v.get("error"):
                # A verdict the write refused, even when another verdict's file of the same name went out (sixteenth
                # review): it goes back with its reason.
                e = {**e, "refused": f"{Path(v['file']).name}: {v['error']}"}
                keep.append(e)
                continue
            if v is not None and results.get(v["file"]) == "ok":
                continue  # its file went out: settled
            if v is not None and v["file"] in results:
                e = {**e, "refused": f"{Path(v['file']).name}: {results[v['file']]}"}
            keep.append(e)
        _append(folder / "spool.jsonl", [json.dumps(e) + "\n" for e in keep])
        batch.unlink(missing_ok=True)
        vfile.unlink(missing_ok=True)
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
    if cmd[:1] == ["write"] and len(cmd) == 4:
        sys.exit(write(*cmd[1:]))
    if cmd[:1] == ["back"] and 2 <= len(cmd) <= 4 and cmd.count("--finished") <= 1:
        rest = [a for a in cmd[1:] if a != "--finished"]
        if len(rest) in (1, 2):
            sys.exit(back(*rest, finished="--finished" in cmd))
    if cmd:
        sys.exit("usage: insights.py | take <repo> <copy-to> | write <repo> <judge.json> <date> | back <repo> [--finished] [<outcome>]")
    sys.exit(hook())
