import dataclasses

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus, Receipt
from receipts.service.defending import DefenseStart, finish_defense
from receipts.service.exam_records import read_defense
from receipts.service.session import Session
from tests.repos import TempRepo
from tests.service.defending import change_during_grading, issue_start
from tests.service.examining import PYTHON_1, make_exam_record

NOT_EVIDENCE = "That is not evidence of the skill."


@pytest.fixture
def start(session: Session, stored_maya: Profile, git_repo: TempRepo) -> DefenseStart:
    """The template question of python:1, asked with no key."""
    return issue_start(session, stored_maya, git_repo)


def test_an_exam_saved_while_the_answer_was_graded_is_kept(
    session: Session, stored_maya: Profile, start: DefenseStart, monkeypatch: pytest.MonkeyPatch
) -> None:
    record = make_exam_record().model_dump_json()

    def finish_exam(receipt: Receipt) -> Receipt:
        return dataclasses.replace(
            receipt, proof=Proof.EXAMINED, exam_status=ExamStatus.DONE, verdict_json=record
        )

    change_during_grading(monkeypatch, session, stored_maya, finish_exam)

    result = finish_defense(session, start, "It returns the sum.")

    saved = session.store.receipts.list_for(stored_maya.id)[PYTHON_1]
    assert result.receipt == saved
    assert (saved.proof, saved.exam_status, saved.verdict_json) == (
        Proof.DEFENDED,
        ExamStatus.DONE,
        record,
    )
    assert read_defense(saved) is not None


def test_a_pass_on_a_receipt_rejected_meanwhile_saves_the_defense_and_stays_rejected(
    session: Session, stored_maya: Profile, start: DefenseStart, monkeypatch: pytest.MonkeyPatch
) -> None:
    def reject(receipt: Receipt) -> Receipt:
        return dataclasses.replace(
            receipt, proof=Proof.REJECTED, exam_status=ExamStatus.DONE, exam_note=NOT_EVIDENCE
        )

    change_during_grading(monkeypatch, session, stored_maya, reject)

    result = finish_defense(session, start, "It returns the sum.")

    saved = session.store.receipts.list_for(stored_maya.id)[PYTHON_1]
    assert result.receipt == saved
    assert (saved.proof, saved.exam_note) == (Proof.REJECTED, NOT_EVIDENCE)
    defense = read_defense(saved)
    assert defense is not None
    assert defense.grade is not None
    assert defense.grade.outcome == "pass"
