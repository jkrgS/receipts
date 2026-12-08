from receipts.domain.exams import CitedLine, DefenseView, GradeMark, GradeView, QuestionView
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus, Receipt
from receipts.examiner.schema import Defense, Grade
from receipts.examiner.service import Answer
from receipts.service.exam_records import (
    read_defense,
    view_defense,
    view_grade,
    view_question,
)
from tests.examiner.samples import make_grade, make_question


def make_receipt(defense_json: str | None) -> Receipt:
    return Receipt(
        None,
        1,
        "a:1:x",
        7,
        1,
        Proof.EVIDENCED,
        None,
        None,
        ExamStatus.NONE,
        None,
        None,
        defense_json=defense_json,
    )


def test_a_receipt_with_no_defense_has_none_to_read() -> None:
    assert read_defense(make_receipt(None)) is None


def test_a_defense_survives_the_round_trip_through_defense_json() -> None:
    defense = Defense(
        question=make_question(),
        answer="It returns the sum.",
        asked_by="fake-questioner",
        grade=make_grade("partial", missed=["the None case"]),
        graded_by="fake-grader",
    )

    assert read_defense(make_receipt(defense.model_dump_json())) == defense


def test_a_question_view_copies_the_text_the_focus_and_who_asked() -> None:
    view = view_question(make_question(), "fake-questioner", None, ())

    assert view == QuestionView(
        "What does this line return, and why does the function need it?",
        CitedLine("app/util.py", 2, "return a + b"),
        "fake-questioner",
        None,
    )


def test_a_template_question_view_holds_why_the_examiner_did_not_ask() -> None:
    view = view_question(make_question(), None, "timed out after 3 s", ())

    assert (view.asked_by, view.failure) == (None, "timed out after 3 s")


def test_a_grade_view_holds_the_mark_the_feedback_the_missed_points_and_the_grader() -> None:
    answer = Answer(make_grade("partial", missed=["the None case"]), "fake-grader", None)

    assert view_grade(answer) == GradeView(
        GradeMark.PARTIAL, "You named what it returns.", ("the None case",), "fake-grader", None
    )


def test_a_failed_grade_view_has_the_failure_and_nothing_else() -> None:
    answer: Answer[Grade] = Answer(None, None, "the API key was rejected")

    assert view_grade(answer) == GradeView(None, "", (), None, "the API key was rejected")


def test_a_graded_defense_view_has_the_question_the_answer_and_the_grade() -> None:
    defense = Defense(
        question=make_question(),
        answer="It returns the sum.",
        asked_by=None,
        grade=make_grade("pass"),
        graded_by="fake-grader",
    )

    assert view_defense(defense) == DefenseView(
        "What does this line return, and why does the function need it?",
        "It returns the sum.",
        GradeView(GradeMark.PASS, "You named what it returns.", (), "fake-grader", None),
    )


def test_an_ungraded_defense_view_has_no_grade() -> None:
    defense = Defense(question=make_question(), answer="It returns the sum.", asked_by=None)

    assert view_defense(defense).grade is None
