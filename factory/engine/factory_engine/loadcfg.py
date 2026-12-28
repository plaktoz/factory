"""load_config(repo, env) and resolve_harness (module 3, module 9).

Machine file: ~/.factory/config.yaml (or $FACTORY_HOME/config.yaml). Repo file: .factory/config/factory.yaml.
Config(machine, repo) is the one configuration type (section 18). With repo=None, .repo is None.
"""

from __future__ import annotations

import os
import stat
import warnings
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .adapters.worker.base import HarnessConfig
from .config import Config
from .errors import FactoryError
from .interpolate import is_reference, resolve
from .repo_rules import check_cleanup_check, refuse_literal_env
from .types import McpServer
from .validate import validate
from .yamlio import load_yaml

MACHINE_DEFAULTS: dict[str, Any] = {"max_workers": 6}
REPO_DEFAULTS: dict[str, Any] = {"concurrency": 4, "infra_wait_hours": 6, "serialize_overlapping_runs": False}


def factory_home(env: Mapping[str, str] = os.environ) -> Path:
    return Path(env.get("FACTORY_HOME") or Path.home() / ".factory")


def _read(path: Path) -> dict:
    if not path.is_file():
        return {}
    doc = load_yaml(path.read_text(), file=str(path))
    if doc is None:
        return {}
    if not isinstance(doc, dict):
        raise FactoryError("config.invalid", f"{path}: the top level must be a mapping", hint="write key: value pairs")
    return doc


def load_config(repo: Path | None, *, env: Mapping[str, str] = os.environ) -> Config:
    home = factory_home(env)
    machine_file = home / "config.yaml"
    machine = {**MACHINE_DEFAULTS, **_read(machine_file)}
    # The machine file has no JSON Schema in module 3's list, so it is read but not schema-checked here.
    # Its keys are checked where they are used (harnesses in resolve_harness; the rest in their modules).
    _warn_literal_env_readable_by_others(machine_file, machine)
    if env.get("FACTORY_WORKTREE_ROOT"):
        machine["worktree_root"] = env["FACTORY_WORKTREE_ROOT"]
    if repo is None:
        return Config(machine=machine, repo=None)

    repo_file = repo / ".factory" / "config" / "factory.yaml"
    raw = _read(repo_file)
    if repo_file.is_file():
        validate(raw, "factory-config", file=str(repo_file))
        refuse_literal_env(_flatten_env(raw), file=str(repo_file))
    check_cleanup_check(raw.get("cleanup_check"), file=str(repo_file))
    _check_merge_policy(repo / ".factory" / "config" / "merge-policy.yaml")
    rep = {**REPO_DEFAULTS, **raw}
    return Config(machine=machine, repo=rep)


def _check_merge_policy(path: Path) -> None:
    """merge-policy.yaml is checked against its schema at load, so a bad file fails here and not at first delivery."""
    if path.is_file():
        validate(load_yaml(path.read_text(), file=str(path)), "merge-policy", file=str(path))


def _flatten_env(doc: dict) -> dict[str, str]:
    out: dict[str, str] = {}
    for harness in (doc.get("harnesses") or {}).values() if isinstance(doc.get("harnesses"), dict) else []:
        out.update({k: str(v) for k, v in (harness.get("env") or {}).items()})
    return out


def _warn_literal_env_readable_by_others(path: Path, machine: dict) -> None:
    """A literal value under harnesses.<name>.env is allowed in the machine file, but the engine warns when another
    user can read that file (module 3, module 9). Checked on the file's real mode; a missing file is not read."""
    literal = any(not is_reference(str(v)) for h in (machine.get("harnesses") or {}).values()
                  if isinstance(h, dict) for v in (h.get("env") or {}).values())
    if literal and path.is_file() and path.stat().st_mode & (stat.S_IRGRP | stat.S_IROTH):
        warnings.warn(f"{path} holds a literal value under env and is readable by other users; "
                      f"run chmod 600 {path}, or move the value to ${{NAME}} with the secret in {path.parent / 'env'}",
                      UserWarning, stacklevel=3)


# The only `harnesses.claude.args` a machine file may set (#488, module 9 Isolation). Each is named in `claude --help`
# for Claude Code 2.1.x and none can widen a worker. A deny list cannot be complete (aliases such as --allowed-tools,
# file variants such as --append-system-prompt-file, session flags such as --resume and -c), so anything else is refused.
CLAUDE_ARG_FLAGS = ("--verbose",)                    # takes no value
CLAUDE_ARG_OPTIONS = ("--fallback-model", "--effort", "--betas", "--max-budget-usd", "--debug-file",
                      "--output-format")             # exactly one value each; the adapter drops --output-format


