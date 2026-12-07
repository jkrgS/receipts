import sqlite3
from pathlib import Path

import pytest

from receipts.domain.profile import SkillLevel
from receipts.store import profiles
from receipts.store.profiles import StoredProfile
from receipts.store.store import Store
from tests.store.rows import read_rows

STAMP = "2027-01-01T00:00:00+00:00"


def test_create_returns_a_profile_with_no_skills(store: Store) -> None:
    created = store.profiles.create("maya", 5, 20, "python-backend")

    assert created == StoredProfile(created.id, "maya", 5, 20, {}, "python-backend")


def test_get_returns_what_create_returned(store: Store) -> None:
    created = store.profiles.create("maya", 5.5, 20, None)

    assert store.profiles.get("maya") == created


def test_get_of_an_unknown_handle_is_none(store: Store) -> None:
    assert store.profiles.get("nobody") is None


def test_create_of_a_taken_handle_raises(store: Store) -> None:
    store.profiles.create("maya", 5, 20, None)

    with pytest.raises(sqlite3.IntegrityError):
        store.profiles.create("maya", 1, 30, None)


def test_create_rejects_daily_minutes_of_zero(store: Store) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        store.profiles.create("maya", 5, 0, None)


def test_list_all_orders_profiles_by_handle_with_their_skills(store: Store) -> None:
    sam = store.profiles.create("sam", 1, 30, None)
    maya = store.profiles.create("maya", 5, 20, "python-backend")
    store.profiles.set_skill(maya.id, 9, 3, 4)
    store.profiles.set_skill(maya.id, 2, 4, 1.5)
    store.profiles.set_skill(sam.id, 5, 1, 0)

    assert store.profiles.list_all() == [
        StoredProfile(
            maya.id,
            "maya",
            5,
            20,
            {2: SkillLevel(2, 4, 1.5), 9: SkillLevel(9, 3, 4)},
            "python-backend",
        ),
        StoredProfile(sam.id, "sam", 1, 30, {5: SkillLevel(5, 1, 0)}, None),
    ]


def test_list_all_is_empty_before_any_profile(store: Store) -> None:
    assert store.profiles.list_all() == []


def test_the_active_handle_is_none_until_one_is_set(store: Store) -> None:
    assert store.profiles.get_active_handle() is None


def test_set_active_replaces_the_previous_handle(store: Store) -> None:
    store.profiles.set_active("maya")
    store.profiles.set_active("sam")

    assert store.profiles.get_active_handle() == "sam"


def test_update_changes_only_the_given_fields(store: Store) -> None:
    created = store.profiles.create("maya", 5, 20, "python-backend")

    store.profiles.update(created.id, daily_minutes=45)

    assert store.profiles.get("maya") == StoredProfile(
        created.id, "maya", 5, 45, {}, "python-backend"
    )


def test_update_can_set_each_field(store: Store) -> None:
    created = store.profiles.create("maya", 5, 20, None)

    store.profiles.update(created.id, experience_years=6.5, goal_key="ai-engineer-python")

    assert store.profiles.get("maya") == StoredProfile(
        created.id, "maya", 6.5, 20, {}, "ai-engineer-python"
    )


def test_update_sets_updated_at_and_keeps_created_at(
    store: Store, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    created = store.profiles.create("maya", 5, 20, None)
    monkeypatch.setattr(profiles, "now", lambda: STAMP)

    store.profiles.update(created.id, daily_minutes=45)

    [(created_at, updated_at)] = read_rows(
        tmp_path, "SELECT created_at, updated_at FROM profiles WHERE handle = ?", "maya"
    )
    assert updated_at == STAMP
    assert created_at != STAMP


def test_set_skill_inserts_and_then_replaces(store: Store) -> None:
    created = store.profiles.create("maya", 5, 20, None)

    store.profiles.set_skill(created.id, 75, 1, 0.5)
    store.profiles.set_skill(created.id, 75, 3, 2)

    assert store.profiles.get("maya") == StoredProfile(
        created.id, "maya", 5, 20, {75: SkillLevel(75, 3, 2)}, None
    )


@pytest.mark.parametrize("level", [pytest.param(0, id="zero"), pytest.param(6, id="six")])
def test_set_skill_rejects_a_level_outside_one_to_five(store: Store, level: int) -> None:
    created = store.profiles.create("maya", 5, 20, None)

    with pytest.raises(sqlite3.IntegrityError):
        store.profiles.set_skill(created.id, 75, level, 0)


def test_remove_skill_reports_whether_the_profile_had_it(store: Store) -> None:
    created = store.profiles.create("maya", 5, 20, None)
    store.profiles.set_skill(created.id, 75, 3, 2)

    assert store.profiles.remove_skill(created.id, 75) is True
    assert store.profiles.remove_skill(created.id, 75) is False
    assert store.profiles.get("maya") == StoredProfile(created.id, "maya", 5, 20, {}, None)
