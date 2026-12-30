"""Triage (module 4): choose a request's type and workflow by rules, and gate on the result.

The rules never return `llm`. When they cannot decide, the result has no type, and the `classify` task (an LLM
skill, module 8's gate) fills triage.json with `type_source: llm`.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .config import Config
from .errors import FactoryError
from .types import GateContext, GateResult, GateSpec, Request

# Built-in request types and the workflow each one selects (module 5 ships these workflows).
TYPE_WORKFLOW: dict[str, str] = {
    "bug": "bug-fix",
    "feature": "feature",
    "new-app": "new-app",
    "chore": "chore",
    "research": "research",
}

# The one-shot feature workflow (feature-openspec.md Q19, Q28, section 10A item 11). A feature request that names no
# runbook uses it instead of `feature`: the type stays `feature`, and only the workflow differs.
ONE_SHOT_WORKFLOW = "feature-oneshot"


def workflow_for(rtype: str, request: Request) -> str:
    """The workflow a request of this type runs. A feature request with an empty `runbooks` list is one-shot."""
    if rtype == "feature" and not request.runbooks:
        return ONE_SHOT_WORKFLOW
    return TYPE_WORKFLOW[rtype]


# The label that asks a feature run for the owner's architecture choice before anything builds (module 5, row
# 2026-12-23-feature-runs-may-stop-for-architecture, #476). It is read from the request the run was created with.
ARCHITECTURE_LABEL = "architecture"


def asks_architecture(request: Request) -> bool:
    """Whether the request carries the `architecture` label, matched as the type labels are (strip, lower case)."""
    return ARCHITECTURE_LABEL in {lab.strip().lower() for lab in request.source.labels}


CLASSIFY_CONFIDENCE = 0.8  # the classify skill's threshold: below it the engine asks a person


def trusted_classify_answer(path: Path, request: Request, loads: Callable[[str], bool]) -> dict | None:
    """The classify task's answer as the engine records it, or None when the engine does not act on it (#509; fourth
    and fifth round reviews).

    The model's only judgement is the type: the engine derives the workflow with `workflow_for` and writes
    `type_source: llm`, whatever the model put in either. It refuses a file that fails triage.schema.json (which also
    bounds the confidence to 0..1 and refuses NaN), a type that is not a request type or whose workflow does not load,
    and a confidence below CLASSIFY_CONFIDENCE."""
    from .validate import validate
    try:
        answer = json.loads(path.read_text(), parse_constant=lambda name: None)  # NaN and Infinity read as null
    except (OSError, ValueError):
        return None
    if not isinstance(answer, dict) or not isinstance(answer.get("type"), str) or answer["type"] not in TYPE_WORKFLOW:
        return None  # checked before the lookup: an unhashable type would raise, and the run would never reach a person
    # Only the two fields the model judges are kept. A key it adds is not an error to a person, so it is dropped.
    doc = {"schema_version": 1, "type": answer["type"], "workflow": workflow_for(answer["type"], request),
           "confidence": answer.get("confidence"), "type_source": "llm"}
    try:
        validate(doc, "triage", file=str(path))
    except FactoryError:
        return None
    if doc["confidence"] < CLASSIFY_CONFIDENCE or not loads(doc["workflow"]):
        return None
    return doc


def type_for_workflow(workflow: str) -> str | None:
    """The request type a workflow id belongs to, or None. Both feature workflows belong to `feature`."""
    if workflow == ONE_SHOT_WORKFLOW:
        return "feature"
    return next((t for t, wid in TYPE_WORKFLOW.items() if wid == workflow), None)

KEYWORDS: dict[str, tuple[str, ...]] = {
    "bug": ("bug", "fix", "fails", "failing", "crash", "broken", "regression", "error", "exception"),
    "chore": ("chore", "bump", "upgrade", "cleanup", "dependency", "rename"),
    "feature": ("feature", "add", "support", "implement", "enable"),
    "research": ("research", "investigate", "compare", "evaluate", "spike"),
    "new-app": ("scaffold", "bootstrap", "from scratch", "new app"),
}

RULE_CONFIDENCE = 1.0
KEYWORD_CONFIDENCE = 0.9  # one type matched and no other; anything less decisive falls to the LLM


@dataclass
class TriageResult:
    """The fields of triage.schema.json (schema_version is added when the file is written)."""

    type: str | None
    workflow: str | None
    confidence: float
    type_source: str  # explicit | label | front_matter | keyword | llm


def _result(type_: str, confidence: float, source: str, request: Request) -> TriageResult:
    return TriageResult(type_, workflow_for(type_, request), confidence, source)


def triage_rules(request: Request, cfg: Config) -> TriageResult:
    """Order: explicit type, then a type label, then front matter, then keywords. The first rule that decides wins."""
    if request.type and request.type_source == "explicit":
        return _result(request.type, RULE_CONFIDENCE, "explicit", request)
    labelled = sorted({lab.strip().lower() for lab in request.source.labels} & set(TYPE_WORKFLOW))
    if len(labelled) == 1:
        return _result(labelled[0], RULE_CONFIDENCE, "label", request)
    if request.type and request.type_source == "front_matter":
        return _result(request.type, RULE_CONFIDENCE, "front_matter", request)
    return _keywords(request)


def _keywords(request: Request) -> TriageResult:
    text = f"{request.title}\n{request.source.body}".lower()
    matched = [t for t, words in KEYWORDS.items()
               if any(re.search(rf"\b{re.escape(w)}\b", text) for w in words)]
    if len(matched) == 1:
        return _result(matched[0], KEYWORD_CONFIDENCE, "keyword", request)
    # Nothing matched, or several types matched: no decision. The classify task decides.
    return TriageResult(None, None, 0.0, "keyword")


def triage_candidates(request: Request, loads: Callable[[str], bool]) -> list[tuple[str, str, str]]:
    """The workflows a triage stop offers: (workflow id, name, reason), best match first, only workflows that load.

    `loads` says whether a workflow id loads (the driver passes a wrapper over module 5's `load_workflow`; module 4
    does not import module 5). A type whose workflow does not load is left out, so the human is never offered a
    choice that would fail with `config.invalid` after they pick it. A type whose keywords match the request ranks
    first. The packet takes two to four options, so the list holds at most four; fewer than two means the caller
    cannot build a triage stop and must block the run with the reason.
    """
    text = f"{request.title}\n{request.source.body}".lower()
    ranked = []
    for rtype in TYPE_WORKFLOW:
        wid = workflow_for(rtype, request)
        if not loads(wid):
            continue
        hits = [w for w in KEYWORDS.get(rtype, ()) if re.search(rf"\b{re.escape(w)}\b", text)]
        reason = f"The request mentions {', '.join(hits)}." if hits else f"A {rtype} request runs the {wid} workflow."
        ranked.append((-len(hits), wid, wid.replace("-", " ").capitalize(), reason))
    ranked.sort(key=lambda r: (r[0], r[1]))
    return [(wid, name, reason) for _, wid, name, reason in ranked[:4]]


def check_type_resolved(spec: GateSpec, ctx: GateContext) -> GateResult:
    """Passes when triage.json names a type and a workflow (used by the `_triage` stage, module 8)."""
    doc: dict | None = None
    if ctx.artifact is not None and ctx.artifact.is_file():
        try:
            doc = json.loads(ctx.artifact.read_text())
        except (OSError, json.JSONDecodeError):
            doc = None
    ok = bool(doc and doc.get("type") and doc.get("workflow"))
    return GateResult(passed=ok, gate="type-resolved", code="ok" if ok else "gate.type_unresolved",
                      output_tail="" if ok else "triage.json has no type or workflow",
                      details={"type": (doc or {}).get("type"), "workflow": (doc or {}).get("workflow")})
