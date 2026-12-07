"""The hits that detectors found in a profile's repositories."""

import json
import sqlite3
from collections.abc import Collection, Iterable
from datetime import datetime

from receipts.domain.hits import Hit, StoredHit


def read_hit(row: sqlite3.Row) -> StoredHit:
    """Turn a `hits` row back into a stored hit."""
    return StoredHit(
        detector=row["detector"],
        commit_sha=row["commit_sha"],
        committed_at=datetime.fromisoformat(row["committed_at"]),
        path=row["path"],
        line_start=row["line_start"],
        line_end=row["line_end"],
        symbol=row["symbol"],
        excerpt=row["excerpt"],
        added=tuple(json.loads(row["added_lines"])),
        id=row["id"],
        repo_id=row["repo_id"],
    )


class Hits:
    """The `hits` table."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def save(self, repo_id: int, hits: Iterable[Hit]) -> int:
        """Insert the hits a repository doesn't have yet, and return how many rows that added."""
        with self._connection:
            return sum(
                self._connection.execute(
                    "INSERT OR IGNORE INTO hits (repo_id, detector, commit_sha, committed_at,"
                    " path, line_start, line_end, symbol, excerpt, added_lines)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        repo_id,
                        hit.detector,
                        hit.commit_sha,
                        hit.committed_at.isoformat(),
                        hit.path,
                        hit.line_start,
                        hit.line_end,
                        hit.symbol,
                        hit.excerpt,
                        json.dumps(hit.added),
                    ),
                ).rowcount
                for hit in hits
            )

    def list_for(self, profile_id: int, detectors: Collection[str]) -> list[StoredHit]:
        """Return the hits of the profile's repositories made by these detectors, by id."""
        marks = ", ".join("?" * len(detectors))  # only placeholders reach the query text
        rows = self._connection.execute(
            "SELECT hits.* FROM hits JOIN repos ON repos.id = hits.repo_id"  # noqa: S608
            f" WHERE repos.profile_id = ? AND hits.detector IN ({marks}) ORDER BY hits.id",
            (profile_id, *detectors),
        )
        return [read_hit(row) for row in rows]
