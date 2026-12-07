import sqlite3
from pathlib import Path

import pytest

from receipts.domain.gap import GapOverrides
from receipts.store.store import Store
from tests.store.rows import read_rows

KUBERNETES, REDIS, GITHUB_ACTIONS = 88, 19, 1183


def test_a_profile_starts_with_no_overrides(store: Store) -> None:
    maya = store.profiles.create("maya", 5, 20, None)

    assert store.overrides.get(maya.id) == GapOverrides({}, frozenset())


def test_get_splits_additions_with_their_levels_from_removals(store: Store) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    store.overrides.set(maya.id, REDIS, "add", 2)
    store.overrides.set(maya.id, KUBERNETES, "add", 1)
    store.overrides.set(maya.id, GITHUB_ACTIONS, "remove", None)

    assert store.overrides.get(maya.id) == GapOverrides(
        {REDIS: 2, KUBERNETES: 1}, frozenset({GITHUB_ACTIONS})
    )


def test_set_replaces_the_override_of_the_same_skill(store: Store) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    store.overrides.set(maya.id, KUBERNETES, "add", 1)
    store.overrides.set(maya.id, KUBERNETES, "add", 3)
    store.overrides.set(maya.id, REDIS, "add", 2)
    store.overrides.set(maya.id, REDIS, "remove", None)

    assert store.overrides.get(maya.id) == GapOverrides({KUBERNETES: 3}, frozenset({REDIS}))


def test_set_keeps_the_level_only_for_an_addition(store: Store, tmp_path: Path) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    store.overrides.set(maya.id, REDIS, "remove", 3)
    store.overrides.set(maya.id, KUBERNETES, "add", 3)

    rows = read_rows(
        tmp_path, "SELECT skill_id, action, level FROM gap_overrides ORDER BY skill_id"
    )

    assert rows == [(REDIS, "remove", None), (KUBERNETES, "add", 3)]


def test_set_rejects_an_action_that_is_neither_add_nor_remove(store: Store) -> None:
    maya = store.profiles.create("maya", 5, 20, None)

    with pytest.raises(sqlite3.IntegrityError):
        store.overrides.set(maya.id, REDIS, "reset", 1)  # type: ignore[arg-type]  # bad on purpose


def test_clear_deletes_only_the_profiles_own_overrides(store: Store) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    sam = store.profiles.create("sam", 1, 30, None)
    store.overrides.set(maya.id, KUBERNETES, "add", 1)
    store.overrides.set(sam.id, REDIS, "remove", None)

    store.overrides.clear(maya.id)

    assert store.overrides.get(maya.id) == GapOverrides({}, frozenset())
    assert store.overrides.get(sam.id) == GapOverrides({}, frozenset({REDIS}))
