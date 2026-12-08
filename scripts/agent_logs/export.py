"""Run opencode and git for the tool: export sessions, follow them to their subagents."""

import json
import os
import re
import subprocess
from collections import deque
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

type Exporter = Callable[[str], str]

SESSION_ID = re.compile(r"ses_[A-Za-z0-9]+")
SHAPE = "the export is not shaped like a session"


class ExportError(Exception):
    """A session couldn't be exported, or what came back isn't an exported session."""


class ShapeError(Exception):
    """A value in an export is of another shape than opencode's; the message names the field."""


class GitError(Exception):
    """Git can't be run, or the working folder is not in a repository."""


type Json = Mapping[str, object]


@dataclass(frozen=True, slots=True)
class Session:
    """One exported session: who it is, when it started and its messages, as exported."""

    id: str
    parent_id: str | None
    title: str
    created_ms: float
    agent: str
    model: str
    messages: tuple[Json, ...]


def get_str(mapping: Json, key: str, default: str = "") -> str:
    """Read a text field, or `default` when it is missing or null; refuse any other type."""
    value = mapping.get(key)
    if value is None:
        return default
    if isinstance(value, str):
        return value
    raise ShapeError(f"{key} is not text")


def need_str(mapping: Json, key: str) -> str:
    """Read a text field that must be there."""
    if not isinstance(value := mapping.get(key), str):
        raise ShapeError(f"{key} is not text")
    return value


def get_map(mapping: Json, key: str) -> Json:
    """Read an object field, empty when it is missing or null."""
    value = mapping.get(key)
    if value is None:
        return {}
    if isinstance(value, Mapping):
        return value
    raise ShapeError(f"{key} is not an object")


def get_items(mapping: Json, key: str) -> list[Json]:
    """Read a list-of-objects field, empty when it is missing or null."""
    value = mapping.get(key)
    if value is None:
        return []
    if isinstance(value, list) and all(isinstance(item, Mapping) for item in value):
        return value
    raise ShapeError(f"{key} is not a list of objects")


def model_name(reference: object) -> str:
    """Name a model reference as `provider/id`, or `unknown` when it names nothing."""
    if not isinstance(reference, Mapping) or not reference.get("id"):
        return "unknown"
    return "/".join(str(part) for part in (reference.get("providerID"), reference["id"]) if part)


def parse_session(text: str) -> Session:
    """Parse what `opencode session export` prints; the first answer fills what `info` lacks."""
    try:
        data = json.loads(text)
    except (ValueError, RecursionError) as error:
        raise ExportError("the export is not valid JSON") from error
    try:
        info, messages = data["info"], data["messages"]
        session_id, parent_id = info["id"], info.get("parentID")
        if not (isinstance(session_id, str) and isinstance(parent_id, str | None)):
            raise TypeError(SHAPE)
        if not (isinstance(messages, list) and all(isinstance(m, dict) for m in messages)):
            raise TypeError(SHAPE)
        first: Json = next((m for m in messages if m.get("type") == "assistant"), {})
        return Session(
            id=session_id,
            parent_id=parent_id,
            title=str(info.get("title") or ""),
            created_ms=float(info["time"]["created"]),
            agent=str(info.get("agent") or first.get("agent") or "unknown"),
            model=model_name(info.get("model") or first.get("model")),
            messages=tuple(messages),
        )
    except (KeyError, TypeError, AttributeError, ValueError) as error:
        raise ExportError(SHAPE) from error


def run_opencode(session_id: str) -> str:
    """Return what `opencode session export` prints for a session, unsanitized."""
    try:
        done = subprocess.run(
            ["opencode", "session", "export", session_id], capture_output=True, check=False
        )
    except FileNotFoundError as error:
        raise ExportError("opencode was not found") from error
    except OSError as error:
        raise ExportError("opencode could not be run") from error
    if done.returncode != 0:
        raise ExportError(f"opencode could not export {session_id}")
    try:
        return done.stdout.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ExportError(f"{session_id}: the export is not UTF-8") from error


def find_info_dir(cwd: Path) -> Path:
    """Return git's `info` folder, in the common folder, where the private lists live."""
    try:
        done = subprocess.run(
            ["git", "rev-parse", "--git-common-dir"], cwd=cwd, capture_output=True, check=False
        )
    except FileNotFoundError as error:
        raise GitError("git was not found") from error
    except OSError as error:
        raise GitError("git could not be run") from error
    if done.returncode != 0:
        raise GitError("this is not inside a git repository")
    return cwd / os.fsdecode(done.stdout.strip()) / "info"


def _load(session_id: str, exporter: Exporter) -> tuple[Session, str]:
    text = exporter(session_id)
    try:
        return parse_session(text), text
    except ExportError as error:
        raise ExportError(f"{session_id}: {error}") from error


def _try_load(session_id: str, exporter: Exporter) -> tuple[Session, str] | None:
    try:
        return _load(session_id, exporter)
    except ExportError:
        return None


def find_sessions(ids: Iterable[str], exporter: Exporter) -> list[Session]:
    """Return the given sessions and every subagent session below them, in start order."""
    found: dict[str, tuple[Session, str]] = {}
    for session_id in dict.fromkeys(ids):
        session, text = _load(session_id, exporter)
        found[session.id] = (session, text)
    tried: dict[str, tuple[Session, str] | None] = dict(found)
    queue = deque(found.values())
    while queue:
        parent, text = queue.popleft()
        for candidate in dict.fromkeys(SESSION_ID.findall(text)):
            if candidate not in tried:
                tried[candidate] = _try_load(candidate, exporter)
            child = tried[candidate]
            if child and child[0].parent_id == parent.id and child[0].id not in found:
                found[child[0].id] = child
                queue.append(child)
    return sorted((session for session, _ in found.values()), key=lambda s: s.created_ms)
