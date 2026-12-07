"""Helpers the service tests share: receipts saved through the store, as the use cases read them."""

from collections.abc import Mapping

from receipts.domain.path import LearningPath
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof, ReceiptView
from receipts.domain.receipts import ExamStatus, Receipt
from receipts.service.planning import refresh_path
from receipts.service.session import Session

KEY = "automation-testing:1:first-tests"


def save_receipt(
    session: Session,
    profile_id: int,
    path: LearningPath,
    key: str,
    view: ReceiptView,
    *,
    repo_id: int | None = None,
    commit_sha: str | None = None,
) -> Receipt:
    """Save the receipt a view describes for one step of the path, and return it as stored."""
    step = next(step for step in path.steps if step.key == key)
    status = ExamStatus.PENDING if view.exam_pending else ExamStatus.NONE
    return session.store.receipts.save(
        Receipt(
            None,
            profile_id,
            key,
            step.template.skill_id,
            step.template.level,
            view.proof,
            repo_id,
            commit_sha,
            status,
            view.note,
            view.skipped_reason,
        ),
        (),
    )


def save_receipts(
    session: Session, profile_id: int, path: LearningPath, views: Mapping[str, ReceiptView]
) -> None:
    """Save one receipt for each key of the views."""
    for key, view in views.items():
        save_receipt(session, profile_id, path, key, view)


def claim(session: Session, profile_id: int, path: LearningPath, key: str) -> Receipt:
    """Save a claimed receipt for a step."""
    return save_receipt(
        session, profile_id, path, key, ReceiptView(Proof.CLAIMED, False, None, None)
    )


def save_proof(
    session: Session,
    profile: Profile,
    proof: Proof,
    *,
    skipped_reason: str | None = None,
    note: str | None = None,
    hit_ids: tuple[int, ...] = (),
    key: str = KEY,
) -> Receipt:
    """Save a receipt of the given proof for the step `key`, linked to the hits."""
    step = next(step for step in refresh_path(session, profile).path.steps if step.key == key)
    receipt = Receipt(
        None,
        profile.id,
        key,
        step.template.skill_id,
        step.template.level,
        proof,
        None,
        None,
        ExamStatus.DONE if proof is Proof.REJECTED else ExamStatus.NONE,
        note,
        skipped_reason,
    )
    return session.store.receipts.save(receipt, hit_ids)
