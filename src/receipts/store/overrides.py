"""The skills a profile added to or removed from its goal."""

import sqlite3
from typing import Literal

from receipts.domain.gap import GapOverrides


class Overrides:
    """The `gap_overrides` table."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def get(self, profile_id: int) -> GapOverrides:
        """Return the profile's overrides."""
        rows = self._connection.execute(
            "SELECT skill_id, action, level FROM gap_overrides WHERE profile_id = ?"
            " ORDER BY skill_id",
            (profile_id,),
        ).fetchall()
        return GapOverrides(
            added={row["skill_id"]: row["level"] for row in rows if row["action"] == "add"},
            removed=frozenset(row["skill_id"] for row in rows if row["action"] == "remove"),
        )

    def set(
        self, profile_id: int, skill_id: int, action: Literal["add", "remove"], level: int | None
    ) -> None:
        """Insert an override, or replace the skill's; only an addition keeps its level."""
        with self._connection:
            self._connection.execute(
                "INSERT INTO gap_overrides (profile_id, skill_id, action, level)"
                " VALUES (?, ?, ?, ?) ON CONFLICT (profile_id, skill_id)"
                " DO UPDATE SET action = excluded.action, level = excluded.level",
                (profile_id, skill_id, action, level if action == "add" else None),
            )

    def clear(self, profile_id: int) -> None:
        """Delete every override of the profile."""
        with self._connection:
            self._connection.execute(
                "DELETE FROM gap_overrides WHERE profile_id = ?", (profile_id,)
            )
