"""Run opencode and git for the tool: export sessions, follow them to their subagents."""

import json
import re
import subprocess
from collections import deque
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

type Exporter = Callable[[str], str]

SESSION_ID = re.compile(r"ses_[A-Za-z0-9]+")


class ExportError(Exception):
    """A session couldn't be exported, or what came back isn't an exported session."""


@dataclass(frozen=True, slots=True)
class Session:
    """One exported session: who it is, when it started and its messages, as exported."""

    id: str
    parent_id: str | None
    title: str
    created_ms: float
    agent: str
    model: str
    messages: tuple[dict[str, Any], ...]


def model_name(reference: object) -> str:
    """Name a model reference as `provider/id`, or `unknown` when it names nothing."""
    if not isinstance(reference, dict) or not reference.get("id"):
        return "unknown"
    return "/".join(filter(None, (reference.get("providerID"), reference["id"])))


def parse_session(text: str) -> Session:
    """Parse what `opencode session export` prints; the first answer fills what `info` lacks."""
    try:
        data = json.loads(text)
        info, messages = data["info"], data["messages"]
        first: dict[str, Any] = next(
            (message for message in messages if message.get("type") == "assistant"), {}
        )
        return Session(
            id=info["id"],
            parent_id=info.get("parentID"),
            title=str(info.get("title") or ""),
            created_ms=float(info["time"]["created"]),
            agent=str(info.get("agent") or first.get("agent") or "unknown"),
            model=model_name(info.get("model") or first.get("model")),
            messages=tuple(messages),
        )
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise ExportError("what opencode exported is not a session") from error


def run_opencode(session_id: str) -> str:
    """Return what `opencode session export` prints for a session, unsanitized."""
    done = subprocess.run(
        ["opencode", "session", "export", session_id],
        capture_output=True,
        encoding="utf-8",
        check=False,
    )
    if done.returncode != 0:
        raise ExportError(f"opencode could not export {session_id}")
    return done.stdout


def find_info_dir(cwd: Path) -> Path:
    """Return git's `info` folder, in the common folder, where the private lists live."""
    done = subprocess.run(
        ["git", "rev-parse", "--git-common-dir"],
        cwd=cwd,
        capture_output=True,
        encoding="utf-8",
        check=False,
    )
    if done.returncode != 0:
        raise ExportError("this is not inside a git repository")
    return cwd / done.stdout.strip() / "info"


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
    for session_id in ids:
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
