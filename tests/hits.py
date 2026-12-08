"""The make_hit helper that store, service and CLI tests share."""

from datetime import UTC, datetime

from receipts.domain.hits import Hit, StoredHit


def make_hit(
    detector: str = "python.typed_functions",
    *,
    commit: int = 1,
    path: str = "app/util.py",
    line_start: int = 1,
    symbol: str = "add",
    minute: int = 0,
) -> Hit:
    """Build a two-line hit of commit number `commit`, committed `minute` minutes after 09:00."""
    return Hit(
        detector=detector,
        commit_sha=f"{commit:040x}",
        committed_at=datetime(2026, 12, 7, 9, minute, tzinfo=UTC),
        path=path,
        line_start=line_start,
        line_end=line_start + 1,
        symbol=symbol,
        excerpt="def add(a: int, b: int) -> int:\n    return a + b",
        added=(line_start, line_start + 1),
    )


def make_commit_hit(
    sha: str, subject: str, hit_id: int = 1, *, path: str = "", repo_id: int = 1
) -> StoredHit:
    """Build a stored hit of the commit `sha`: no path, line 1, the subject as its excerpt."""
    return StoredHit(
        "git.conventional_commit",
        sha,
        datetime(2026, 12, 7, 9, 0, tzinfo=UTC),
        path,
        1,
        1,
        sha,
        subject,
        (1,),
        id=hit_id,
        repo_id=repo_id,
    )
