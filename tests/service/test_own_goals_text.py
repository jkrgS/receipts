from pathlib import Path

import pytest

from receipts.domain.own_goals import own_key
from receipts.domain.profile import Profile
from receipts.errors import ReceiptsError
from receipts.service.own_goals import describe_goal
from receipts.service.session import Session
from tests.examiner.fakes import Script, make_goal_reader
from tests.service.readers import API_READING, FASTAPI_REDIS, SLACK, goal_key

pytestmark = pytest.mark.usefixtures("key")

_TEXT_ERROR = (
    "Describe the goal in 3 to 200 characters.",
    'For example: receipts profile goal describe "a FastAPI service with Redis"',
)


@pytest.mark.parametrize("text", ["", "  \n\t ", "ab", " a ", "x" * 201, "12345 !!!", "«»…"])
def test_a_text_too_short_too_long_or_without_a_letter_is_refused(
    session: Session, stored_maya: Profile, text: str
) -> None:
    script = Script([API_READING])

    with pytest.raises(ReceiptsError) as failure:
        describe_goal(session, stored_maya, text, agent=make_goal_reader(script))

    assert (failure.value.message, failure.value.hint) == _TEXT_ERROR
    assert script.calls == 0
    assert goal_key(session, stored_maya) == "python-backend"


@pytest.mark.parametrize("text", ["abc", "x" * 200])
def test_a_text_of_three_or_two_hundred_characters_is_accepted(
    session: Session, stored_maya: Profile, text: str
) -> None:
    script = Script([API_READING])

    described = describe_goal(session, stored_maya, text, agent=make_goal_reader(script))

    assert described.goal.title == text
    assert script.calls == 1


def test_without_a_key_and_with_no_skill_named_nothing_is_stored_and_the_old_goal_stays(
    session: Session, stored_maya: Profile, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY")

    with pytest.raises(ReceiptsError) as failure:
        describe_goal(session, stored_maya, SLACK, agent=make_goal_reader(Script([API_READING])))

    assert failure.value.message == f"No skill in the graph matches '{SLACK}'."
    assert failure.value.hint == (
        "The examiner couldn't read it (examiner offline: ANTHROPIC_API_KEY is not set). "
        "Name a tool or two, such as FastAPI or Redis, or run receipts goals."
    )
    assert session.store.own_goals.get(stored_maya.id, own_key(SLACK)) is None
    assert goal_key(session, stored_maya) == "python-backend"


def test_whitespace_collapses_before_the_reader_sees_the_text(
    session: Session, stored_maya: Profile
) -> None:
    script = Script([API_READING])

    described = describe_goal(
        session,
        stored_maya,
        "  a  FastAPI\n service\twith   Redis ",
        agent=make_goal_reader(script),
    )

    assert described.goal.title == FASTAPI_REDIS
    assert described.goal.key == own_key(FASTAPI_REDIS)
    assert script.prompt is not None
    assert script.prompt.endswith(f"<goal>\n{FASTAPI_REDIS}\n</goal>")


def test_a_home_folder_and_a_secret_are_masked_before_the_reader_sees_them(
    session: Session, stored_maya: Profile, home: Path
) -> None:
    secret = "sk-" + "x" * 24
    script = Script([API_READING])
    text = f"a CLI in {home}/code that sends {secret} and mail me@example.org"

    described = describe_goal(session, stored_maya, text, agent=make_goal_reader(script))

    masked = "a CLI in ~/code that sends «redacted» and mail «redacted»"
    assert described.goal.title == masked
    assert described.goal.key == own_key(masked)
    assert script.prompt is not None
    assert script.prompt.endswith(f"<goal>\n{masked}\n</goal>")
    assert str(home) not in script.prompt
    assert secret not in script.prompt
    stored = session.store.own_goals.get(stored_maya.id, described.goal.key)
    assert stored is not None
    assert stored.title == masked


def test_a_text_that_masks_to_nothing_is_refused_though_the_raw_text_is_long(
    session: Session, stored_maya: Profile, home: Path
) -> None:
    script = Script([API_READING])

    with pytest.raises(ReceiptsError) as failure:
        describe_goal(session, stored_maya, str(home), agent=make_goal_reader(script))

    assert len(str(home)) >= 3
    assert (failure.value.message, failure.value.hint) == _TEXT_ERROR
    assert script.calls == 0


def test_a_text_over_the_limit_that_masks_under_it_is_accepted(
    session: Session, stored_maya: Profile, home: Path
) -> None:
    text = f"a tool in {home} " * 12
    assert len(text) > 200

    described = describe_goal(
        session, stored_maya, text, agent=make_goal_reader(Script([API_READING]))
    )

    assert len(described.goal.title) <= 200
    assert str(home) not in described.goal.title
