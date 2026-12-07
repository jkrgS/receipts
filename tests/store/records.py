"""Helpers the store tests share: receipts, seeded hits, and a profile with a linked repository."""

from pathlib import Path

from receipts.domain.profile import RepoLink
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus, Receipt
from receipts.store.profiles import StoredProfile
from receipts.store.store import Store
from tests.hits import make_hit

KEY = "python:1:typed-functions"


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
