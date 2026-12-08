"""What a transcript leaves out: the owner's side of a top-level session, and the cut list."""

from collections.abc import Collection

import pytest

from scripts.agent_logs.curate import Call, Item, Left, Said, curate, find_unknown_ids
from tests.agent_logs.fakes import (
    Message,
    assistant,
    compaction,
    idle,
    parsed,
    reasoning,
    synthetic,
    text,
    tool,
    user,
)

ASKED = {"questions": [{"question": "Which one?"}]}
KINDS = {
    "user": (user("msg_u", "hello"), "msg_u", Said("hello", "User", quoted=True)),
    "assistant text": (assistant("msg_a", text("a plan")), "msg_a", Said("a plan")),
    "question": (
        assistant("msg_q", tool("toolu_q", "question", ASKED, "Pick A")),
        "toolu_q",
        Call("question", (("questions", '[{"question": "Which one?"}]'),), "Pick A"),
    ),
    "compaction": (compaction("msg_c", "so far"), "msg_c", Said("so far", "Context compacted")),
}


def _curate(
    *messages: Message,
    parent: str | None = None,
    keep: Collection[str] = (),
    cut: Collection[str] = (),
) -> list[Item]:
    return curate(parsed("ses_x", *messages, parent=parent), frozenset(keep), frozenset(cut))


@pytest.mark.parametrize("kind", KINDS)
def test_a_top_level_session_leaves_out_what_the_keep_list_does_not_hold(kind: str) -> None:
    message, _, _ = KINDS[kind]

    assert _curate(message) == [Left()]


@pytest.mark.parametrize("kind", KINDS)
def test_a_top_level_session_shows_what_the_keep_list_holds(kind: str) -> None:
    message, kept_id, shown = KINDS[kind]

    assert _curate(message, keep={kept_id}) == [shown]


@pytest.mark.parametrize("kind", KINDS)
def test_a_subagent_session_shows_all_four_kinds(kind: str) -> None:
    message, _, shown = KINDS[kind]

    assert _curate(message, parent="ses_top") == [shown]


def test_a_planners_tool_call_stays_while_its_text_is_left_out() -> None:
    message = assistant(
        "msg_a", text("reading"), tool("toolu_r", "read", {"path": "a.py"}, "x = 1")
    )

    assert _curate(message) == [Left(), Call("read", (("path", "a.py"),), "x = 1")]


def test_reports_and_switches_stay_in_a_top_level_session() -> None:
    messages = [
        synthetic("msg_s", "found it", "Subagent report"),
        {"id": "msg_g", "type": "agent-switched", "time": {"created": 1}, "agent": "build"},
        {
            "id": "msg_m",
            "type": "model-switched",
            "time": {"created": 1},
            "model": {"providerID": "anthropic", "id": "claude-sonnet-5-5"},
        },
    ]

    assert _curate(*messages) == [
        Said("found it", "Subagent report"),
        Said("*Switched to the build agent.*"),
        Said("*Switched to the model anthropic/claude-sonnet-5-5.*"),
    ]


def test_a_cut_message_and_a_cut_tool_call_are_left_out_of_a_subagent_session() -> None:
    messages = [
        user("msg_1", "task"),
        assistant("msg_2", text("hidden")),
        assistant("msg_3", tool("toolu_a", "read"), tool("toolu_b", "grep")),
    ]

    shown = _curate(*messages, parent="ses_top", cut={"msg_2", "toolu_a"})

    assert shown == [Said("task", "User", quoted=True), Left(), Left(), Call("grep", (), "done")]


def test_the_cut_list_wins_over_the_keep_list() -> None:
    message = assistant("msg_a", text("kept"), tool("toolu_q", "question"))

    assert _curate(message, keep={"msg_a", "toolu_q"}, cut={"msg_a"}) == [Left()]
    assert _curate(message, keep={"msg_a", "toolu_q"}, cut={"toolu_q"}) == [Said("kept"), Left()]


def test_a_cut_message_that_shows_nothing_leaves_no_trace() -> None:
    assert _curate(idle("msg_i"), assistant("msg_r", reasoning("hm")), cut={"msg_i", "msg_r"}) == []


def test_reasoning_idle_markers_system_messages_and_empty_text_are_never_shown() -> None:
    system = {"id": "msg_y", "type": "system", "time": {"created": 1}, "text": "rules"}
    messages = [idle("msg_i"), system, assistant("msg_a", reasoning("thinking"), text("  "))]

    assert _curate(*messages, parent="ses_top") == []


@pytest.mark.parametrize("kind", ["shell", "skill", "location-switched", "a-type-added-later"])
@pytest.mark.parametrize("parent", [None, "ses_top"])
def test_a_message_of_a_type_the_tool_does_not_show_is_left_out_with_its_marker(
    kind: str, parent: str | None
) -> None:
    message = {"id": "msg_x", "type": kind, "time": {"created": 1}, "text": "secret plans"}

    assert _curate(message, parent=parent) == [Left()]


def test_a_compaction_that_is_not_completed_is_left_out_with_its_marker() -> None:
    message = {**compaction("msg_c", "partial"), "status": "running"}

    assert _curate(message, parent="ses_top") == [Left()]


def test_an_assistant_part_of_an_unknown_type_is_left_out_with_its_marker() -> None:
    message = assistant("msg_a", {"type": "image", "uri": "x"}, text("shown"))

    assert _curate(message, parent="ses_top") == [Left(), Said("shown")]


def test_a_tool_calls_input_and_output_are_flattened_to_strings() -> None:
    state = {
        "status": "error",
        "input": {"files": ["a", "b"], "n": 2},
        "error": {"type": "Failure", "message": "no such file"},
        "content": [
            {"type": "text", "text": "partial"},
            {"type": "file", "uri": "x", "mime": "image/png"},
        ],
    }
    part = {"type": "tool", "id": "toolu_e", "name": "view", "state": state, "time": {"created": 1}}

    assert _curate(assistant("msg_a", part), parent="ses_top") == [
        Call(
            "view",
            (("files", '["a", "b"]'), ("n", "2")),
            "error: no such file\npartial\n[file: image/png]",
        )
    ]


@pytest.mark.parametrize(
    ("file", "shown"),
    [
        ({"type": "file", "uri": "data:x", "mime": "image/png", "name": "chart.png"}, "chart.png"),
        ({"type": "file", "uri": "data:x", "mime": "image/png", "name": None}, "image/png"),
        ({"type": "file", "uri": "data:x", "mime": "image/png"}, "image/png"),
    ],
    ids=["name", "null-name", "no-name"],
)
def test_a_file_in_an_output_shows_its_name_or_type_and_never_its_address(
    file: dict[str, object], shown: str
) -> None:
    state = {"status": "completed", "input": {}, "content": [file]}
    part = {"type": "tool", "id": "toolu_f", "name": "view", "state": state}

    assert _curate(assistant("msg_a", part), parent="ses_top") == [
        Call("view", (), f"[file: {shown}]")
    ]


def test_ids_that_no_session_holds_are_reported() -> None:
    sessions = [
        parsed("ses_a", user("msg_1", "x"), assistant("msg_2", tool("toolu_1", "read"))),
        parsed("ses_b", user("msg_3", "y")),
    ]

    listed = ["msg_1", "toolu_1", "msg_3", "msg_typo", "toolu_gone"]

    assert find_unknown_ids(listed, sessions) == ["msg_typo", "toolu_gone"]
