import dataclasses

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus
from receipts.examiner.schema import Defense, ExamContext, ExamOutcome
from receipts.service.examining import examine_pending
from receipts.service.session import Session
from receipts.settings import Settings
from tests.examiner.samples import make_grade, make_question, make_verdict
from tests.repos import TempRepo
from tests.service.examining import PYTHON_1, issue_python_1

DEFENSE = Defense(
    question=make_question(),
    answer="It returns the sum.",
    asked_by=None,
    grade=make_grade("pass"),
    graded_by="fake-grader",
).model_dump_json()
PASSED = ExamOutcome(make_verdict("pass"), "fake-examiner", None)
FAILED = ExamOutcome(None, None, "timed out after 3 s")


@pytest.fixture
def issued(session: Session, stored_maya: Profile, git_repo: TempRepo) -> tuple[Session, Profile]:
    """A session whose profile has python:1 evidenced with its exam pending."""
    issue_python_1(session, stored_maya, git_repo)
    return session, stored_maya


def defend_during_exam(
    monkeypatch: pytest.MonkeyPatch, session: Session, profile: Profile, outcome: ExamOutcome
) -> None:
    """Make every exam save a passed defense of python:1, as `defend` might, before it answers."""

    def examine_meanwhile(_ctx: ExamContext, _settings: Settings) -> ExamOutcome:
        receipts = session.store.receipts
        before = receipts.list_for(profile.id)[PYTHON_1]
        receipts.save(dataclasses.replace(before, proof=Proof.DEFENDED, defense_json=DEFENSE), None)
        return outcome

    monkeypatch.setattr("receipts.service.examining.examine", examine_meanwhile)


@pytest.mark.parametrize(
    ("outcome", "exam_status"),
    [(PASSED, ExamStatus.DONE), (FAILED, ExamStatus.PENDING)],
    ids=["verdict", "failure"],
)
def test_a_defense_saved_during_the_exam_is_kept_after_a_verdict_and_after_a_failure(
    issued: tuple[Session, Profile],
    monkeypatch: pytest.MonkeyPatch,
    outcome: ExamOutcome,
    exam_status: ExamStatus,
) -> None:
    session, profile = issued
    defend_during_exam(monkeypatch, session, profile, outcome)

    _, results = examine_pending(session, profile)

    saved = session.store.receipts.list_for(profile.id)[PYTHON_1]
    assert results[0].receipt == saved
    assert (saved.defense_json, saved.proof, saved.exam_status) == (
        DEFENSE,
        Proof.DEFENDED,
        exam_status,
    )
    assert (saved.verdict_json is not None) is (outcome is PASSED)


def test_the_links_of_the_receipt_survive_the_second_read(
    issued: tuple[Session, Profile], monkeypatch: pytest.MonkeyPatch
) -> None:
    session, profile = issued
    before = session.store.receipts.list_for(profile.id)[PYTHON_1]
    assert before.id is not None
    linked = session.store.receipts.list_hits(before.id)
    defend_during_exam(monkeypatch, session, profile, PASSED)

    examine_pending(session, profile)

    assert session.store.receipts.list_hits(before.id) == linked
