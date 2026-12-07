import sqlite3
from pathlib import Path

import pytest

from receipts.domain.profile import RepoLink
from receipts.store.store import Store
from tests.store.rows import read_rows

SHA = "a" * 40
LATER = "b" * 40


def test_link_returns_the_repository_with_no_cursor(store: Store, home: Path) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    root = home / "code" / "practice"

    link = store.repos.link(maya.id, root, SHA, "https://example.com/maya/practice.git")

    assert link == RepoLink(
        link.id, maya.id, root, SHA, None, "https://example.com/maya/practice.git"
    )


def test_link_stores_a_root_inside_home_as_a_tilde_path(
    store: Store, home: Path, tmp_path: Path
) -> None:
    maya = store.profiles.create("maya", 5, 20, None)

    store.repos.link(maya.id, home / "code" / "practice", None, None)

    assert read_rows(tmp_path, "SELECT root FROM repos") == [("~/code/practice",)]


def test_list_for_expands_the_tilde_on_read(store: Store, home: Path) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    link = store.repos.link(maya.id, home / "code" / "practice", SHA, None)

    assert store.repos.list_for(maya.id) == [link]
    assert link.root == home / "code" / "practice"


@pytest.mark.usefixtures("home")
def test_link_keeps_a_root_outside_home_as_it_is(store: Store, tmp_path: Path) -> None:
    maya = store.profiles.create("maya", 5, 20, None)

    store.repos.link(maya.id, Path("/opt/practice"), None, None)

    assert read_rows(tmp_path, "SELECT root FROM repos") == [("/opt/practice",)]
    assert [link.root for link in store.repos.list_for(maya.id)] == [Path("/opt/practice")]


def test_list_for_orders_by_root_and_skips_other_profiles(store: Store, home: Path) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    sam = store.profiles.create("sam", 1, 30, None)
    store.repos.link(maya.id, home / "b", None, None)
    store.repos.link(maya.id, Path("/zzz/a"), None, None)
    store.repos.link(maya.id, home / "a", None, None)
    store.repos.link(sam.id, home / "c", None, None)

    assert [link.root for link in store.repos.list_for(maya.id)] == [
        home / "a",
        home / "b",
        Path("/zzz/a"),
    ]


def test_set_cursor_records_the_last_scanned_commit(store: Store, home: Path) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    link = store.repos.link(maya.id, home / "code", SHA, None)

    store.repos.set_cursor(link.id, LATER)

    [stored] = store.repos.list_for(maya.id)
    assert (stored.baseline_sha, stored.cursor_sha) == (SHA, LATER)


def test_link_of_the_same_root_twice_raises(store: Store, home: Path) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    store.repos.link(maya.id, home / "code", None, None)

    with pytest.raises(sqlite3.IntegrityError):
        store.repos.link(maya.id, home / "code", None, None)


def test_two_profiles_may_link_the_same_root(store: Store, home: Path) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    sam = store.profiles.create("sam", 1, 30, None)

    store.repos.link(maya.id, home / "code", None, None)
    store.repos.link(sam.id, home / "code", None, None)

    assert len(store.repos.list_for(sam.id)) == 1
