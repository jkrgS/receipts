from pathlib import Path

import pytest

from receipts.domain.exams import GradeMark, GradeView
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.errors import ReceiptsError
from receipts.examiner.schema import Defense
from receipts.service.defending import DefenseStart, finish_defense
from receipts.service.exam_records import read_defense
from receipts.service.examining import build_context
from receipts.service.session import Session
from tests.examiner.samples import Mark, make_grade
from tests.repos import TempRepo
from tests.service.defending import (
    OFFLINE,
    issue_start,
    record_grading,
    set_proof,
    use_grader,
)
from tests.service.examining import PYTHON_1

ANSWER = "It returns the sum of the two numbers."


@pytest.fixture
def start(session: Session, stored_maya: Profile, git_repo: TempRepo) -> DefenseStart:
    """The template question of python:1, asked with no key."""
    return issue_start(session, stored_maya, git_repo)


def read_saved(session: Session, profile: Profile) -> Defense:
    defense = read_defense(session.store.receipts.list_for(profile.id)[PYTHON_1])
    assert defense is not None
    return defense


@pytest.mark.parametrize("before", [Proof.EVIDENCED, Proof.EXAMINED])
def test_a_pass_defends_a_receipt_that_was_evidenced_or_examined(
    session: Session,
    stored_maya: Profile,
    start: DefenseStart,
    monkeypatch: pytest.MonkeyPatch,
    before: Proof,
) -> None:
    set_proof(session, start.target.receipt, before)
    use_grader(monkeypatch, make_grade("pass"))

    result = finish_defense(session, start, ANSWER)

    saved = session.store.receipts.list_for(stored_maya.id)[PYTHON_1]
    assert result.receipt == saved
    assert saved.proof is Proof.DEFENDED
    assert result.step == start.target.step
    assert result.grade == GradeView(
        GradeMark.PASS, "You named what it returns.", (), "fake-grader", None
    )
    assert read_saved(session, stored_maya) == Defense(
        question=start.question,
        answer=ANSWER,
        asked_by=None,
        grade=make_grade("pass"),
        graded_by="fake-grader",
    )


def test_the_receipt_keeps_its_links_and_everything_but_the_defense_and_the_proof(
    session: Session, start: DefenseStart, monkeypatch: pytest.MonkeyPatch
) -> None:
    receipts = session.store.receipts
    before = start.target.receipt
    assert before.id is not None
    use_grader(monkeypatch, make_grade("pass"))

    saved = finish_defense(session, start, ANSWER).receipt

    assert receipts.list_hits(before.id) == list(start.target.hits)
    assert (saved.id, saved.commit_sha, saved.exam_status, saved.exam_note) == (
        before.id,
        before.commit_sha,
        before.exam_status,
        before.exam_note,
    )


@pytest.mark.parametrize("outcome", ["partial", "fail"])
def test_a_partial_or_failing_answer_is_saved_with_its_grade_and_leaves_the_proof(
    session: Session,
    stored_maya: Profile,
    start: DefenseStart,
    monkeypatch: pytest.MonkeyPatch,
    outcome: Mark,
) -> None:
    use_grader(monkeypatch, make_grade(outcome, missed=["the None case"]))

    result = finish_defense(session, start, ANSWER)

    assert result.receipt.proof is Proof.EVIDENCED
    assert result.grade.mark is GradeMark(outcome)
    assert result.grade.missed == ("the None case",)
    assert read_saved(session, stored_maya).grade == make_grade(outcome, missed=["the None case"])


def test_a_grading_failure_saves_the_answer_with_no_grade_and_leaves_the_proof(
    session: Session, stored_maya: Profile, start: DefenseStart
) -> None:
    result = finish_defense(session, start, ANSWER)

    assert result.grade == GradeView(None, "", (), None, OFFLINE)
    assert result.receipt.proof is Proof.EVIDENCED
    assert read_saved(session, stored_maya) == Defense(
        question=start.question, answer=ANSWER, asked_by=None
    )


@pytest.mark.parametrize("answer", ["", "  \n\t "], ids=["empty", "blank"])
def test_a_blank_answer_is_refused_and_nothing_is_saved(
    session: Session,
    stored_maya: Profile,
    start: DefenseStart,
    monkeypatch: pytest.MonkeyPatch,
    answer: str,
) -> None:
    asked = record_grading(monkeypatch)

    with pytest.raises(ReceiptsError) as error:
        finish_defense(session, start, answer)

    assert (error.value.message, error.value.hint) == (
        "No answer given.",
        "Run receipts defend STEP again when you're ready.",
    )
    assert asked == []
    assert session.store.receipts.list_for(stored_maya.id)[PYTHON_1].defense_json is None


def test_the_grader_reads_the_question_and_the_code_the_receipt_links(
    session: Session, start: DefenseStart, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked = record_grading(monkeypatch)

    finish_defense(session, start, ANSWER)

    [ctx] = asked
    assert ctx.question == start.question
    assert ctx.answer == ANSWER
    assert ctx.evidence == build_context(session, start.target.step, start.target.hits).evidence


def test_the_answer_is_stripped_then_cut_to_1500_characters(
    session: Session, stored_maya: Profile, start: DefenseStart, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked = record_grading(monkeypatch)

    finish_defense(session, start, " " * 10 + "x" * 2000 + "\n")

    assert asked[0].answer == "x" * 1500
    assert read_saved(session, stored_maya).answer == "x" * 1500


@pytest.mark.parametrize(
    ("raw", "kept"),
    [
        ("my key is {key}", "my key is «redacted»"),
        ("ask dev@example.com", "ask «redacted»"),
        ("see {home}/app/util.py", "see ~/app/util.py"),
    ],
    ids=["secret", "email", "home path"],
)
def test_the_answer_is_redacted_and_its_home_path_masked_before_it_is_sent_or_saved(
    session: Session,
    stored_maya: Profile,
    start: DefenseStart,
    monkeypatch: pytest.MonkeyPatch,
    home: Path,
    raw: str,
    kept: str,
) -> None:
    asked = record_grading(monkeypatch)

    finish_defense(session, start, raw.format(key="sk-ant-" + "x" * 24, home=home))

    assert asked[0].answer == kept
    assert read_saved(session, stored_maya).answer == kept
