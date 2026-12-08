from pathlib import Path

import pytest

from receipts.domain.catalog import UnknownGoalError
from receipts.domain.own_goals import own_goal
from receipts.domain.profile import Profile
from receipts.errors import ReceiptsError
from receipts.service.planning import require_goal
from receipts.service.profiles import create_profile, load_profile, set_goal
from receipts.service.session import Session
from tests.service.readers import FASTAPI_REDIS


def test_a_missing_own_goal_loads_the_profile_with_no_goal(
    session: Session, stored_maya: Profile
) -> None:
    session.store.profiles.update(stored_maya.id, goal_key="own:gone-000000")

    profile = load_profile(session, "maya")

    assert profile.goal is None
    assert profile.handle == "maya"
    assert profile.skills == stored_maya.skills


def test_goal_set_gives_a_profile_with_a_missing_own_goal_a_new_goal(
    session: Session, stored_maya: Profile
) -> None:
    session.store.profiles.update(stored_maya.id, goal_key="own:gone-000000")
    profile = load_profile(session, "maya")

    goal = set_goal(session, profile, "ai engineer")

    assert goal.key == "ai-engineer-python"
    assert load_profile(session, "maya").goal == goal


def test_commands_that_need_a_goal_say_so_when_the_own_goal_is_missing(
    session: Session, stored_maya: Profile
) -> None:
    session.store.profiles.update(stored_maya.id, goal_key="own:gone-000000")

    with pytest.raises(ReceiptsError) as failure:
        require_goal(load_profile(session, "maya"))

    assert failure.value.message == "maya has no goal yet."


def test_a_stored_own_goal_loads_with_the_profile(session: Session, stored_maya: Profile) -> None:
    goal = own_goal(FASTAPI_REDIS, {430: 3, 19: 2})
    session.store.own_goals.save(stored_maya.id, goal)
    session.store.profiles.update(stored_maya.id, goal_key=goal.key)

    assert load_profile(session, "maya").goal == goal


def test_another_profiles_own_goal_is_not_found(session: Session, stored_maya: Profile) -> None:
    goal = own_goal(FASTAPI_REDIS, {430: 3})
    sam = session.store.profiles.create("sam", 1, 30, goal.key)
    session.store.own_goals.save(stored_maya.id, goal)

    assert load_profile(session, sam.handle).goal is None


def test_an_own_key_typed_to_goal_set_is_an_unknown_goal(
    session: Session, stored_maya: Profile
) -> None:
    goal = own_goal(FASTAPI_REDIS, {430: 3})
    session.store.own_goals.save(stored_maya.id, goal)

    with pytest.raises(UnknownGoalError):
        set_goal(session, stored_maya, goal.key)


def test_an_own_key_typed_to_init_is_an_unknown_goal(session: Session, plain_folder: Path) -> None:
    with pytest.raises(UnknownGoalError):
        create_profile(
            session,
            "sam",
            years=1,
            daily_minutes=30,
            goal_text=own_goal(FASTAPI_REDIS, {430: 3}).key,
            here=plain_folder,
        )
