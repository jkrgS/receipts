"""Builders for fake exported sessions, and an exporter that serves them."""

import json
from pathlib import Path
from typing import Any

from scripts.agent_logs.__main__ import ListPaths
from scripts.agent_logs.curate import Item, Message
from scripts.agent_logs.export import Exporter, ExportError, Session, parse_session
from scripts.agent_logs.render import Page

MODEL = "anthropic/claude-opus-5-5"


def user(message_id: str, text: str) -> Message:
    """Build a user message."""
    return {"id": message_id, "type": "user", "time": {"created": 1}, "text": text}


def synthetic(message_id: str, text: str, description: str = "A report") -> Message:
    """Build a synthetic message, such as a subagent's report."""
    return {
        "id": message_id,
        "type": "synthetic",
        "time": {"created": 1},
        "text": text,
        "description": description,
    }


def compaction(message_id: str, summary: str) -> Message:
    """Build a completed compaction."""
    return {
        "id": message_id,
        "type": "compaction",
        "status": "completed",
        "reason": "auto",
        "time": {"created": 1},
        "summary": summary,
    }


def idle(message_id: str) -> Message:
    """Build an idle marker."""
    return {"id": message_id, "type": "idle", "time": {"created": 1}, "outcome": "succeeded"}


def text(body: str) -> Message:
    """Build an assistant text part."""
    return {"type": "text", "text": body}


def reasoning(body: str) -> Message:
    """Build an assistant reasoning part."""
    return {"type": "reasoning", "text": body}


def tool(
    call_id: str, name: str, tool_input: object | None = None, output: str = "done"
) -> Message:
    """Build a completed tool call whose output is one text."""
    state = {
        "status": "completed",
        "input": {} if tool_input is None else tool_input,
        "content": [{"type": "text", "text": output}],
    }
    return {"type": "tool", "id": call_id, "name": name, "state": state, "time": {"created": 1}}


def assistant(message_id: str, *parts: Message, agent: str = "plan") -> Message:
    """Build an assistant message from text, reasoning and tool parts."""
    return {
        "id": message_id,
        "type": "assistant",
        "time": {"created": 1},
        "agent": agent,
        "model": {"providerID": "anthropic", "id": "claude-opus-5-5"},
        "content": list(parts),
    }


def export(
    session_id: str,
    *messages: Message,
    parent: str | None = None,
    title: str = "A session",
    created: float = 1_700_000_000_000,
) -> str:
    """Build the JSON text `opencode session export` prints for a session."""
    info: dict[str, Any] = {"id": session_id, "title": title, "time": {"created": created}}
    if parent:
        info["parentID"] = parent
    return json.dumps({"info": info, "messages": list(messages)})


def parsed(session_id: str, *messages: Message, **fields: Any) -> Session:
    """Build a session and parse it as the tool does."""
    return parse_session(export(session_id, *messages, **fields))


def make_lists(base: Path, denylist: str = "Quillfeather\n", keep: str = "") -> ListPaths:
    """Write the three lists into `info` under `base`, the cut list empty, and name them."""
    folder = base / "info"
    folder.mkdir(exist_ok=True)
    (folder / "denylist").write_text(denylist, encoding="utf-8")
    (folder / "agent-logs-keep").write_text(keep, encoding="utf-8")
    (folder / "agent-logs-cut").touch()
    return ListPaths.in_folder(folder)


def make_page(
    *items: Item, number: int = 1, title: str = "Plan the slice", parent: int | None = None
) -> Page:
    """Build a transcript page of a planner's session, started 2025-12-08 09:45 UTC."""
    return Page(number, title, "plan", MODEL, 1_765_187_100_000, parent, items)


def slice_exports(root_title: str = "Build the slice") -> list[str]:
    """Export a planner's top-level session and the subagent session it started."""
    root = export(
        "ses_root",
        user("msg_u1", "Please build it"),
        assistant("msg_a1", text("Delegating."), tool("toolu_t1", "task", {"to": "ses_sub"}, "ok")),
        synthetic("msg_s1", "All done", "Subagent report"),
        title=root_title,
        created=1_765_187_100_000,
    )
    sub = export(
        "ses_sub",
        user("msg_u2", "Write the code"),
        assistant("msg_a2", text("Written."), agent="build"),
        parent="ses_root",
        title="Write it",
        created=1_765_187_200_000,
    )
    return [root, sub]


def fake_exporter(*exports: str) -> Exporter:
    """Serve the exported sessions by id, and fail like opencode for any other id."""
    served = {json.loads(exported)["info"]["id"]: exported for exported in exports}

    def exporter(session_id: str) -> str:
        if session_id not in served:
            raise ExportError(f"opencode could not export {session_id}")
        return served[session_id]

    return exporter
