"""Turn an exported session into the items a transcript shows, leaving out what the lists cut."""

import json
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace
from itertools import chain
from pathlib import Path
from typing import Any, Self

from scripts.agent_logs.export import Session, model_name

type Mapper = Callable[[str], str]
type Message = dict[str, Any]

NO_IDS: frozenset[str] = frozenset()


@dataclass(frozen=True, slots=True)
class Said:
    """Prose under an optional bold label: a message, a report, a summary or a switch."""

    text: str
    label: str = ""
    quoted: bool = False

    def map_text(self, mapper: Mapper) -> Self:
        """Return the item with every string passed through `mapper`."""
        return replace(self, text=mapper(self.text), label=mapper(self.label))


@dataclass(frozen=True, slots=True)
class Call:
    """A tool call with its input as key and value strings, and its output as one string."""

    tool: str
    fields: tuple[tuple[str, str], ...]
    output: str

    def texts(self) -> tuple[str, ...]:
        """Return every string the call shows."""
        return (self.tool, *chain.from_iterable(self.fields), self.output)

    def map_text(self, mapper: Mapper) -> Self:
        """Return the call with every string passed through `mapper`."""
        fields = tuple((mapper(key), mapper(value)) for key, value in self.fields)
        return replace(self, tool=mapper(self.tool), fields=fields, output=mapper(self.output))


@dataclass(frozen=True, slots=True)
class Left:
    """Something curation or scrubbing left out."""

    def map_text(self, _mapper: Mapper) -> Self:
        """Return the item itself: it has no text."""
        return self


type Item = Said | Call | Left


class ListError(Exception):
    """A list is missing or can't be read; the message names it, not its folder."""


def read_list(path: Path) -> list[str]:
    """Read a list's lines; raise ListError for a file that is missing or can't be read."""
    try:
        return path.read_text("utf-8").splitlines()
    except FileNotFoundError as error:
        raise ListError(
            f"there is no {path.name} in git's info folder: create it, empty if it holds nothing"
        ) from error
    except (OSError, UnicodeDecodeError) as error:
        raise ListError(f"cannot read {path.name} ({type(error).__name__})") from error


def read_ids(path: Path) -> frozenset[str]:
    """Read a keep or cut list: one id per line, a `#` starting a note to the line's end."""
    return frozenset(filter(None, (line.partition("#")[0].strip() for line in read_list(path))))


def find_unknown_ids(listed: Iterable[str], sessions: Sequence[Session]) -> list[str]:
    """Return the listed ids that no session holds, as a message's or a tool call's."""
    known = {message.get("id") for session in sessions for message in session.messages}
    known.update(
        part["id"]
        for session in sessions
        for message in session.messages
        for part in message.get("content", ())
        if part.get("type") == "tool"
    )
    return sorted(set(listed) - known)


def _plain(value: object) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def _fields(value: object) -> tuple[tuple[str, str], ...]:
    if isinstance(value, dict):
        return tuple((str(key), _plain(item)) for key, item in value.items())
    return () if value in (None, "") else (("input", _plain(value)),)


def _content(item: dict[str, Any]) -> str:
    if item.get("type") == "text":
        return str(item["text"])
    return f"[file: {item.get('name') or item.get('mime')}]"


def _output(state: dict[str, Any]) -> str:
    parts = [_content(item) for item in state.get("content", ())]
    if error := state.get("error"):
        parts.insert(0, f"error: {error.get('message', '')}")
    return "\n".join(parts)


def _call(part: Message, *, hidden: bool) -> Item:
    if hidden:
        return Left()
    state = part.get("state", {})
    return Call(part["name"], _fields(state.get("input")), _output(state))


def _answer(
    message: Message, *, top: bool, keep: frozenset[str], cut: frozenset[str]
) -> list[Item]:
    items: list[Item] = []
    for part in message.get("content", ()):
        match part.get("type"):
            case "text" if part.get("text", "").strip():
                items.append(Left() if top and message["id"] not in keep else Said(part["text"]))
            case "text" | "reasoning":
                pass
            case "tool":
                call_id = part["id"]
                asked = top and part["name"] == "question" and call_id not in keep
                items.append(_call(part, hidden=call_id in cut or asked))
            case _:
                items.append(Left())
    return items


def _switch_note(message: Message) -> str:
    if message["type"] == "agent-switched":
        return f"*Switched to the {message['agent']} agent.*"
    return f"*Switched to the model {model_name(message['model'])}.*"


def _plain_item(message: Message) -> Item:
    """Show a message that is no assistant's, or leave out one of a type the tool doesn't show."""
    match message.get("type"):
        case "user":
            return Said(message["text"], "User", quoted=True)
        case "synthetic":
            return Said(message["text"], message.get("description") or "Synthetic message")
        case "compaction" if message.get("status") == "completed":
            return Said(message["summary"], "Context compacted")
        case "agent-switched" | "model-switched":
            return Said(_switch_note(message))
        case _:
            return Left()


def _show(message: Message, *, top: bool, keep: frozenset[str], cut: frozenset[str]) -> list[Item]:
    kind = message.get("type")
    if kind == "assistant":
        return _answer(message, top=top, keep=keep, cut=cut)
    if kind in ("idle", "system"):
        return []
    if top and kind in ("user", "compaction") and message.get("id") not in keep:
        return [Left()]
    return [_plain_item(message)]


def curate(session: Session, keep: frozenset[str], cut: frozenset[str]) -> list[Item]:
    """List what a session's transcript shows, with `Left` where the lists leave something out."""
    top = session.parent_id is None
    items: list[Item] = []
    for message in session.messages:
        if message.get("id") not in cut:
            items += _show(message, top=top, keep=keep, cut=cut)
        elif _show(message, top=False, keep=NO_IDS, cut=NO_IDS):
            items.append(Left())
    return items
