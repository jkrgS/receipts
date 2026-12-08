import sqlite3
from datetime import UTC, datetime
from pathlib import Path

import pytest

from receipts.store import db
from receipts.store.db import connect, now

TABLES = {
    "settings",
    "profiles",
    "profile_skills",
    "gap_overrides",
    "repos",
    "hits",
    "paths",
    "path_steps",
    "receipts",
    "receipt_hits",
    "own_goals",
}


def list_tables(connection: sqlite3.Connection) -> set[str]:
    """Return the names of the user tables."""
    rows = connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    return {row[0] for row in rows}


def test_connect_creates_the_folder_and_the_v2_schema(tmp_path: Path) -> None:
    connection = connect(tmp_path / "nested" / "receipts.db")

    assert list_tables(connection) == TABLES
    assert connection.execute("PRAGMA user_version").fetchone()[0] == 2
    connection.close()


def test_a_v1_database_gains_own_goals_and_keeps_its_rows(tmp_path: Path) -> None:
    old = sqlite3.connect(tmp_path / "receipts.db")
    old.executescript(f"{db.SCHEMA_V1} PRAGMA user_version = 1;")
    with old:
        old.execute(
            "INSERT INTO profiles (handle, goal_key, created_at, updated_at)"
            " VALUES ('maya', 'python-backend', 'then', 'then')"
        )
        old.execute("INSERT INTO settings (key, value) VALUES ('active_profile', 'maya')")
    old.close()

    migrated = connect(tmp_path / "receipts.db")

    assert migrated.execute("PRAGMA user_version").fetchone()[0] == 2
    assert migrated.execute("SELECT handle, goal_key FROM profiles").fetchall()[0][:] == (
        "maya",
        "python-backend",
    )
    assert migrated.execute("SELECT value FROM settings").fetchone()[0] == "maya"
    assert migrated.execute("SELECT COUNT(*) FROM own_goals").fetchone()[0] == 0
    migrated.close()


def test_connect_turns_on_foreign_keys_and_named_columns(tmp_path: Path) -> None:
    connection = connect(tmp_path / "receipts.db")

    assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert connection.row_factory is sqlite3.Row
    connection.close()


def test_connect_keeps_the_data_of_an_up_to_date_database(tmp_path: Path) -> None:
    first = connect(tmp_path / "receipts.db")
    with first:
        first.execute("INSERT INTO settings (key, value) VALUES ('active_profile', 'maya')")
    first.close()

    second = connect(tmp_path / "receipts.db")

    assert second.execute("SELECT value FROM settings").fetchone()[0] == "maya"
    second.close()


def test_connect_applies_only_the_pending_migrations(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    connect(tmp_path / "receipts.db").close()
    monkeypatch.setattr(db, "MIGRATIONS", (*db.MIGRATIONS, "CREATE TABLE extra (x INTEGER);"))

    connection = connect(tmp_path / "receipts.db")

    assert list_tables(connection) == {*TABLES, "extra"}
    assert connection.execute("PRAGMA user_version").fetchone()[0] == 3
    connection.close()


def test_a_failing_migration_leaves_no_trace_and_no_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    connect(tmp_path / "receipts.db").close()
    broken = "CREATE TABLE extra (x INTEGER); INSERT INTO missing VALUES (1);"
    monkeypatch.setattr(db, "MIGRATIONS", (*db.MIGRATIONS, broken))

    # The failure keeps the connection's frame alive, so only an explicit close frees the lock.
    with pytest.raises(sqlite3.OperationalError) as failure:
        connect(tmp_path / "receipts.db")

    other = sqlite3.connect(tmp_path / "receipts.db", timeout=0)
    other.execute("BEGIN IMMEDIATE")
    assert list_tables(other) == TABLES
    assert other.execute("PRAGMA user_version").fetchone()[0] == 2
    assert "no such table: missing" in str(failure.value)
    other.close()


def test_now_is_utc_iso_text_to_the_second() -> None:
    before = datetime.now(UTC).replace(microsecond=0)
    stamp = now()
    after = datetime.now(UTC)

    parsed = datetime.fromisoformat(stamp)
    assert parsed.microsecond == 0
    assert before <= parsed <= after
    assert stamp.endswith("+00:00")
