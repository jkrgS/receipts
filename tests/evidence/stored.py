"""Stored hits for the matching tests, built with only the fields that matter."""

from datetime import UTC, datetime

from receipts.domain.hits import StoredHit


def make_hit(
    hit_id: int,
    detector: str = "python.typed_functions",
    *,
    symbol: str = "f",
    path: str = "a.py",
    line_start: int = 1,
    minute: int = 0,
    repo_id: int = 1,
) -> StoredHit:
    """Build a stored hit committed `minute` minutes after 09:00 on 2026-12-07."""
    return StoredHit(
        detector=detector,
        commit_sha=f"{hit_id:040x}",
        committed_at=datetime(2026, 12, 7, 9, minute, tzinfo=UTC),
        path=path,
        line_start=line_start,
        line_end=line_start + 1,
        symbol=symbol,
        excerpt="code",
        added=(line_start,),
        id=hit_id,
        repo_id=repo_id,
    )


def ids(hits: tuple[StoredHit, ...] | None) -> list[int] | None:
    """Return the ids of the hits, in order, or None for no result."""
    return None if hits is None else [hit.id for hit in hits]
