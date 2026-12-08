import pytest
from pydantic_ai import ModelRetry

from receipts.examiner.grounding import validate_goal
from tests.examiner.fakes import make_run_context
from tests.examiner.samples import make_goal_context, make_goal_reading


def test_a_reading_of_known_names_is_returned_unchanged() -> None:
    reading = make_goal_reading("FastAPI", "Redis")

    assert validate_goal(make_run_context(make_goal_context()), reading) is reading


def test_an_unknown_name_asks_for_a_retry_with_each_unknown_name_once_in_order() -> None:
    reading = make_goal_reading("Cobol", "FastAPI", "Cobol", "Rust")

    with pytest.raises(ModelRetry) as error:
        validate_goal(make_run_context(make_goal_context()), reading)

    assert error.value.message == (
        "Use only names from the list, spelled as it spells them; not in it: Cobol, Rust."
    )


def test_names_are_compared_exactly() -> None:
    with pytest.raises(ModelRetry) as error:
        validate_goal(make_run_context(make_goal_context()), make_goal_reading("fastapi"))

    assert error.value.message.endswith("not in it: fastapi.")


def test_a_name_given_twice_asks_for_a_retry() -> None:
    reading = make_goal_reading("Redis", "FastAPI", "Redis", "FastAPI", "Redis")

    with pytest.raises(ModelRetry) as error:
        validate_goal(make_run_context(make_goal_context()), reading)

    assert error.value.message == "Name each skill once; repeated: Redis, FastAPI."


def test_an_unknown_name_is_reported_before_a_repeated_one() -> None:
    reading = make_goal_reading("Redis", "Redis", "Cobol")

    with pytest.raises(ModelRetry) as error:
        validate_goal(make_run_context(make_goal_context()), reading)

    assert error.value.message.startswith("Use only names from the list")
