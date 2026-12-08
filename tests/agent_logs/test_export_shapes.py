"""An export that isn't JSON, or isn't shaped like a session, is refused naming its session."""

import pytest

from scripts.agent_logs.export import ExportError, find_sessions

INFO = '{"id": "ses_root", "time": {"created": 1}}'


@pytest.mark.parametrize("output", ["not json", "", '{"info": '])
def test_output_that_is_not_json_is_refused_naming_the_session(output: str) -> None:
    with pytest.raises(ExportError, match=r"^ses_root: the export is not valid JSON$"):
        find_sessions(["ses_root"], lambda _: output)


@pytest.mark.parametrize(
    "created",
    [
        "NaN",
        "Infinity",
        "-Infinity",
        "1e308",
        "-1e308",
        "1" + "0" * 30,
        "1" + "0" * 400,
        '"1"',
        "true",
    ],
)
def test_a_time_that_is_not_a_time_of_day_is_refused(created: str) -> None:
    output = f'{{"info": {{"id": "ses_root", "time": {{"created": {created}}}}}, "messages": []}}'
    expected = "ses_root: the export is not shaped like a session (info.time.created is not a time)"

    with pytest.raises(ExportError) as raised:
        find_sessions(["ses_root"], lambda _: output)

    assert str(raised.value) == expected


@pytest.mark.parametrize("created", ["0", "1765187100000", "1765187100000.5", "-1000"])
def test_a_millisecond_count_that_is_a_time_of_day_is_read(created: str) -> None:
    output = f'{{"info": {{"id": "ses_root", "time": {{"created": {created}}}}}, "messages": []}}'

    (session,) = find_sessions(["ses_root"], lambda _: output)

    assert session.created_ms == float(created)


@pytest.mark.parametrize(
    ("output", "reason"),
    [
        ("[]", "export is not an object"),
        ("null", "export is not an object"),
        ('{"messages": []}', "info is not an object"),
        ('{"info": [], "messages": []}', "info is not an object"),
        ('{"info": {}, "messages": []}', "info.id is not text"),
        ('{"info": {"id": 7, "time": {"created": 1}}, "messages": []}', "info.id is not text"),
        (
            '{"info": {"id": "ses_root", "parentID": 3, "time": {"created": 1}}, "messages": []}',
            "info.parentID is not text",
        ),
        ('{"info": {"id": "ses_root"}, "messages": []}', "info.time is not an object"),
        (
            '{"info": {"id": "ses_root", "time": {}}, "messages": []}',
            "info.time.created is not a time",
        ),
        (
            '{"info": {"id": "ses_root", "title": 4, "time": {"created": 1}}, "messages": []}',
            "info.title is not text",
        ),
        (
            '{"info": {"id": "ses_root", "agent": [], "time": {"created": 1}}, "messages": []}',
            "info.agent is not text",
        ),
        (f'{{"info": {INFO}}}', "messages is not a list of objects"),
        (f'{{"info": {INFO}, "messages": {{}}}}', "messages is not a list of objects"),
        (f'{{"info": {INFO}, "messages": ["text"]}}', "messages is not a list of objects"),
    ],
)
def test_output_of_another_shape_is_refused_naming_the_session_and_the_field(
    output: str, reason: str
) -> None:
    expected = f"ses_root: the export is not shaped like a session ({reason})"

    with pytest.raises(ExportError) as raised:
        find_sessions(["ses_root"], lambda _: output)

    assert str(raised.value) == expected
