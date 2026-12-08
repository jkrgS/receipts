from pathlib import Path

import pytest

from receipts.domain.catalog import UnknownGoalError
from receipts.domain.own_goals import own_goal
from receipts.domain.profile import Profile
from receipts.errors import ReceiptsError
from receipts.service.profiles import create_profile, load_profile, set_goal
from receipts.service.session import Session
from tests.service.readers import FASTAPI_REDIS


def test_a_missing_own_goal_raises_the_error_that_names_both_commands(
    session: Session, stored_maya: Profile
) -> None:
    session.store.profiles.update(stored_maya.id, goal_key="own:gone-000000")

    with pytest.raises(ReceiptsError) as failure:
        load_profile(session, "maya")

    assert failure.value.message == "maya's goal is missing."
    assert failure.value.hint == (
        "Run receipts profile goal set GOAL or receipts profile goal describe TEXT."
    )


def test_a_stored_own_goal_loads_with_the_profile(session: Session, stored_maya: Profile) -> None:
    goal = own_goal(FASTAPI_REDIS, {430: 3, 19: 2})
    session.store.own_goals.save(stored_maya.id, goal)
    session.store.profiles.update(stored_maya.id, goal_key=goal.key)

    assert load_profile(session, "maya").goal == goal


def test_another_profiles_own_goal_is_not_found(session: Session, stored_maya: Profile) -> None:
    goal = own_goal(FASTAPI_REDIS, {430: 3})
    sam = session.store.profiles.create("sam", 1, 30, goal.key)
    session.store.own_goals.save(stored_maya.id, goal)

    with pytest.raises(ReceiptsError) as failure:
        load_profile(session, sam.handle)

    assert failure.value.message == "sam's goal is missing."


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
