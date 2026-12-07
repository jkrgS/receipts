import dataclasses

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus
from receipts.service.examining import examine_pending
from receipts.service.session import Session
from tests.examiner.samples import Outcome, make_verdict
from tests.repos import TempRepo
from tests.service.examining import PYTHON_1, issue_python_1, use_examiner


@pytest.fixture
def defended(session: Session, stored_maya: Profile, git_repo: TempRepo) -> tuple[Session, Profile]:
    """A session whose python:1 is defended while its exam is still pending."""
    receipt = issue_python_1(session, stored_maya, git_repo)
    session.store.receipts.save(dataclasses.replace(receipt, proof=Proof.DEFENDED), None)
    return session, stored_maya


@pytest.mark.parametrize(
    ("outcome", "proof"),
    [
        ("pass", Proof.DEFENDED),
        ("needs_work", Proof.DEFENDED),
        ("not_evidence", Proof.REJECTED),
    ],
)
def test_an_exam_keeps_a_defended_proof_unless_it_rejects_the_code(
    defended: tuple[Session, Profile],
    monkeypatch: pytest.MonkeyPatch,
    outcome: Outcome,
    proof: Proof,
) -> None:
    session, profile = defended
    use_examiner(monkeypatch, make_verdict(outcome))

    _, results = examine_pending(session, profile)

    saved = session.store.receipts.list_for(profile.id)[PYTHON_1]
    assert (saved.proof, saved.exam_status) == (proof, ExamStatus.DONE)
    assert [result.receipt for result in results] == [saved]


def test_a_failed_exam_leaves_a_defended_proof_alone(defended: tuple[Session, Profile]) -> None:
    session, profile = defended

    examine_pending(session, profile)

    saved = session.store.receipts.list_for(profile.id)[PYTHON_1]
    assert (saved.proof, saved.exam_status) == (Proof.DEFENDED, ExamStatus.PENDING)
