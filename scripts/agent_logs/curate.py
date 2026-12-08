"""Turn an exported session into the items a transcript shows, leaving out what the lists cut."""

import json
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from itertools import chain
from typing import Self

from scripts.agent_logs.export import (
    SHAPE,
    ExportError,
    Json,
    Session,
    ShapeError,
    get_items,
    get_map,
    get_str,
    model_name,
    need_str,
)

type Mapper = Callable[[str], str]
type Message = Json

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


def _describe(session: Session, error: ShapeError) -> ExportError:
    return ExportError(f"{session.id}: {SHAPE} ({error})")


def find_unknown_ids(listed: Iterable[str], sessions: Sequence[Session]) -> list[str]:
    """Return the listed ids that no session holds, as a message's or a tool call's."""
    known: set[str] = set()
    for session in sessions:
        try:
            for message in session.messages:
                known.add(get_str(message, "id"))
                known.update(
                    need_str(part, "id")
                    for part in get_items(message, "content")
                    if get_str(part, "type") == "tool"
                )
        except ShapeError as error:
            raise _describe(session, error) from error
    return sorted(set(listed) - known)


def _plain(value: object) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def _fields(value: object) -> tuple[tuple[str, str], ...]:
    if isinstance(value, Mapping):
        return tuple((str(key), _plain(item)) for key, item in value.items())
    return () if value in (None, "") else (("input", _plain(value)),)


def _content(item: Json) -> str:
    match get_str(item, "type"):
        case "text":
            return get_str(item, "text")
        case "file":
            return f"[file: {get_str(item, 'name') or get_str(item, 'mime') or 'unknown'}]"
        case _:
            return "[left out]"


def _output(state: Json) -> str:
    parts = [_content(item) for item in get_items(state, "content")]
    if get_str(state, "status") == "error":
        parts.insert(0, f"error: {get_str(get_map(state, 'error'), 'message')}")
    return "\n".join(parts)


def _call(part: Message, name: str, *, hidden: bool) -> Item:
    if hidden:
        return Left()
    state = get_map(part, "state")
    return Call(name, _fields(state.get("input")), _output(state))


def _answer(
    message: Message, *, top: bool, keep: frozenset[str], cut: frozenset[str]
) -> list[Item]:
    items: list[Item] = []
    for part in get_items(message, "content"):
        match get_str(part, "type"):
            case "text":
                if (body := get_str(part, "text")).strip():
                    hidden = top and get_str(message, "id") not in keep
                    items.append(Left() if hidden else Said(body))
            case "reasoning":
                pass
            case "tool":
                call_id, name = need_str(part, "id"), need_str(part, "name")
                asked = top and name == "question" and call_id not in keep
                items.append(_call(part, name, hidden=call_id in cut or asked))
            case _:
                items.append(Left())
    return items


def _switch_note(message: Message) -> str:
    if get_str(message, "type") == "agent-switched":
        return f"*Switched to the {get_str(message, 'agent', 'unknown')} agent.*"
    return f"*Switched to the model {model_name(message.get('model'))}.*"


def _plain_item(message: Message) -> Item:
    """Show a message that is no assistant's, or leave out one of a type the tool doesn't show."""
    match get_str(message, "type"):
        case "user":
            return Said(get_str(message, "text"), "User", quoted=True)
        case "synthetic":
            label = get_str(message, "description") or "Synthetic message"
            return Said(get_str(message, "text"), label)
        case "compaction" if get_str(message, "status") == "completed":
            return Said(get_str(message, "summary"), "Context compacted")
        case "agent-switched" | "model-switched":
            return Said(_switch_note(message))
        case _:
            return Left()


def _show(message: Message, *, top: bool, keep: frozenset[str], cut: frozenset[str]) -> list[Item]:
    kind = get_str(message, "type")
    if kind == "assistant":
        return _answer(message, top=top, keep=keep, cut=cut)
    if kind in ("idle", "system"):
        return []
    if top and kind in ("user", "compaction") and get_str(message, "id") not in keep:
        return [Left()]
    return [_plain_item(message)]


def curate(session: Session, keep: frozenset[str], cut: frozenset[str]) -> list[Item]:
    """List what a session's transcript shows, with `Left` where the lists leave something out."""
    top = session.parent_id is None
    items: list[Item] = []
    try:
        for message in session.messages:
            if get_str(message, "id") not in cut:
                items += _show(message, top=top, keep=keep, cut=cut)
            elif _show(message, top=False, keep=NO_IDS, cut=NO_IDS):
                items.append(Left())
    except ShapeError as error:
        raise _describe(session, error) from error
    return items
