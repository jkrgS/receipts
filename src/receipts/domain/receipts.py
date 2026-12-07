"""A receipt: the stored record that a step has proof, and the view that progress reads of it."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum, auto

from receipts.domain.progress import Proof, ReceiptView


class ExamStatus(StrEnum):
    """Whether a receipt's exam has not been asked for, is waiting, or has run."""

    NONE = auto()
    PENDING = auto()
    DONE = auto()


@dataclass(frozen=True, slots=True)
class Receipt:
    """A step's proof: its level on the ladder, the commit behind it and the state of its exam."""

    id: int | None
    profile_id: int
    step_key: str
    skill_id: int
    level: int
    proof: Proof
    repo_id: int | None
    commit_sha: str | None
    exam_status: ExamStatus
    exam_note: str | None
    skipped_reason: str | None
    verdict_json: str | None = None
    defense_json: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


def view_receipts(receipts: Mapping[str, Receipt]) -> dict[str, ReceiptView]:
    """Map each step key's receipt to the fields progress reads."""
    return {
        key: ReceiptView(
            receipt.proof,
            receipt.exam_status is ExamStatus.PENDING,
            receipt.skipped_reason,
            receipt.exam_note,
        )
        for key, receipt in receipts.items()
    }
