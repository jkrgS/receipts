from dataclasses import replace

from receipts.domain.exams import DefenseView, GradeMark, GradeView
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.examiner.schema import Defense
from receipts.service.receipts import show_receipt
from receipts.service.session import Session
from tests.examiner.samples import make_grade, make_question
from tests.service.receipts import KEY, save_proof


def test_a_receipt_with_no_defense_shows_none(session: Session, stored_maya: Profile) -> None:
    save_proof(session, stored_maya, Proof.EVIDENCED)

    assert show_receipt(session, stored_maya, KEY).defense is None


def test_a_receipt_shows_the_defense_it_keeps(session: Session, stored_maya: Profile) -> None:
    saved = save_proof(session, stored_maya, Proof.EVIDENCED)
    defense = Defense(
        question=make_question(),
        answer="It returns the sum.",
        asked_by=None,
        grade=make_grade("pass"),
        graded_by="fake-grader",
    )
    session.store.receipts.save(replace(saved, defense_json=defense.model_dump_json()), None)

    assert show_receipt(session, stored_maya, KEY).defense == DefenseView(
        "What does this line return, and why does the function need it?",
        "It returns the sum.",
        GradeView(GradeMark.PASS, "You named what it returns.", (), "fake-grader", None),
    )