def claude_args(args: object) -> list[str]:
    """`harnesses.claude.args`, checked against the allow list. A flag takes no value. An option takes exactly one, as
    `--option value` or `--option=value`, that is not empty and does not start with `-`. Anything else, short flags
    included, raises config.invalid naming the arg, the key and the allowed set."""
    allowed = ", ".join(CLAUDE_ARG_FLAGS) + ", and with one value " + ", ".join(CLAUDE_ARG_OPTIONS)
    hint = "remove it from harnesses.claude.args in ~/.factory/config.yaml; the adapter sets every isolation flag itself"
    if args is None:
        return []
    if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
        raise FactoryError("config.invalid", f"harnesses.claude.args must be a list of strings; the allowed args are "
                           f"{allowed}", hint=hint)

    def refuse(arg: str, why: str) -> FactoryError:
        return FactoryError("config.invalid", f"harnesses.claude.args: {arg!r} {why}; the allowed args are {allowed}",
                            hint=hint)

    def good(value: str | None) -> bool:
        return bool(value) and not value.startswith("-")

    i = 0
    while i < len(args):
        name, eq, value = args[i].partition("=")
        if name in CLAUDE_ARG_FLAGS and not eq:
            i += 1
        elif name in CLAUDE_ARG_OPTIONS and eq:
            if not good(value):
                raise refuse(args[i], "needs one value that does not start with -")
            i += 1
        elif name in CLAUDE_ARG_OPTIONS:
            if not good(args[i + 1] if i + 1 < len(args) else None):
                raise refuse(args[i], "needs one value that does not start with -")
            i += 2
        else:
            raise refuse(args[i], "is not allowed")
    return list(args)


def resolve_harness(cfg: Config, harness: str, *, env: Mapping[str, str] = os.environ, stage_model: str | None = None,
                    task_model: str | None = None) -> HarnessConfig:
    """command, model (None when no model is set), args and the minimal env with ${...} resolved now.

    Model precedence (module 9): task, then stage routing, then harness default, then None. A model that stays
    None sends no --model flag; the harness then reads ANTHROPIC_MODEL from the environment (module 9)."""
    harnesses = cfg.machine.get("harnesses") or {}
    if harness not in harnesses:
        raise FactoryError("config.invalid", f"harness {harness!r} is not in the machine file",
                           hint=f"add harnesses.{harness} to ~/.factory/config.yaml")
    if harness not in ("claude", "codex"):
        raise FactoryError("config.invalid", f"harness {harness!r}: the accepted harnesses are claude and codex",
                           hint="set harness: claude or harness: codex")
    h = harnesses[harness]
    raw_env = h.get("env") or {}
    resolved_env = {k: resolve(str(v), env, where=f"harnesses.{harness}.env.{k}") for k, v in raw_env.items()}
    model = task_model or stage_model or h.get("model")
    model = resolve(model, env, where="model") if model else None
    if model == "":
        model = None
    args = claude_args(h.get("args")) if harness == "claude" else list(h.get("args") or [])
    return HarnessConfig(command=h.get("command", harness), model=model, args=args, env=resolved_env)


def mcp_servers(cfg: Config, stage: str) -> list[McpServer]:
    """The MCP servers a stage's skill tasks get (module 9, MCP servers): the names in the repo file's
    `mcp.stages.<stage>`, else `mcp.default`, each defined by `mcp_servers.<name>` in the machine file. A `${...}` in a
    header or env value is left as written: the adapter resolves it when the attempt starts, so no key is in the request."""
    allowed = (cfg.repo or {}).get("mcp") or {}
    names = (allowed.get("stages") or {}).get(stage, allowed.get("default") or [])
    defined = cfg.machine.get("mcp_servers") or {}
    out = []
    for name in names:
        s = defined.get(name)
        if not isinstance(s, dict) or not (s.get("url") or s.get("command")):
            why = "is not in the machine file" if s is None else "has neither url nor command"
            raise FactoryError("config.invalid", f"stage {stage}: MCP server {name!r} {why}",
                               hint=f"define mcp_servers.{name} with a url or a command in ~/.factory/config.yaml, "
                                    f"or remove {name} from mcp in .factory/config/factory.yaml")
        command = [str(s["command"]), *map(str, s.get("args") or [])] if s.get("command") else None
        out.append(McpServer(name, s.get("url"), command, {k: str(v) for k, v in (s.get("headers") or {}).items()},
                             {k: str(v) for k, v in (s.get("env") or {}).items()}))
    return out
