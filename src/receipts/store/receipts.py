"""Receipts: each step's proof, with the hits that back it."""

import sqlite3
from collections.abc import Sequence
from datetime import datetime

from receipts.domain.hits import StoredHit
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus, Receipt
from receipts.store.db import now
from receipts.store.hits import read_hit


def _read_receipt(row: sqlite3.Row) -> Receipt:
    """Turn a `receipts` row into a receipt."""
    return Receipt(
        id=row["id"],
        profile_id=row["profile_id"],
        step_key=row["step_key"],
        skill_id=row["skill_id"],
        level=row["level"],
        proof=Proof(row["proof"]),
        repo_id=row["repo_id"],
        commit_sha=row["commit_sha"],
        exam_status=ExamStatus(row["exam_status"]),
        exam_note=row["exam_note"],
        skipped_reason=row["skipped_reason"],
        verdict_json=row["verdict_json"],
        defense_json=row["defense_json"],
        created_at=datetime.fromisoformat(row["created_at"]),
        updated_at=datetime.fromisoformat(row["updated_at"]),
    )


class Receipts:
    """The `receipts` and `receipt_hits` tables."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def list_for(self, profile_id: int) -> dict[str, Receipt]:
        """Return the profile's receipts by step key."""
        rows = self._connection.execute(
            "SELECT * FROM receipts WHERE profile_id = ? ORDER BY id", (profile_id,)
        )
        return {row["step_key"]: _read_receipt(row) for row in rows}

    def save(self, receipt: Receipt, hit_ids: Sequence[int] | None = None) -> Receipt:
        """Insert the receipt or update its step's row, and return it as stored.

        With `hit_ids`, the row's links become exactly those hits; `None` keeps the links it has.
        """
        stamp = now()
        with self._connection:
            row = self._connection.execute(
                "INSERT INTO receipts (profile_id, step_key, skill_id, level, proof, repo_id,"
                " commit_sha, exam_status, exam_note, verdict_json, defense_json, skipped_reason,"
                " created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
                " ON CONFLICT (profile_id, step_key) DO UPDATE SET skill_id = excluded.skill_id,"
                " level = excluded.level, proof = excluded.proof, repo_id = excluded.repo_id,"
                " commit_sha = excluded.commit_sha, exam_status = excluded.exam_status,"
                " exam_note = excluded.exam_note, verdict_json = excluded.verdict_json,"
                " defense_json = excluded.defense_json, skipped_reason = excluded.skipped_reason,"
                " updated_at = excluded.updated_at RETURNING *",
                (
                    receipt.profile_id,
                    receipt.step_key,
                    receipt.skill_id,
                    receipt.level,
                    receipt.proof.value,
                    receipt.repo_id,
                    receipt.commit_sha,
                    receipt.exam_status.value,
                    receipt.exam_note,
                    receipt.verdict_json,
                    receipt.defense_json,
                    receipt.skipped_reason,
                    stamp,
                    stamp,
                ),
            ).fetchone()
            if hit_ids is not None:
                self._connection.execute(
                    "DELETE FROM receipt_hits WHERE receipt_id = ?", (row["id"],)
                )
                self._connection.executemany(
                    "INSERT INTO receipt_hits (receipt_id, hit_id) VALUES (?, ?)",
                    [(row["id"], hit_id) for hit_id in hit_ids],
                )
        return _read_receipt(row)

    def list_hits(self, receipt_id: int) -> list[StoredHit]:
        """Return the hits linked to a receipt, by id."""
        rows = self._connection.execute(
            "SELECT hits.* FROM hits"
            " JOIN receipt_hits ON receipt_hits.hit_id = hits.id"
            " WHERE receipt_hits.receipt_id = ? ORDER BY hits.id",
            (receipt_id,),
        )
        return [read_hit(row) for row in rows]
