"""Goals the learner described in their own words, kept with the targets they were read as."""

import json
import sqlite3

from receipts.domain.profile import Goal, GoalKind
from receipts.store.db import now


class OwnGoals:
    """The `own_goals` table."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def save(self, profile_id: int, goal: Goal) -> None:
        """Insert the goal, or replace the profile's goal of the same key."""
        targets = json.dumps([[skill_id, level] for skill_id, level in goal.targets.items()])
        with self._connection:
            self._connection.execute(
                "INSERT INTO own_goals (profile_id, key, title, targets, created_at)"
                " VALUES (?, ?, ?, ?, ?) ON CONFLICT (profile_id, key) DO UPDATE SET"
                " title = excluded.title, targets = excluded.targets,"
                " created_at = excluded.created_at",
                (profile_id, goal.key, goal.title, targets, now()),
            )

    def get(self, profile_id: int, key: str) -> Goal | None:
        """Return the profile's goal of this key, or None when there is none."""
        row = self._connection.execute(
            "SELECT title, targets FROM own_goals WHERE profile_id = ? AND key = ?",
            (profile_id, key),
        ).fetchone()
        if row is None:
            return None
        return Goal(GoalKind.PROJECT, key, row["title"], dict(json.loads(row["targets"])))
