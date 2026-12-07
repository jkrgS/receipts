from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.errors import ReceiptsError
from receipts.service.profiles import list_profiles, load_profile, use_profile
from receipts.service.session import Session
from tests.service.maya import add_maya


def test_load_profile_returns_the_active_profile_with_its_goal_and_skills(
    session: Session, plain_folder: Path, maya: Profile
) -> None:
    add_maya(session, plain_folder)

    assert load_profile(session, None) == maya


def test_load_profile_by_handle_ignores_the_active_one(
    session: Session, plain_folder: Path, maya: Profile
) -> None:
    add_maya(session, plain_folder)
    session.store.profiles.create("sam", 1, 30, None)

    assert load_profile(session, "maya") == maya
    assert load_profile(session, "sam").handle == "sam"
    assert load_profile(session, None) == maya


@pytest.mark.usefixtures("stored_maya")
def test_load_profile_with_an_empty_handle_is_an_unknown_profile(session: Session) -> None:
    with pytest.raises(ReceiptsError) as failure:
        load_profile(session, "")

    assert failure.value.message == "No profile named ''."


def test_load_profile_before_any_profile_asks_for_init(session: Session) -> None:
    with pytest.raises(ReceiptsError) as failure:
        load_profile(session, None)

    assert (failure.value.message, failure.value.hint) == (
        "No profile yet.",
        "Run receipts init.",
    )


def test_load_profile_of_an_unknown_handle_points_at_the_list(session: Session) -> None:
    with pytest.raises(ReceiptsError) as failure:
        load_profile(session, "nobody")

    assert (failure.value.message, failure.value.hint) == (
        "No profile named 'nobody'.",
        "Run receipts profile list.",
    )


def test_load_profile_of_a_dangling_active_handle_names_it(session: Session) -> None:
    session.store.profiles.set_active("ghost")

    with pytest.raises(ReceiptsError, match="No profile named 'ghost'"):
        load_profile(session, None)


def test_list_profiles_orders_by_handle_and_names_the_active_one(
    session: Session, plain_folder: Path, maya: Profile
) -> None:
    add_maya(session, plain_folder)
    session.store.profiles.create("ada", 1, 30, None)

    profiles, active = list_profiles(session)

    assert profiles == [load_profile(session, "ada"), maya]
    assert active == "maya"


def test_list_profiles_is_empty_before_any_profile(session: Session) -> None:
    assert list_profiles(session) == ([], None)


def test_use_profile_makes_another_profile_active(session: Session, plain_folder: Path) -> None:
    add_maya(session, plain_folder)
    session.store.profiles.create("sam", 1, 30, None)

    use_profile(session, "sam")

    assert session.store.profiles.get_active_handle() == "sam"


def test_use_profile_of_an_unknown_handle_changes_nothing(
    session: Session, plain_folder: Path
) -> None:
    add_maya(session, plain_folder)

    with pytest.raises(ReceiptsError) as failure:
        use_profile(session, "nobody")

    assert (failure.value.message, failure.value.hint) == (
        "No profile named 'nobody'.",
        "Run receipts profile list.",
    )
    assert session.store.profiles.get_active_handle() == "maya"
