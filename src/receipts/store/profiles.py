"""Profiles, their skills and the active profile."""

import sqlite3
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date

from receipts.domain.profile import SkillLevel
from receipts.store.db import now


@dataclass(frozen=True, slots=True)
class StoredProfile:
    """A profile row with its skills; the goal is only a key, which the catalog resolves."""

    id: int
    handle: str
    experience_years: float
    daily_minutes: int
    skills: Mapping[int, SkillLevel]
    goal_key: str | None


def _build(row: sqlite3.Row, skills: Iterable[sqlite3.Row]) -> StoredProfile:
    """Join a profile row with its skill rows."""
    levels = {
        entry["skill_id"]: SkillLevel(entry["skill_id"], entry["level"], entry["years"])
        for entry in skills
    }
    return StoredProfile(
        row["id"],
        row["handle"],
        row["experience_years"],
        row["daily_minutes"],
        levels,
        row["goal_key"],
    )


def _eta_key(profile_id: int) -> str:
    return f"eta:{profile_id}"


class Profiles:
    """The `profiles` and `profile_skills` tables, and the active profile's setting."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def create(
        self, handle: str, experience_years: float, daily_minutes: int, goal_key: str | None
    ) -> StoredProfile:
        """Insert a profile with no skills."""
        stamp = now()
        with self._connection:
            row = self._connection.execute(
                "INSERT INTO profiles (handle, experience_years, daily_minutes, goal_key,"
                " created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?) RETURNING id",
                (handle, experience_years, daily_minutes, goal_key, stamp, stamp),
            ).fetchone()
        return StoredProfile(row["id"], handle, experience_years, daily_minutes, {}, goal_key)

    def get(self, handle: str) -> StoredProfile | None:
        """Return the profile with this handle, or None."""
        row = self._connection.execute(
            "SELECT id, handle, experience_years, daily_minutes, goal_key FROM profiles"
            " WHERE handle = ?",
            (handle,),
        ).fetchone()
        if row is None:
            return None
        skills = self._connection.execute(
            "SELECT skill_id, level, years FROM profile_skills WHERE profile_id = ?"
            " ORDER BY skill_id",
            (row["id"],),
        )
        return _build(row, skills)

    def list_all(self) -> list[StoredProfile]:
        """Return every profile, by handle."""
        rows = self._connection.execute(
            "SELECT id, handle, experience_years, daily_minutes, goal_key FROM profiles"
            " ORDER BY handle"
        ).fetchall()
        skills: dict[int, list[sqlite3.Row]] = {row["id"]: [] for row in rows}
        for entry in self._connection.execute(
            "SELECT profile_id, skill_id, level, years FROM profile_skills ORDER BY skill_id"
        ):
            skills[entry["profile_id"]].append(entry)
        return [_build(row, skills[row["id"]]) for row in rows]

    def get_active_handle(self) -> str | None:
        """Return the handle of the active profile, or None before one is chosen."""
        row = self._connection.execute(
            "SELECT value FROM settings WHERE key = 'active_profile'"
        ).fetchone()
        return None if row is None else row["value"]

    def set_active(self, handle: str) -> None:
        """Make the profile with this handle the active one."""
        with self._connection:
            self._connection.execute(
                "INSERT INTO settings (key, value) VALUES ('active_profile', ?)"
                " ON CONFLICT (key) DO UPDATE SET value = excluded.value",
                (handle,),
            )

    def update(
        self,
        profile_id: int,
        *,
        experience_years: float | None = None,
        daily_minutes: int | None = None,
        goal_key: str | None = None,
    ) -> None:
        """Change the fields that are given and leave the others as they are."""
        with self._connection:
            self._connection.execute(
                "UPDATE profiles SET experience_years = COALESCE(?, experience_years),"
                " daily_minutes = COALESCE(?, daily_minutes), goal_key = COALESCE(?, goal_key),"
                " updated_at = ? WHERE id = ?",
                (experience_years, daily_minutes, goal_key, now(), profile_id),
            )

    def set_skill(self, profile_id: int, skill_id: int, level: int, years: float) -> None:
        """Insert a skill, or replace its level and years."""
        with self._connection:
            self._connection.execute(
                "INSERT INTO profile_skills (profile_id, skill_id, level, years)"
                " VALUES (?, ?, ?, ?) ON CONFLICT (profile_id, skill_id)"
                " DO UPDATE SET level = excluded.level, years = excluded.years",
                (profile_id, skill_id, level, years),
            )

    def remove_skill(self, profile_id: int, skill_id: int) -> bool:
        """Delete a skill and return whether the profile had it."""
        with self._connection:
            cursor = self._connection.execute(
                "DELETE FROM profile_skills WHERE profile_id = ? AND skill_id = ?",
                (profile_id, skill_id),
            )
        return cursor.rowcount > 0

    def get_last_eta(self, profile_id: int) -> date | None:
        """Return the ETA that `status` last showed for the profile, or None."""
        row = self._connection.execute(
            "SELECT value FROM settings WHERE key = ?", (_eta_key(profile_id),)
        ).fetchone()
        return None if row is None else date.fromisoformat(row["value"])

    def set_last_eta(self, profile_id: int, eta: date | None) -> None:
        """Remember the ETA `status` showed; None forgets it."""
        key = _eta_key(profile_id)
        with self._connection:
            if eta is None:
                self._connection.execute("DELETE FROM settings WHERE key = ?", (key,))
            else:
                self._connection.execute(
                    "INSERT INTO settings (key, value) VALUES (?, ?)"
                    " ON CONFLICT (key) DO UPDATE SET value = excluded.value",
                    (key, eta.isoformat()),
                )
