"""A runbook: a named task template for one role of a feature's track (feature-openspec.md Q17, Q21, Q34, Q35; owner
decisions 2026-12-03). Looked up as a workflow is: the repo's .factory/config/runbooks/<name>.yaml wins over the kit's
factory/runbooks/<name>.yaml. A runbook names a role and no language; the language comes from the track's files."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import skills
from .config import Config
from .errors import FactoryError
from .types import GateSpec
from .workflow import _parse_gate
from .yamlio import load_yaml

DESCRIPTION_MAX = 200
NAME = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
KEYS = {"description", "extends", "skill", "scope", "deny", "gate", "review", "test",
        "timeout_minutes", "model", "helpers", "retries"}


@dataclass
class Runbook:
    name: str
    description: str
    skill: str | None = None
    scope: list[str] = field(default_factory=list)
    deny: list[str] = field(default_factory=list)
    gate: list[GateSpec] = field(default_factory=list)
    review: list[str] = field(default_factory=list)
    test: dict | None = None
    timeout_minutes: int | None = None
    model: str | None = None
    helpers: dict | None = None
    retries: int | None = None
    extends: str | None = None


def _find(repo: Path, name: str) -> Path | None:
    for root in (repo / ".factory" / "config" / "runbooks", skills.KIT / "runbooks"):
        p = root / f"{name}.yaml"
        if p.is_file():
            return p
    return None


def _read(path: Path) -> dict:
    doc = load_yaml(path.read_text(encoding="utf-8"), file=str(path))
    if not isinstance(doc, dict):
        raise FactoryError("config.invalid", f"{path}: a runbook is key: value pairs",
                           hint="write description:, skill:, scope: and the other fields as key: value lines")
    unknown = sorted(set(doc) - KEYS)
    if unknown:
        raise FactoryError("config.invalid", f"{path}: unknown key {unknown[0]!r}",
                           hint="the runbook keys are " + ", ".join(sorted(KEYS)))
    return doc


def _check_description(doc: dict, where: str) -> str:
    text = doc.get("description")
    if not isinstance(text, str) or not text.strip():
        raise FactoryError("config.invalid", f"{where}: a runbook needs a description",
                           hint="write one sentence about the work this runbook covers, under 200 characters")
    if len(text) > DESCRIPTION_MAX:
        raise FactoryError("config.invalid", f"{where}: description is {len(text)} characters, over {DESCRIPTION_MAX}",
                           hint="shorten it to one sentence")
    return text.strip()


def _merged(base: dict, own: dict) -> dict:
    """extends: a field the file writes replaces that field of the base; a field it leaves out comes from the base.
    A list is replaced whole, never added to (owner decision 2026-12-03, D1)."""
    return {**base, **{k: v for k, v in own.items() if k != "extends"}}


def load_runbook(repo: Path, cfg: Config, name: str) -> Runbook:
    """Load one runbook, its `extends` base (one level deep), and check each review skill resolves."""
    if not NAME.fullmatch(name):
        raise FactoryError("config.invalid", f"runbook name {name!r} must be lower-case letters, digits, - . and _")
    path = _find(repo, name)
    if path is None:
        raise FactoryError("config.invalid", f"no runbook named {name!r}",
                           hint=f"add .factory/config/runbooks/{name}.yaml")
    own = _read(path)
    base_name = own.get("extends")
    if base_name is not None:
        base_path = _find(repo, base_name)
        if base_path is None:
            raise FactoryError("config.invalid", f"{path}: extends {base_name!r}, which is not a runbook",
                               hint="name an existing runbook in .factory/config/runbooks/ or factory/runbooks/")
        base = _read(base_path)
        if base.get("extends") is not None:
            raise FactoryError("config.invalid", f"{path}: extends {base_name!r}, which itself extends another",
                               hint="extends is one level deep: copy the base's fields into this file instead")
        doc = _merged(base, own)
    else:
        doc = own
    where = str(path)
    description = _check_description(doc, where)
    gates = [_parse_gate(g) for g in doc.get("gate", [])]
    review = list(doc.get("review", []) or [])
    for skill in review:
        skills.resolve_skill(skill, repo, cfg)
    return Runbook(
        name=name, description=description, skill=doc.get("skill"),
        scope=list(doc.get("scope", []) or []), deny=list(doc.get("deny", []) or []),
        gate=gates, review=review, test=doc.get("test"),
        timeout_minutes=doc.get("timeout_minutes"), model=doc.get("model"),
        helpers=doc.get("helpers"), retries=doc.get("retries"), extends=base_name)
