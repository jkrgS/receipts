import sqlite3
from datetime import date
from pathlib import Path

import pytest

from receipts.catalog.loader import load_catalog, load_graph
from receipts.service.session import Session, open_session
from receipts.settings import Settings
from receipts.store.store import Store

TODAY = date(2026, 12, 7)


def test_open_session_gives_the_store_the_packaged_data_and_today(tmp_path: Path) -> None:
    settings = Settings.from_env({"RECEIPTS_HOME": str(tmp_path / "data")})

    with open_session(settings, TODAY) as session:
        assert session.store.profiles.list_all() == []
        assert session.graph is load_graph()
        assert session.catalog is load_catalog()
        assert session.settings is settings
        assert session.today == TODAY

    assert (tmp_path / "data" / "receipts.db").is_file()


def test_open_session_closes_the_store_afterwards(tmp_path: Path) -> None:
    settings = Settings.from_env({"RECEIPTS_HOME": str(tmp_path)})

    with open_session(settings, TODAY) as session:
        pass

    with pytest.raises(sqlite3.ProgrammingError):
        session.store.profiles.list_all()


def test_open_session_closes_the_store_when_the_block_fails(tmp_path: Path) -> None:
    settings = Settings.from_env({"RECEIPTS_HOME": str(tmp_path)})

    with pytest.raises(RuntimeError), open_session(settings, TODAY) as session:
        raise RuntimeError("boom")

    with pytest.raises(sqlite3.ProgrammingError):
        session.store.profiles.list_all()


def test_the_session_fixture_wraps_the_store_fixture(session: Session, store: Store) -> None:
    assert session.store is store
    assert session.today == TODAY
