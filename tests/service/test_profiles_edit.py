from pathlib import Path

import pytest

from receipts.domain.catalog import UnknownGoalError
from receipts.domain.profile import Profile, SkillLevel
from receipts.domain.skills import UnknownSkillError
from receipts.errors import ReceiptsError
from receipts.service.profiles import (
    load_profile,
    remove_skill,
    set_daily_minutes,
    set_goal,
    set_skill,
)
from receipts.service.session import Session
from tests.service.maya import create_maya


@pytest.fixture
def blank(session: Session, plain_folder: Path) -> Profile:
    """Maya's profile with no skills and no goal."""
    profile, _ = create_maya(session, plain_folder, None)
    return profile


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("Python", id="name"),
        pytest.param("python", id="slug"),
        pytest.param("75", id="id"),
        pytest.param("  PYTHON ", id="padded-name"),
    ],
)
def test_set_skill_resolves_the_text_and_stores_the_level(
    session: Session, blank: Profile, text: str
) -> None:
    skill = set_skill(session, blank, text, 3, 2.5)

    assert skill.name == "Python"
    assert load_profile(session, "maya").skills == {75: SkillLevel(75, 3, 2.5)}


def test_set_skill_resolves_an_alias(session: Session, blank: Profile) -> None:
    assert set_skill(session, blank, "k8s", 1, 0).name == "Kubernetes"


def test_set_skill_replaces_the_previous_level(session: Session, blank: Profile) -> None:
    set_skill(session, blank, "Python", 1, 0)
    set_skill(session, blank, "Python", 4, 6)

    assert load_profile(session, "maya").skills == {75: SkillLevel(75, 4, 6)}


def test_set_skill_of_an_unknown_skill_suggests_names_and_writes_nothing(
    session: Session, blank: Profile
) -> None:
    with pytest.raises(UnknownSkillError) as failure:
        set_skill(session, blank, "Pythn", 3, 1)

    assert failure.value.suggestions == ("Python",)
    assert load_profile(session, "maya").skills == {}


def test_remove_skill_deletes_it_and_names_it(session: Session, blank: Profile) -> None:
    set_skill(session, blank, "Python", 3, 1)

    skill = remove_skill(session, blank, "python")

    assert skill.name == "Python"
    assert load_profile(session, "maya").skills == {}


def test_remove_skill_the_profile_lacks_raises_and_changes_nothing(
    session: Session, blank: Profile
) -> None:
    set_skill(session, blank, "Docker", 1, 1)

    with pytest.raises(ReceiptsError) as failure:
        remove_skill(session, blank, "Python")

    assert (failure.value.message, failure.value.hint) == ("maya has no Python skill.", None)
    assert list(load_profile(session, "maya").skills) == [session.graph.resolve("Docker").id]


def test_remove_skill_of_an_unknown_skill_raises(session: Session, blank: Profile) -> None:
    with pytest.raises(UnknownSkillError):
        remove_skill(session, blank, "Pythn")


def test_set_goal_resolves_a_template_alias(session: Session, blank: Profile) -> None:
    goal = set_goal(session, blank, "ai engineer")

    assert (goal.key, goal.title) == ("ai-engineer-python", "AI engineer (Python)")
    assert load_profile(session, "maya").goal == goal


def test_set_goal_replaces_the_previous_goal(session: Session, blank: Profile) -> None:
    set_goal(session, blank, "python-backend")
    goal = set_goal(session, blank, "stack:Kubernetes")

    assert load_profile(session, "maya").goal == goal


def test_set_goal_of_an_unknown_goal_keeps_the_old_one(session: Session, blank: Profile) -> None:
    kept = set_goal(session, blank, "python-backend")

    with pytest.raises(UnknownGoalError):
        set_goal(session, blank, "nonsense")

    assert load_profile(session, "maya").goal == kept


def test_set_daily_minutes_changes_only_the_budget(session: Session, blank: Profile) -> None:
    set_daily_minutes(session, blank, 45)

    changed = load_profile(session, "maya")
    assert (changed.daily_minutes, changed.experience_years) == (45, 5)
