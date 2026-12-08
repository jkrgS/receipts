"""A tool call's output parts: text, a file by its name or type, and anything else left out."""

from collections.abc import Mapping

import pytest

from scripts.agent_logs.curate import Call, curate
from tests.agent_logs.fakes import assistant, parsed

FILE = {"type": "file", "uri": "data:x", "mime": "image/png"}


def _output(*content: Mapping[str, object]) -> str:
    state = {"status": "completed", "input": {}, "content": list(content)}
    part = {"type": "tool", "id": "toolu_f", "name": "view", "state": state}
    (call,) = curate(
        parsed("ses_x", assistant("msg_a", part), parent="ses_top"), frozenset(), frozenset()
    )
    assert isinstance(call, Call)
    return call.output


@pytest.mark.parametrize(
    ("file", "shown"),
    [
        ({**FILE, "name": "chart.png"}, "chart.png"),
        ({**FILE, "name": None}, "image/png"),
        (FILE, "image/png"),
        ({"type": "file", "uri": "data:x"}, "unknown"),
    ],
    ids=["name", "null-name", "no-name", "no-type"],
)
def test_a_file_in_an_output_shows_its_name_or_type_and_never_its_address(
    file: dict[str, object], shown: str
) -> None:
    assert _output(file) == f"[file: {shown}]"


@pytest.mark.parametrize("kind", ["image", "audio", "a-type-added-later", None])
def test_an_output_part_that_is_neither_text_nor_a_file_is_left_out(kind: str | None) -> None:
    other = {"type": kind, "uri": "data:secret", "text": "secret plans", "name": "plans.png"}

    assert _output({"type": "text", "text": "before"}, other) == "before\n[left out]"
