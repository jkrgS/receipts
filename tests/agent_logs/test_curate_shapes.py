"""An export of another shape than opencode's is refused, naming its session and the field."""

import re
from pathlib import Path

import pytest

from scripts.agent_logs.__main__ import ListPaths, run
from scripts.agent_logs.curate import Left, Message, curate, find_unknown_ids
from scripts.agent_logs.export import ExportError
from tests.agent_logs.fakes import assistant, export, fake_exporter, parsed, user

TOOL = {"type": "tool", "id": "toolu_1", "name": "read", "state": {}}
LIST_OF_OBJECTS = "content is not a list of objects"
BAD_MESSAGES: list[tuple[str, Message]] = [
    (LIST_OF_OBJECTS, {"id": "msg_a", "type": "assistant", "content": "oops"}),
    (LIST_OF_OBJECTS, {"id": "msg_a", "type": "assistant", "content": ["x"]}),
    ("type is not text", {"id": "msg_a", "type": 7}),
    ("text is not text", {"id": "msg_a", "type": "user", "text": ["x"]}),
    ("id is not text", assistant("msg_a", {**TOOL, "id": None})),
    ("name is not text", assistant("msg_a", {**TOOL, "name": 3})),
    ("state is not an object", assistant("msg_a", {**TOOL, "state": 1})),
    (LIST_OF_OBJECTS, assistant("msg_a", {**TOOL, "state": {"content": "x"}})),
]


@pytest.mark.parametrize(("detail", "message"), BAD_MESSAGES)
def test_a_message_of_another_shape_is_refused_by_the_curation(
    detail: str, message: Message
) -> None:
    session = parsed("ses_x", message, parent="ses_top")
    expected = f"ses_x: the export is not shaped like a session ({detail})"

    with pytest.raises(ExportError, match=f"^{re.escape(expected)}$"):
        curate(session, frozenset(), frozenset())


@pytest.mark.parametrize("kind", ["shell", "skill", "location-switched", "a-type-added-later"])
@pytest.mark.parametrize("parent", [None, "ses_top"])
def test_the_text_of_a_message_that_is_never_shown_is_not_read(
    kind: str, parent: str | None
) -> None:
    message = {"id": "msg_x", "type": kind, "text": ["not", "text"], "description": 5}

    assert curate(parsed("ses_x", message, parent=parent), frozenset(), frozenset()) == [Left()]


@pytest.mark.parametrize("message", [BAD_MESSAGES[0][1], BAD_MESSAGES[4][1]], ids=["content", "id"])
def test_the_listed_ids_are_looked_up_in_a_shape_that_holds_them(message: Message) -> None:
    session = parsed("ses_x", user("msg_u", "hi"), message)

    with pytest.raises(ExportError, match=r"^ses_x: the export is not shaped like a session"):
        find_unknown_ids(["msg_u"], [session])


def test_a_run_refuses_an_export_of_another_shape_with_one_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "info"
    folder.mkdir()
    for name in ("denylist", "agent-logs-keep", "agent-logs-cut"):
        (folder / name).touch()
    bad = export("ses_x", BAD_MESSAGES[2][1])

    code = run(["ses_x"], tmp_path / "logs", fake_exporter(bad), ListPaths.in_folder(folder), "me")

    assert code == 1
    assert capsys.readouterr().err == (
        "agent-logs: ses_x: the export is not shaped like a session (type is not text)\n"
    )
    assert not (tmp_path / "logs").exists()
