"""Helpers the service tests share: receipts saved through the store, as the use cases read them."""

from collections.abc import Mapping

from receipts.domain.path import LearningPath
from receipts.domain.progress import Proof, ReceiptView
from receipts.domain.receipts import ExamStatus, Receipt
from receipts.service.session import Session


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
