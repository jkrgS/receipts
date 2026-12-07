import sqlite3
from pathlib import Path

import pytest

from receipts.store.store import Store


def test_open_gives_a_migrated_store(tmp_path: Path) -> None:
    with Store.open(tmp_path / "receipts.db") as opened:
        assert opened.profiles.list_all() == []


def test_leaving_the_context_closes_the_connection(tmp_path: Path) -> None:
    with Store.open(tmp_path / "receipts.db") as opened:
        pass

    with pytest.raises(sqlite3.ProgrammingError):
        opened.profiles.list_all()


def test_close_closes_the_connection(tmp_path: Path) -> None:
    opened = Store.open(tmp_path / "receipts.db")

    opened.close()

    with pytest.raises(sqlite3.ProgrammingError):
        opened.profiles.list_all()
