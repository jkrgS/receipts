import dataclasses

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus
from receipts.service.examining import examine_pending
from receipts.service.session import Session
from tests.examiner.samples import make_citation, make_verdict
from tests.practice import MAIN, UTIL
from tests.repos import TempRepo
from tests.service.examining import FASTAPI_1, PYTHON_1, use_examiner
from tests.service.repos import link_practice, verify_repo

PYTHON_PASS = make_verdict("pass")
FASTAPI_PASS = make_verdict("pass", citations=[make_citation(3, "app = FastAPI()", "app/main.py")])


@pytest.fixture
def two_pending(session: Session, stored_maya: Profile, git_repo: TempRepo) -> Session:
    """A session whose profile has python:1 and fastapi:1 evidenced, both exams pending."""
    link_practice(session, stored_maya, git_repo)
    git_repo.commit({"app/main.py": MAIN}, "Add app")
    git_repo.commit({"app/util.py": UTIL}, "Add util")
    assert len(verify_repo(session, stored_maya, git_repo).issued) == 2
    return session


def test_every_pending_receipt_is_examined_in_path_order_on_its_own_hits(
    two_pending: Session, stored_maya: Profile, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = use_examiner(monkeypatch, PYTHON_PASS, FASTAPI_PASS)

    view, results = examine_pending(two_pending, stored_maya)

    assert [result.step.key for result in results] == [PYTHON_1, FASTAPI_1]
    assert script.calls == 2
    assert [result.receipt.proof for result in results] == [Proof.EXAMINED, Proof.EXAMINED]
    assert view.revision == 1
    for result in results:
        assert result.receipt.id is not None
        assert two_pending.store.receipts.list_hits(result.receipt.id) == list(result.hits)


def test_a_receipt_whose_exam_is_done_or_unset_is_left_alone(
    two_pending: Session, stored_maya: Profile, monkeypatch: pytest.MonkeyPatch
) -> None:
    receipts = two_pending.store.receipts
    done = receipts.list_for(stored_maya.id)[PYTHON_1]
    receipts.save(dataclasses.replace(done, exam_status=ExamStatus.DONE), None)
    script = use_examiner(monkeypatch, FASTAPI_PASS)

    _, results = examine_pending(two_pending, stored_maya)

    assert [result.step.key for result in results] == [FASTAPI_1]
    assert script.calls == 1


def test_a_receipt_whose_step_left_the_path_is_skipped(
    two_pending: Session, stored_maya: Profile, monkeypatch: pytest.MonkeyPatch
) -> None:
    pending = two_pending.store.receipts.list_for(stored_maya.id)[PYTHON_1]
    two_pending.store.receipts.save(dataclasses.replace(pending, step_key="go:1:gone"), None)
    script = use_examiner(monkeypatch, PYTHON_PASS, FASTAPI_PASS)

    _, results = examine_pending(two_pending, stored_maya)

    assert [result.step.key for result in results] == [PYTHON_1, FASTAPI_1]
    assert script.calls == 2
    gone = two_pending.store.receipts.list_for(stored_maya.id)["go:1:gone"]
    assert gone.exam_status is ExamStatus.PENDING


def test_nothing_pending_gives_no_results(session: Session, stored_maya: Profile) -> None:
    view, results = examine_pending(session, stored_maya)

    assert results == ()
    assert view.revision == 1


def test_a_failing_exam_leaves_every_receipt_pending(
    two_pending: Session, stored_maya: Profile
) -> None:
    _, results = examine_pending(two_pending, stored_maya)

    assert [result.receipt.exam_status for result in results] == [ExamStatus.PENDING] * 2
    assert {result.exam.failure for result in results} == {
        "examiner offline: ANTHROPIC_API_KEY is not set"
    }
