"""Helpers the store tests share: hits, receipts, and a profile with a linked repository."""

from datetime import UTC, datetime
from pathlib import Path

from receipts.domain.hits import Hit
from receipts.domain.profile import RepoLink
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus, Receipt
from receipts.store.profiles import StoredProfile
from receipts.store.store import Store

KEY = "python:1:typed-functions"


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


def link_maya(store: Store, home: Path, handle: str = "maya") -> tuple[StoredProfile, RepoLink]:
    """Create a profile and link a repository named after it."""
    profile = store.profiles.create(handle, 5, 20, None)
    return profile, store.repos.link(profile.id, home / handle, None, None)


def make_receipt(
    profile_id: int,
    step_key: str = KEY,
    *,
    proof: Proof = Proof.EVIDENCED,
    repo_id: int | None = None,
    commit_sha: str | None = None,
    exam_status: ExamStatus = ExamStatus.NONE,
    exam_note: str | None = None,
    skipped_reason: str | None = None,
) -> Receipt:
    """Build a receipt for a step, for skill 7 at level 1, with any of these fields replaced."""
    return Receipt(
        id=None,
        profile_id=profile_id,
        step_key=step_key,
        skill_id=7,
        level=1,
        proof=proof,
        repo_id=repo_id,
        commit_sha=commit_sha,
        exam_status=exam_status,
        exam_note=exam_note,
        skipped_reason=skipped_reason,
    )


def seed_hits(store: Store, profile_id: int, repo_id: int, count: int) -> list[int]:
    """Save `count` hits and return their ids."""
    store.hits.save(repo_id, [make_hit(commit=number) for number in range(1, count + 1)])
    return [hit.id for hit in store.hits.list_for(profile_id, ["python.typed_functions"])]
