"""Run opencode and git, read an export's JSON with checked types, and follow it to subagents."""

import json
import os
import re
import subprocess
from collections import deque
from collections.abc import Callable, Iterable, Mapping
from contextlib import suppress
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

type Exporter = Callable[[str], str]

SESSION_ID = re.compile(r"ses_[A-Za-z0-9]+")
SHAPE = "the export is not shaped like a session"


class ExportError(Exception):
    """A session couldn't be exported, or what came back isn't an exported session."""


class ShapeError(Exception):
    """A value in an export is of another shape than opencode's: `{field} is not {kind}`."""

    def __init__(self, field: str, kind: str) -> None:
        super().__init__(f"{field} is not {kind}")
        self.field = field
        self.kind = kind

    def within(self, parent: str) -> "ShapeError":
        """Return the error for the same value, with its field named under `parent`."""
        return ShapeError(f"{parent}.{self.field}", self.kind)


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
    return default if mapping.get(key) is None else need_str(mapping, key)


def need_str(mapping: Json, key: str) -> str:
    """Read a text field that must be there."""
    if not isinstance(value := mapping.get(key), str):
        raise ShapeError(key, "text")
    return value


def get_map(mapping: Json, key: str, *, required: bool = False) -> Json:
    """Read an object field, empty when it is missing or null unless it is required."""
    if (value := mapping.get(key)) is None and not required:
        return {}
    if isinstance(value, Mapping):
        return value
    raise ShapeError(key, "an object")


def get_items(mapping: Json, key: str, *, required: bool = False) -> list[Json]:
    """Read a list-of-objects field, empty when it is missing or null unless it is required."""
    if (value := mapping.get(key)) is None and not required:
        return []
    if isinstance(value, list) and all(isinstance(item, Mapping) for item in value):
        return value
    raise ShapeError(key, "a list of objects")


def model_name(reference: object) -> str:
    """Name a model reference as `provider/id`, or `unknown` when it names nothing."""
    if not isinstance(reference, Mapping) or not reference.get("id"):
        return "unknown"
    return "/".join(str(part) for part in (reference.get("providerID"), reference["id"]) if part)


def _read_time(value: object) -> float:
    """Read a count of milliseconds that is a time of day, as the transcript will show it."""
    if isinstance(value, int | float) and not isinstance(value, bool):
        with suppress(OverflowError, ValueError, OSError):
            datetime.fromtimestamp(value / 1000, UTC)
            return float(value)
    raise ShapeError("time.created", "a time")


def _read_info(info: Json, messages: list[Json]) -> Session:
    """Read the session's own fields; the first answer fills the agent and model `info` lacks."""
    first = next((m for m in messages if m.get("type") == "assistant"), {})
    session_id = need_str(info, "id")
    created = _read_time(get_map(info, "time", required=True).get("created"))
    first_agent = first.get("agent")
    return Session(
        id=session_id,
        parent_id=get_str(info, "parentID") or None,
        title=get_str(info, "title"),
        created_ms=created,
        agent=get_str(info, "agent")
        or (first_agent if isinstance(first_agent, str) else "unknown"),
        model=model_name(info.get("model") or first.get("model")),
        messages=tuple(messages),
    )


def _read_session(data: object) -> Session:
    if not isinstance(data, Mapping):
        raise ShapeError("export", "an object")
    info = get_map(data, "info", required=True)
    messages = get_items(data, "messages", required=True)
    try:
        return _read_info(info, messages)
    except ShapeError as error:
        raise error.within("info") from error


def parse_session(text: str) -> Session:
    """Parse what `opencode session export` prints, or raise an ExportError saying why not."""
    try:
        data = json.loads(text)
    except (ValueError, RecursionError) as error:
        raise ExportError("the export is not valid JSON") from error
    try:
        return _read_session(data)
    except ShapeError as error:
        raise ExportError(f"{SHAPE} ({error})") from error


def _run[E: Exception](
    command: list[str], failure: type[E], cwd: Path | None = None
) -> subprocess.CompletedProcess[bytes]:
    """Run a command, turning a failure to start it into the `failure` error."""
    try:
        return subprocess.run(command, cwd=cwd, capture_output=True, check=False)
    except FileNotFoundError as error:
        raise failure(f"{command[0]} was not found") from error
    except OSError as error:
        raise failure(f"{command[0]} could not be run") from error


def run_opencode(session_id: str) -> str:
    """Return what `opencode session export` prints for a session, unsanitized."""
    done = _run(["opencode", "session", "export", session_id], ExportError)
    if done.returncode != 0:
        raise ExportError(f"opencode could not export {session_id}")
    try:
        return done.stdout.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ExportError(f"{session_id}: the export is not UTF-8") from error


def find_info_dir(cwd: Path) -> Path:
    """Return git's `info` folder, in the common folder, where the private lists live."""
    done = _run(["git", "rev-parse", "--git-common-dir"], GitError, cwd)
    if done.returncode != 0:
        raise GitError("this is not inside a git repository")
    return cwd / os.fsdecode(done.stdout.strip()) / "info"


def _load(session_id: str, exporter: Exporter) -> tuple[Session, str]:
    text = exporter(session_id)
    try:
        return parse_session(text), text
    except ExportError as error:
        raise ExportError(f"{session_id}: {error}") from error


def find_sessions(ids: Iterable[str], exporter: Exporter) -> list[Session]:
    """Return the given sessions and every subagent session below them, in start order."""
    loaded = [_load(session_id, exporter) for session_id in dict.fromkeys(ids)]
    found = {session.id: (session, text) for session, text in loaded}
    tried: dict[str, tuple[Session, str] | None] = dict(found)
    queue = deque(found.values())
    while queue:
        parent, text = queue.popleft()
        for candidate in dict.fromkeys(SESSION_ID.findall(text)):
            if candidate not in tried:
                tried[candidate] = None
                with suppress(ExportError):
                    tried[candidate] = _load(candidate, exporter)
            child = tried[candidate]
            if child and child[0].parent_id == parent.id and child[0].id not in found:
                found[child[0].id] = child
                queue.append(child)
    return sorted((session for session, _ in found.values()), key=lambda s: s.created_ms)
