"""Tracks in an approved tasks.md (feature-openspec.md Q20, Q49, section 5A; E8, the first half).

A track is a `## N. Title (runbook: <name>[, needs: <n>[ <m> ...]])` heading. Its lines are the `- [ ]` items under it.
`needs` names the numbers of earlier sections. A track's id is its runbook's name, so one runbook is one track.

This module only reads the plan and refuses a bad one. Building a task from a track's runbook is E9: the runbook
file format is not decided yet, so nothing here reads a runbook.
"""

from __future__ import annotations

import re
from pathlib import Path
from dataclasses import dataclass, field

from .errors import FactoryError

_HEADING = re.compile(r"^##\s+(?P<num>\d+)\.\s+(?P<title>.*?)\s*\((?P<attrs>[^()]*\brunbook\s*:[^()]*)\)\s*$")
_ATTR = re.compile(r"\s*(?P<key>runbook|needs)\s*:\s*(?P<value>[^,]*?)\s*(?:,|$)")
_PLAIN_NAME = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
_FENCE = re.compile(r"^\s*(```|~~~)")
_LINE = re.compile(r"^\s*-\s\[[ xX]\]\s")


@dataclass
class Track:
    id: str
    runbook: str
    number: int
    title: str
    needs: list[str] = field(default_factory=list)   # the ids of the tracks it waits for, not their section numbers
    lines: list[str] = field(default_factory=list)   # the `- [ ]` lines under its heading, as written


def _attrs(text: str, where: str) -> tuple[str, list[int]]:
    runbook, needs = None, []
    for m in _ATTR.finditer(text):
        if m["key"] == "runbook":
            runbook = m["value"].strip()
        else:
            try:
                needs = [int(n) for n in m["value"].split()]
            except ValueError as e:
                raise FactoryError("config.invalid", f"{where}: needs must be section numbers, got {m['value']!r}",
                                   hint="write needs: 1 or needs: 2 3") from e
    if not runbook or not _PLAIN_NAME.match(runbook):
        raise FactoryError("config.invalid", f"{where}: the runbook {runbook!r} is not a plain runbook name",
                           hint="use lowercase letters, digits, - . and _, as in (runbook: backend)")
    return runbook, needs


def parse_tracks(text: str) -> list[Track]:
    """The tracks of an approved tasks.md, in file order. Refuses a plan with no track (`plan.no_tracks`), a runbook
    named twice, a `needs` that is not an earlier section, and a track with no lines."""
    sections: list[tuple[int, str, str, list[int], list[str]]] = []
    fenced = False
    for raw in text.splitlines():
        if _FENCE.match(raw):
            fenced = not fenced
            continue
        if fenced:
            continue
        m = _HEADING.match(raw.rstrip())
        if m:
            where = f"tasks.md section {m['num']}"
            runbook, needs = _attrs(m["attrs"], where)
            sections.append((int(m["num"]), m["title"], runbook, needs, []))
        elif sections and _LINE.match(raw):
            sections[-1][4].append(raw.strip())
        elif raw.startswith("## "):
            sections.append((-1, raw[3:].strip(), "", [], []))   # a heading with no runbook ends the track above it
    sections = [s for s in sections if s[0] != -1 or s[2]]
    tracks_in = [s for s in sections if s[2]]
    if not tracks_in:
        raise FactoryError("plan.no_tracks", "the approved tasks.md names no track",
                           hint="add a section such as '## 1. Backend (runbook: backend)' with at least one task")
    by_number = {num: runbook for num, _, runbook, _, _ in tracks_in}
    seen: dict[str, int] = {}
    tracks: list[Track] = []
    for num, title, runbook, needs, lines in tracks_in:
        where = f"tasks.md section {num}"
        if runbook in seen:
            raise FactoryError("config.invalid", f"{where}: the runbook {runbook!r} is already section {seen[runbook]}",
                               hint="one runbook is one track, so name it in one section only")
        seen[runbook] = num
        for n in needs:
            if n not in by_number:
                raise FactoryError("config.invalid", f"{where}: needs {n}, but no track is section {n}",
                                   hint="needs names the number of another track's section")
            if n >= num:
                raise FactoryError("config.invalid", f"{where}: needs {n}, which is not an earlier section",
                                   hint="a track waits only for an earlier section, so the order cannot loop")
        if not lines:
            raise FactoryError("config.invalid", f"{where}: the {runbook} track has no '- [ ]' lines",
                               hint="a track with no task would build a task with no work")
        tracks.append(Track(id=runbook, runbook=runbook, number=num, title=title,
                            needs=[by_number[n] for n in needs], lines=lines))
    return tracks


_BOX = re.compile(r"^(?P<lead>\s*-\s)\[ \](?P<rest>\s.*)$")


def tick_track(text: str, track_id: str) -> str:
    """Tick every `- [ ]` line of one track in an approved tasks.md and change nothing else (E13, Q23). The engine does
    this once, when the track has passed its gate, so a worker never writes tasks.md and two parallel tracks never write
    one file. Ticking is idempotent. A line inside a code fence is never ticked, as `parse_tracks` never reads one.
    The track must exist: an unknown id is refused with the ids that do."""
    ids = [t.id for t in parse_tracks(text)]
    if track_id not in ids:
        raise FactoryError("config.invalid", f"tasks.md has no track {track_id!r}",
                           hint="the tracks are " + ", ".join(ids))
    out: list[str] = []
    fenced = False
    current: str | None = None
    for raw in text.splitlines(keepends=True):
        body = raw.rstrip("\r\n")
        if _FENCE.match(body):
            fenced = not fenced
            out.append(raw)
            continue
        if not fenced:
            m = _HEADING.match(body.rstrip())
            if m:
                current = _attrs(m["attrs"], f"tasks.md section {m['num']}")[0]
            elif body.startswith("## "):
                current = None
            elif current == track_id:
                box = _BOX.match(body)
                if box:
                    raw = box["lead"] + "[x]" + box["rest"] + raw[len(body):]
        out.append(raw)
    return "".join(out)


def tick_track_on_pass(plan: Path, track_id: str) -> None:
    """The engine's call (E13, Q23): when a track passes its gate, tick its lines in the approved tasks.md, in place. Only
    the engine calls this; a worker never writes tasks.md. Ticking is idempotent (see tick_track)."""
    text = plan.read_text(encoding="utf-8")
    plan.write_text(tick_track(text, track_id), encoding="utf-8")
