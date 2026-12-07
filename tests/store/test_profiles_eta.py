from datetime import date
from pathlib import Path

from receipts.store.store import Store
from tests.store.rows import read_rows


def test_a_profile_has_no_last_eta_until_one_is_set(store: Store) -> None:
    maya = store.profiles.create("maya", 5, 20, None)

    assert store.profiles.get_last_eta(maya.id) is None


def test_the_last_eta_round_trips_and_is_kept_as_an_iso_date_in_settings(
    store: Store, tmp_path: Path
) -> None:
    maya = store.profiles.create("maya", 5, 20, None)

    store.profiles.set_last_eta(maya.id, date(2027, 1, 11))

    assert store.profiles.get_last_eta(maya.id) == date(2027, 1, 11)
    assert read_rows(tmp_path, "SELECT key, value FROM settings WHERE key LIKE 'eta:%'") == [
        (f"eta:{maya.id}", "2027-01-11")
    ]


def test_setting_the_last_eta_again_replaces_it(store: Store) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    store.profiles.set_last_eta(maya.id, date(2027, 1, 11))

    store.profiles.set_last_eta(maya.id, date(2027, 1, 7))

    assert store.profiles.get_last_eta(maya.id) == date(2027, 1, 7)


def test_setting_none_deletes_the_key(store: Store, tmp_path: Path) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    store.profiles.set_last_eta(maya.id, date(2027, 1, 11))

    store.profiles.set_last_eta(maya.id, None)

    assert store.profiles.get_last_eta(maya.id) is None
    assert read_rows(tmp_path, "SELECT key FROM settings WHERE key LIKE 'eta:%'") == []


def test_setting_none_when_there_is_no_key_is_fine(store: Store) -> None:
    maya = store.profiles.create("maya", 5, 20, None)

    store.profiles.set_last_eta(maya.id, None)

    assert store.profiles.get_last_eta(maya.id) is None


def test_each_profile_keeps_its_own_last_eta(store: Store) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    sam = store.profiles.create("sam", 1, 30, None)

    store.profiles.set_last_eta(maya.id, date(2027, 1, 11))

    assert store.profiles.get_last_eta(sam.id) is None
