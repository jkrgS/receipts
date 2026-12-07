import dataclasses

import pytest

from receipts.domain.catalog import Catalog
from receipts.domain.path import LearningPath, find_step
from receipts.domain.profile import Profile
from receipts.domain.skills import SkillGraph
from receipts.errors import ReceiptsError
from tests.domain.paths import plan_for

NO_MATCH_HINT = (
    "Use a step's number from receipts path, or the start of its key, such as fastapi:1."
)


@pytest.fixture
def path(maya: Profile, graph: SkillGraph, catalog: Catalog) -> LearningPath:
    """Maya's golden path of 17 steps."""
    return plan_for(maya, graph, catalog)


@pytest.mark.parametrize(
    ("text", "key"),
    [
        pytest.param("1", "python:1:typed-functions", id="first"),
        pytest.param("5", "postgresql:1:connect", id="fifth"),
        pytest.param("17", "rest-api:3:pagination", id="last"),
        pytest.param("  2 ", "fastapi:1:first-endpoints", id="padded"),
    ],
)
def test_digits_are_a_one_based_position_in_the_path(
    path: LearningPath, text: str, key: str
) -> None:
    assert find_step(path, text).key == key


@pytest.mark.parametrize("text", ["0", "18", "300"])
def test_a_position_outside_the_path_raises_with_the_number(path: LearningPath, text: str) -> None:
    with pytest.raises(ReceiptsError) as raised:
        find_step(path, text)

    assert raised.value.message == f"Step {int(text)} is not in the path."
    assert raised.value.hint == "Run receipts path to see its steps."


@pytest.mark.parametrize(
    ("text", "key"),
    [
        pytest.param("fastapi:1:first-endpoints", "fastapi:1:first-endpoints", id="whole-key"),
        pytest.param("fastapi:1", "fastapi:1:first-endpoints", id="prefix"),
        pytest.param("dock", "docker:2:slim-and-compose", id="skill-start"),
        pytest.param("FastAPI:1", "fastapi:1:first-endpoints", id="casefolded"),
        pytest.param("  Python:2  ", "python:2:data-and-errors", id="stripped"),
    ],
)
def test_other_text_is_a_step_key_or_the_start_of_one(
    path: LearningPath, text: str, key: str
) -> None:
    assert find_step(path, text).key == key


def test_a_key_equal_to_the_text_wins_over_longer_keys(path: LearningPath) -> None:
    short = path.steps[0].key
    longer = dataclasses.replace(path.steps[0], key=f"{short}-extended")
    crowded = LearningPath(path.goal, (path.steps[0], longer))

    assert find_step(crowded, short).key == short
    assert find_step(crowded, short.upper()).key == short


@pytest.mark.parametrize("text", ["", "   ", "nothing", "python:9", "python:1:typed-functions-x"])
def test_blank_or_unmatched_text_raises_quoting_the_text_as_typed(
    path: LearningPath, text: str
) -> None:
    with pytest.raises(ReceiptsError) as raised:
        find_step(path, text)

    assert raised.value.message == f"No step matches '{text.strip()}'."
    assert raised.value.hint == NO_MATCH_HINT


def test_an_unmatched_text_keeps_its_case_in_the_error(path: LearningPath) -> None:
    with pytest.raises(ReceiptsError) as raised:
        find_step(path, " Nope:1 ")

    assert raised.value.message == "No step matches 'Nope:1'."


def test_text_that_several_keys_start_with_names_them_in_path_order(path: LearningPath) -> None:
    with pytest.raises(ReceiptsError) as raised:
        find_step(path, "Python:")

    assert raised.value.message == (
        "'Python:' matches 3 steps: "
        "python:1:typed-functions, python:2:data-and-errors, python:3:idiomatic-flow."
    )
    assert raised.value.hint == "Type more of the key."


def test_an_empty_path_has_no_step_to_find(path: LearningPath) -> None:
    empty = LearningPath(path.goal, ())

    with pytest.raises(ReceiptsError, match=r"Step 1 is not in the path\."):
        find_step(empty, "1")
