from pathlib import Path

import pytest
from pydantic_ai.exceptions import ModelAPIError

from receipts.domain.own_goals import own_key
from receipts.domain.profile import Profile
from receipts.service.profiles import load_profile
from receipts.service.session import Session
from tests.cli.runner import run_cli, squash
from tests.examiner.fakes import Script, make_goal_reader
from tests.service.examining import set_key
from tests.service.readers import FASTAPI_REDIS, OFFLINE, SLACK, make_reading, use_reader

pytestmark = pytest.mark.usefixtures("stored_maya")

SLACK_READING = make_reading(
    ("Python", 2, "Slack bots are scripted in Python."),
    ("REST API", 2, "Slack's API is REST."),
    ("JSON", 3, "Events arrive as JSON."),
)
READ = f"""\
Goal set to "{SLACK}", read by claude-sonnet-5-5:
Skill Target Why
Python 2 Working Slack bots are scripted in Python.
REST API 2 Working Slack's API is REST.
JSON 3 Practitioner Events arrive as JSON.
Next: receipts gap."""
FROM_WORDS = f"""\
Goal set to "{FASTAPI_REDIS}" from the skills it names, because the examiner couldn't read it \
({OFFLINE}).
Skill Target Why
FastAPI 2 Working named in your goal
Redis 2 Working named in your goal
Next: receipts gap."""
TEXT_ERROR = (
    "Error: Describe the goal in 3 to 200 characters.\n"
    'For example: receipts profile goal describe "a FastAPI service with Redis"'
)


def test_describe_prints_the_reading_and_sets_the_goal(
    tmp_path: Path, session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_reader(monkeypatch, SLACK_READING, name="claude-sonnet-5-5")

    result = run_cli(tmp_path, "profile", "goal", "describe", SLACK)

    assert (result.exit_code, result.stderr) == (0, "")
    assert squash(result.stdout) == READ
    goal = load_profile(session, "maya").goal
    assert goal is not None
    assert (goal.key, goal.title) == (own_key(SLACK), SLACK)


def test_describe_names_the_models_that_failed_before_the_reader(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_key(monkeypatch)
    primary = Script([ModelAPIError("first", "down")], "first")
    fallback = Script([SLACK_READING], "second")
    monkeypatch.setattr(
        "receipts.examiner.service.build_goal_reader",
        lambda *_args: make_goal_reader(primary, fallback),
    )

    result = run_cli(tmp_path, "profile", "goal", "describe", SLACK)

    first_line = squash(result.stdout).splitlines()[0]
    assert first_line == f'Goal set to "{SLACK}", read by second, after first failed:'


def test_describe_without_a_key_sets_the_skills_the_words_name(
    tmp_path: Path, session: Session, stored_maya: Profile
) -> None:
    result = run_cli(tmp_path, "profile", "goal", "describe", FASTAPI_REDIS)

    assert (result.exit_code, result.stderr) == (0, "")
    assert squash(result.stdout) == FROM_WORDS
    assert session.store.own_goals.get(stored_maya.id, own_key(FASTAPI_REDIS)) is not None


def test_describe_under_an_ungrounded_fault_says_why_it_fell_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("RECEIPTS_LLM_FAULT", "ungrounded")

    result = run_cli(tmp_path, "profile", "goal", "describe", FASTAPI_REDIS)

    assert result.exit_code == 0
    assert squash(result.stdout).splitlines()[0] == (
        f'Goal set to "{FASTAPI_REDIS}" from the skills it names, because the examiner '
        "couldn't read it (the examiner's answers named skills outside the graph after 3 tries)."
    )


def test_describe_of_a_text_that_is_too_short_prints_the_error(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "profile", "goal", "describe", "ab")

    assert result.exit_code == 1
    assert squash(result.stderr) == TEXT_ERROR
    assert result.stdout == ""


def test_describe_of_words_that_name_nothing_without_a_reading_prints_the_error(
    tmp_path: Path, session: Session, stored_maya: Profile
) -> None:
    result = run_cli(tmp_path, "profile", "goal", "describe", SLACK)

    assert result.exit_code == 1
    assert squash(result.stderr) == (
        f"Error: No skill in the graph matches '{SLACK}'.\n"
        f"The examiner couldn't read it ({OFFLINE}). Name a tool or two, "
        "such as FastAPI or Redis, or run receipts goals."
    )
    assert session.store.own_goals.get(stored_maya.id, own_key(SLACK)) is None


def test_the_profile_goal_help_lists_describe(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "profile", "goal", "--help")

    assert "describe" in squash(result.stdout)
