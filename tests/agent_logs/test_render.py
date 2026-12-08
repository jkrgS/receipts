"""The transcript's lines, its trimming, its `*[left out]*` runs and its fences, and the index."""

import pytest

from scripts.agent_logs.curate import Call, Item, Left, Said, curate
from scripts.agent_logs.render import LEFT_OUT, fence, render_page
from tests.agent_logs.fakes import (
    MODEL,
    Message,
    assistant,
    idle,
    make_page,
    parsed,
    reasoning,
    text,
    tool,
    user,
)


def _render(*items: Item) -> str:
    return render_page(make_page(*items), {1: "01-plan-the-slice.md"})


def _lines(*items: Item) -> list[str]:
    """The transcript's lines after its title and header."""
    return _render(*items).splitlines()[4:]


def test_a_transcript_opens_with_its_title_and_header() -> None:
    page = make_page(number=2, parent=1)

    assert render_page(page, {1: "01-first.md", 2: page.name}) == (
        f"# Plan the slice\n\nplan · {MODEL} · 2025-12-08 09:45 UTC · parent: 01-first.md\n"
    )
    assert "parent: none" in _render()


def test_each_kind_of_item_is_shown_as_the_spec_has_it() -> None:
    call = Call("read", (("path", "a.py"), ("limit", "5")), "x = 1\ny = 2")
    items: list[Item] = [
        Said("first\n\nsecond", "User", quoted=True),
        Said("found it", "Subagent report"),
        Said("A plan."),
        call,
        Said("so far", "Context compacted"),
        Said("*Switched to the build agent.*"),
    ]

    assert _lines(*items) == [
        "**User**",
        "",
        "> first",
        ">",
        "> second",
        "",
        "**Subagent report**",
        "",
        "found it",
        "",
        "A plan.",
        "",
        "→ `read`",
        "",
        "```",
        "path: a.py",
        "limit: 5",
        "```",
        "",
        "```",
        "x = 1",
        "y = 2",
        "```",
        "",
        "**Context compacted**",
        "",
        "so far",
        "",
        "*Switched to the build agent.*",
    ]


def test_a_call_with_no_input_or_output_shows_only_its_name() -> None:
    assert _lines(Call("todo", (), "")) == ["→ `todo`"]


def test_an_input_value_is_trimmed_to_twenty_lines() -> None:
    lines = [f"line {number}" for number in range(1, 26)]
    shown = _lines(Call("write", (("content", "\n".join(lines)),), ""))

    assert shown[3:24] == ["content: line 1", *lines[1:20], "… 5 more lines"]
    assert "line 21" not in shown


def test_an_input_value_of_twenty_lines_is_whole() -> None:
    lines = [f"line {number}" for number in range(1, 21)]

    assert "more lines" not in _render(Call("write", (("content", "\n".join(lines)),), ""))


def test_an_output_is_trimmed_to_thirty_lines_with_a_count_after_the_fence() -> None:
    lines = [f"out {number}" for number in range(1, 36)]
    shown = _lines(Call("bash", (), "\n".join(lines)))

    assert shown[1:] == ["", "```", *lines[:30], "```", "", "… 5 more lines"]


def test_an_output_of_thirty_lines_is_whole() -> None:
    lines = [f"out {number}" for number in range(1, 31)]

    assert "more lines" not in _render(Call("bash", (), "\n".join(lines)))


@pytest.mark.parametrize(
    ("body", "ticks"),
    [("plain", "```"), ("a ``` b", "````"), ("`one` and `````five`````", "``````"), ("``", "```")],
    ids=["none", "three", "five", "two"],
)
def test_a_fence_has_one_backtick_more_than_the_longest_run_inside(body: str, ticks: str) -> None:
    assert fence(body) == f"{ticks}\n{body}\n{ticks}"


def test_an_output_with_fences_inside_is_fenced_with_more() -> None:
    assert _lines(Call("bash", (), "```py\nx\n```"))[2:] == [
        "````",
        "```py",
        "x",
        "```",
        "````",
    ]


def _transcript(*messages: Message) -> list[str]:
    return _lines(*curate(parsed("ses_x", *messages), frozenset(), frozenset()))


def test_a_run_of_left_out_items_is_one_line() -> None:
    assert _transcript(user("msg_1", "a"), user("msg_2", "b"), assistant("msg_3", text("c"))) == [
        LEFT_OUT
    ]


def test_a_kept_item_splits_a_run_into_two_lines() -> None:
    messages = [
        user("msg_1", "a"),
        assistant("msg_2", tool("toolu_1", "read", None, "")),
        user("msg_3", "b"),
    ]

    assert _transcript(*messages) == [LEFT_OUT, "", "→ `read`", "", LEFT_OUT]


def test_what_is_never_shown_neither_leaves_a_line_nor_splits_a_run() -> None:
    assert _transcript(assistant("msg_1", reasoning("hmm")), idle("msg_2")) == []
    assert _transcript(user("msg_1", "a"), idle("msg_2"), assistant("msg_3", reasoning("x"))) == [
        LEFT_OUT
    ]
    assert _transcript(user("msg_1", "a"), idle("msg_2"), user("msg_3", "b")) == [LEFT_OUT]


def test_items_left_out_after_a_left_item_in_the_list_still_make_one_line() -> None:
    assert _lines(Left(), Left(), Said("x"), Left()) == [LEFT_OUT, "", "x", "", LEFT_OUT]


def test_a_user_message_with_no_text_is_its_label_alone() -> None:
    assert _lines(Said("", "User", quoted=True), Said("next")) == ["**User**", "", "next"]
    assert _lines(Said("", "User", quoted=True)) == ["**User**"]


def test_a_user_message_with_no_text_key_shows_as_its_label_alone() -> None:
    message = {"id": "msg_u", "type": "user", "time": {"created": 1}}

    assert _lines(
        *curate(parsed("ses_x", message, parent="ses_top"), frozenset(), frozenset())
    ) == ["**User**"]
