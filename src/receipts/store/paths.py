"""Learning paths, saved as numbered revisions."""

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime

from receipts.domain.path import LearningPath
from receipts.domain.replan import PlanInputs
from receipts.store.db import now


@dataclass(frozen=True, slots=True)
class StoredStep:
    """A step as stored: its key and sizes, not its text, which the catalog holds."""

    key: str
    skill_id: int
    level: int
    minutes: int
    depends_on: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class StoredPath:
    """One revision of a profile's path, with the inputs it was planned from."""

    revision: int
    fingerprint: str
    reason: str
    created_at: datetime
    inputs: PlanInputs
    steps: tuple[StoredStep, ...]


class Paths:
    """The `paths` and `path_steps` tables."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def save(
        self, profile_id: int, path: LearningPath, inputs: PlanInputs, reason: str
    ) -> StoredPath:
        """Save a path as the profile's next revision, with its steps, in one transaction."""
        steps = tuple(
            StoredStep(
                step.key,
                step.template.skill_id,
                step.template.level,
                step.minutes,
                step.depends_on,
            )
            for step in path.steps
        )
        fingerprint = inputs.fingerprint()
        with self._connection:
            row = self._connection.execute(
                "INSERT INTO paths (profile_id, revision, fingerprint, reason, created_at, inputs)"
                " VALUES (?, (SELECT COALESCE(MAX(revision), 0) + 1 FROM paths"
                " WHERE profile_id = ?), ?, ?, ?, ?) RETURNING id, revision, created_at",
                (profile_id, profile_id, fingerprint, reason, now(), inputs.to_json()),
            ).fetchone()
            self._connection.executemany(
                "INSERT INTO path_steps (path_id, position, step_key, skill_id, level, minutes,"
                " depends_on) VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    (row["id"], position, *_dump_step(step))
                    for position, step in enumerate(steps, start=1)
                ],
            )
        return StoredPath(
            row["revision"],
            fingerprint,
            reason,
            datetime.fromisoformat(row["created_at"]),
            inputs,
            steps,
        )

    def get_current(self, profile_id: int) -> StoredPath | None:
        """Return the profile's highest revision, or None before the first."""
        row = self._connection.execute(
            "SELECT id, revision, fingerprint, reason, created_at, inputs FROM paths"
            " WHERE profile_id = ? ORDER BY revision DESC LIMIT 1",
            (profile_id,),
        ).fetchone()
        return None if row is None else self._load(row)

    def get_revision(self, profile_id: int, revision: int) -> StoredPath | None:
        """Return one revision of the profile's path, or None."""
        row = self._connection.execute(
            "SELECT id, revision, fingerprint, reason, created_at, inputs FROM paths"
            " WHERE profile_id = ? AND revision = ?",
            (profile_id, revision),
        ).fetchone()
        return None if row is None else self._load(row)

    def _load(self, row: sqlite3.Row) -> StoredPath:
        """Join a path row with its steps, by position."""
        steps = self._connection.execute(
            "SELECT step_key, skill_id, level, minutes, depends_on FROM path_steps"
            " WHERE path_id = ? ORDER BY position",
            (row["id"],),
        )
        return StoredPath(
            row["revision"],
            row["fingerprint"],
            row["reason"],
            datetime.fromisoformat(row["created_at"]),
            PlanInputs.from_json(row["inputs"]),
            tuple(
                StoredStep(
                    entry["step_key"],
                    entry["skill_id"],
                    entry["level"],
                    entry["minutes"],
                    tuple(json.loads(entry["depends_on"])),
                )
                for entry in steps
            ),
        )


def _dump_step(step: StoredStep) -> tuple[str, int, int, int, str]:
    """Return a step's columns after its position."""
    return step.key, step.skill_id, step.level, step.minutes, json.dumps(step.depends_on)
