"""Render scrubbed items as a Markdown transcript, and the sessions as an index."""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from scripts.agent_logs.curate import Call, Item, Left, Said

INPUT_LINES = 20
OUTPUT_LINES = 30
LEFT_OUT = "*[left out]*"
NO_PARENT = "none"
CONTROL_PICTURES = str.maketrans(
    {code: chr(0x2400 + code) for code in range(0x20) if chr(code) not in "\t\n"} | {0x7F: "\u2421"}
)


@dataclass(frozen=True, slots=True)
class Page:
    """One session's transcript, with its text scrubbed already."""

    number: int
    title: str
    agent: str
    model: str
    started_ms: float
    parent: int | None
    items: tuple[Item, ...]

    @property
    def name(self) -> str:
        """The transcript's file name: its number, then the title as a slug."""
        return f"{self.number:02d}-{slugify(self.title)}.md"


def slugify(title: str) -> str:
    """Lowercase a title, with each run of other characters a dash."""
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "session"


def fence(text: str) -> str:
    """Wrap text in a fence one backtick longer than any run inside it, three at least."""
    longest = max(map(len, re.findall(r"`+", text)), default=0)
    ticks = "`" * max(3, longest + 1)
    return f"{ticks}\n{text}\n{ticks}"


def _trim(text: str, limit: int) -> tuple[str, int]:
    lines = text.splitlines()
    return "\n".join(lines[:limit]), max(0, len(lines) - limit)


def _more(count: int) -> str:
    return f"… {count} more lines"


def _field(key: str, value: str) -> str:
    shown, hidden = _trim(value, INPUT_LINES)
    return f"{key}: {shown}" + (f"\n{_more(hidden)}" if hidden else "")


def _quote(text: str) -> str:
    return "\n".join(f"> {line}".rstrip() for line in text.splitlines())


def _render_said(said: Said) -> str:
    body = _quote(said.text) if said.quoted else said.text
    if not said.label:
        return body
    return f"**{said.label}**\n\n{body}" if body else f"**{said.label}**"


def _render_call(call: Call) -> str:
    blocks = [f"→ `{call.tool}`"]
    if call.fields:
        blocks.append(fence("\n".join(_field(key, value) for key, value in call.fields)))
    if call.output:
        shown, hidden = _trim(call.output, OUTPUT_LINES)
        blocks.append(fence(shown))
        if hidden:
            blocks.append(_more(hidden))
    return "\n\n".join(blocks)


def _render_items(items: Sequence[Item]) -> list[str]:
    blocks: list[str] = []
    after_left = False
    for item in items:
        match item:
            case Left():
                if not after_left:
                    blocks.append(LEFT_OUT)
                after_left = True
            case Said():
                blocks.append(_render_said(item))
                after_left = False
            case Call():
                blocks.append(_render_call(item))
                after_left = False
    return blocks


def render_page(page: Page, names: Mapping[int, str]) -> str:
    """Render a session's transcript; `names` maps each number to its file name."""
    started = datetime.fromtimestamp(page.started_ms / 1000, UTC).strftime("%Y-%m-%d %H:%M UTC")
    parent = names[page.parent] if page.parent is not None else NO_PARENT
    header = f"{page.agent} · {page.model} · {started} · parent: {parent}"
    text = "\n\n".join([f"# {page.title}", header, *_render_items(page.items)]) + "\n"
    return text.translate(CONTROL_PICTURES)


def _escape(cell: str) -> str:
    return re.sub(r"([\[\]|])", r"\\\1", cell)


def render_index(pages: Sequence[Page]) -> str:
    """Render the table of sessions, each title linked to its transcript."""
    rows = ["| # | Session | Agent | Model | Parent |", "|---|---|---|---|---|"]
    for page in pages:
        parent = NO_PARENT if page.parent is None else f"{page.parent:02d}"
        cells = [
            f"{page.number:02d}",
            f"[{_escape(page.title)}]({page.name})",
            _escape(page.agent),
            _escape(page.model),
            parent,
        ]
        rows.append(f"| {' | '.join(cells)} |")
    return ("# Sessions\n\n" + "\n".join(rows) + "\n").translate(CONTROL_PICTURES)
