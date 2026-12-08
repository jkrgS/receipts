import pytest
from pydantic import ValidationError

from receipts.examiner.schema import GoalContext, GoalReading, GoalSkill

_SKILL = {"name": "Redis", "level": 2, "why": "It caches."}


@pytest.mark.parametrize(
    "update",
    [
        {"name": ""},
        {"name": "x" * 61},
        {"level": 0},
        {"level": 4},
        {"why": ""},
        {"why": "x" * 161},
    ],
)
def test_a_goal_skill_outside_its_bounds_is_rejected(update: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        GoalSkill.model_validate({**_SKILL, **update})


@pytest.mark.parametrize("count", [0, 9])
def test_a_reading_names_one_to_eight_skills(count: int) -> None:
    with pytest.raises(ValidationError):
        GoalReading.model_validate({"skills": [_SKILL] * count})


def test_a_reading_of_one_to_eight_skills_is_accepted() -> None:
    assert len(GoalReading.model_validate({"skills": [_SKILL] * 8}).skills) == 8


def test_a_goal_context_holds_the_text_and_the_names() -> None:
    ctx = GoalContext("a goal", ("Python", "Redis"))

    assert (ctx.text, ctx.skills) == ("a goal", ("Python", "Redis"))
