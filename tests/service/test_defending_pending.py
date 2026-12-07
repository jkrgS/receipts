import dataclasses

import pytest

from receipts.domain.exams import GradeMark
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.service.defending import (
    ask_defense,
    find_defense,
    finish_defense,
    grade_pending_defenses,
)
from receipts.service.exam_records import read_defense
from receipts.service.session import Session
from tests.examiner.samples import make_grade
from tests.practice import MAIN, UTIL
from tests.repos import TempRepo
from tests.service.defending import OFFLINE, record_grading, use_grader
from tests.service.examining import FASTAPI_1, PYTHON_1
from tests.service.repos import link_practice, verify_repo

ANSWER = "It returns the sum."


def defend_offline(session: Session, profile: Profile, key: str) -> None:
    """Answer the template question of a step with no key, so its grading waits."""
    start = ask_defense(session, find_defense(session, profile, key))
    assert finish_defense(session, start, ANSWER).grade.failure == OFFLINE


@pytest.fixture
def waiting(session: Session, stored_maya: Profile, git_repo: TempRepo) -> Profile:
    """Maya, with python:1 and fastapi:1 evidenced and a defense of each waiting for grading."""
    link_practice(session, stored_maya, git_repo)
    git_repo.commit({"app/main.py": MAIN}, "Add app")
    git_repo.commit({"app/util.py": UTIL}, "Add util")
    assert len(verify_repo(session, stored_maya, git_repo).issued) == 2
    defend_offline(session, stored_maya, FASTAPI_1)
    defend_offline(session, stored_maya, PYTHON_1)
    return stored_maya


def test_every_waiting_defense_is_graded_in_path_order_on_its_saved_answer(
    session: Session, waiting: Profile, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked = record_grading(monkeypatch)

    results = grade_pending_defenses(session, waiting)

    assert [result.step.key for result in results] == [PYTHON_1, FASTAPI_1]
    assert [ctx.answer for ctx in asked] == [ANSWER, ANSWER]
    assert [result.grade.mark for result in results] == [GradeMark.PASS] * 2
    assert [result.receipt.proof for result in results] == [Proof.DEFENDED] * 2
    saved = session.store.receipts.list_for(waiting.id)
    assert [result.receipt for result in results] == [saved[PYTHON_1], saved[FASTAPI_1]]
    defense = read_defense(saved[PYTHON_1])
    assert defense is not None
    assert (defense.grade, defense.graded_by) == (make_grade("pass"), "fake-grader")


def test_a_defense_that_is_graded_is_not_graded_again(
    session: Session, waiting: Profile, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = use_grader(monkeypatch, make_grade("partial"))
    grade_pending_defenses(session, waiting)

    assert grade_pending_defenses(session, waiting) == ()
    assert script.calls == 2


def test_a_receipt_with_no_defense_is_left_alone(
    session: Session, waiting: Profile, monkeypatch: pytest.MonkeyPatch
) -> None:
    receipts = session.store.receipts
    receipts.save(
        dataclasses.replace(receipts.list_for(waiting.id)[FASTAPI_1], defense_json=None), None
    )
    asked = record_grading(monkeypatch)

    results = grade_pending_defenses(session, waiting)

    assert [result.step.key for result in results] == [PYTHON_1]
    assert len(asked) == 1


def test_a_defense_whose_step_left_the_path_is_skipped(
    session: Session, waiting: Profile, monkeypatch: pytest.MonkeyPatch
) -> None:
    receipts = session.store.receipts
    gone = dataclasses.replace(
        receipts.list_for(waiting.id)[PYTHON_1], id=None, step_key="go:1:gone"
    )
    receipts.save(gone, None)
    record_grading(monkeypatch)

    results = grade_pending_defenses(session, waiting)

    assert [result.step.key for result in results] == [PYTHON_1, FASTAPI_1]
    left = read_defense(receipts.list_for(waiting.id)["go:1:gone"])
    assert left is not None
    assert left.grade is None


def test_a_defense_that_still_cannot_be_graded_keeps_waiting(
    session: Session, waiting: Profile
) -> None:
    results = grade_pending_defenses(session, waiting)

    assert {result.grade.failure for result in results} == {OFFLINE}
    saved = session.store.receipts.list_for(waiting.id)
    assert [saved[key].proof for key in (PYTHON_1, FASTAPI_1)] == [Proof.EVIDENCED] * 2
    defense = read_defense(saved[PYTHON_1])
    assert defense is not None
    assert (defense.answer, defense.grade) == (ANSWER, None)


def test_with_no_defense_waiting_nothing_is_graded(session: Session, stored_maya: Profile) -> None:
    assert grade_pending_defenses(session, stored_maya) == ()


def test_a_defense_whose_grading_fails_again_is_not_saved_again(
    session: Session, waiting: Profile, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = session.store.receipts.list_for(waiting.id)
    monkeypatch.setattr("receipts.store.receipts.now", lambda: "2099-01-01T00:00:00+00:00")

    results = grade_pending_defenses(session, waiting)

    assert {result.grade.failure for result in results} == {OFFLINE}
    assert [result.receipt for result in results] == [before[PYTHON_1], before[FASTAPI_1]]
    assert session.store.receipts.list_for(waiting.id) == before
