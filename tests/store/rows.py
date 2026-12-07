"""Helper the store tests share: read rows through a second connection to the same file."""

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any


def read_rows(tmp_path: Path, sql: str, *params: object) -> list[tuple[Any, ...]]:
    """Run a query on the `store` fixture's database and return its rows as tuples."""
    with closing(sqlite3.connect(tmp_path / "receipts.db")) as connection:
        return [tuple(row) for row in connection.execute(sql, params)]
