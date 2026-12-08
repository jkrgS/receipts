"""The store: one connection and one object per table."""

import sqlite3
from pathlib import Path
from types import TracebackType
from typing import Self

from receipts.store.db import connect
from receipts.store.hits import Hits
from receipts.store.overrides import Overrides
from receipts.store.own_goals import OwnGoals
from receipts.store.paths import Paths
from receipts.store.profiles import Profiles
from receipts.store.receipts import Receipts
from receipts.store.repos import Repos


class Store:
    """Typed reads and writes, grouped by table; closing it closes the connection."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection
        self.profiles = Profiles(connection)
        self.overrides = Overrides(connection)
        self.repos = Repos(connection)
        self.paths = Paths(connection)
        self.hits = Hits(connection)
        self.receipts = Receipts(connection)
        self.own_goals = OwnGoals(connection)

    @classmethod
    def open(cls, path: Path) -> Self:
        """Open the database at `path`, migrated to the latest schema."""
        return cls(connect(path))

    def close(self) -> None:
        """Close the connection."""
        self._connection.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()
