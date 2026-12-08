import sqlite3
from pathlib import Path

import pytest

from receipts.domain.own_goals import own_goal
from receipts.domain.profile import GoalKind
from receipts.store.store import Store
from tests.store.rows import read_rows

SLACK = "a Slack bot that summarizes threads"


def test_get_of_an_unknown_key_is_none(store: Store) -> None:
    maya = store.profiles.create("maya", 5, 20, None)

    assert store.own_goals.get(maya.id, "own:missing-000000") is None


def test_save_then_get_keeps_the_targets_in_order(store: Store) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    goal = own_goal(SLACK, {430: 2, 75: 3, 19: 1})

    store.own_goals.save(maya.id, goal)
    found = store.own_goals.get(maya.id, goal.key)

    assert found == goal
    assert found is not None
    assert found.kind is GoalKind.PROJECT
    assert list(found.targets.items()) == [(430, 2), (75, 3), (19, 1)]


def test_save_replaces_the_goal_of_the_same_key(store: Store, tmp_path: Path) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    store.own_goals.save(maya.id, own_goal(SLACK, {75: 2}))

    store.own_goals.save(maya.id, own_goal(SLACK, {19: 3, 75: 1}))

    found = store.own_goals.get(maya.id, own_goal(SLACK, {}).key)
    assert found is not None
    assert list(found.targets.items()) == [(19, 3), (75, 1)]
    assert read_rows(tmp_path, "SELECT COUNT(*) FROM own_goals") == [(1,)]


def test_save_stamps_created_at_with_the_current_time(store: Store, tmp_path: Path) -> None:
    maya = store.profiles.create("maya", 5, 20, None)

    store.own_goals.save(maya.id, own_goal(SLACK, {75: 2}))

    [(stamp,)] = read_rows(tmp_path, "SELECT created_at FROM own_goals")
    assert stamp.endswith("+00:00")


def test_goals_belong_to_their_profile(store: Store) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    sam = store.profiles.create("sam", 1, 30, None)
    goal = own_goal(SLACK, {75: 2})
    store.own_goals.save(maya.id, goal)

    assert store.own_goals.get(sam.id, goal.key) is None


def test_save_for_a_missing_profile_is_refused(store: Store) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        store.own_goals.save(99, own_goal(SLACK, {75: 2}))
