import pytest

from receipts.domain.profile import Profile
from receipts.domain.receipts import ExamStatus
from receipts.service.session import Session
from receipts.service.verifying import find_repo, verify
from receipts.settings import ExamMode
from tests.examiner.samples import make_verdict
from tests.practice import UTIL
from tests.repos import TempRepo
from tests.service.examining import (
    IN_BACKGROUND,
    SKIPPED,
    fake_popen,
    set_exam_mode,
    use_examiner,
)
from tests.service.repos import link_practice


@pytest.fixture
def linked(session: Session, stored_maya: Profile, git_repo: TempRepo) -> Session:
    """The session after Maya linked a practice repository and committed `app/util.py`."""
    link_practice(session, stored_maya, git_repo)
    git_repo.commit({"app/util.py": UTIL}, "Add util")
    return session


def test_background_makes_an_inline_exam_start_apart_and_leaves_the_receipt_pending(
    linked: Session, stored_maya: Profile, git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = use_examiner(monkeypatch, make_verdict("pass"))
    started = fake_popen(monkeypatch)
    repo = find_repo(linked, stored_maya, git_repo.root)

    report = verify(set_exam_mode(linked, ExamMode.INLINE), stored_maya, repo, background=True)

    [issued] = report.issued
    assert (issued.exam, issued.receipt.exam_status) == (None, ExamStatus.PENDING)
    assert (report.deferred, script.calls, len(started)) == (IN_BACKGROUND, 0, 1)
    assert report.background_started is True
    assert started[0].command[-3:] == ["exam", "--pending", "--quiet"]


def test_background_leaves_exams_off_off(
    linked: Session, stored_maya: Profile, git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    started = fake_popen(monkeypatch)
    repo = find_repo(linked, stored_maya, git_repo.root)

    report = verify(set_exam_mode(linked, ExamMode.OFF), stored_maya, repo, background=True)

    [issued] = report.issued
    assert issued.receipt.exam_status is ExamStatus.NONE
    assert (report.deferred, report.background_started, started) == (None, False, [])


def test_no_exam_still_starts_nothing_in_the_background(
    linked: Session, stored_maya: Profile, git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    started = fake_popen(monkeypatch)
    repo = find_repo(linked, stored_maya, git_repo.root)

    report = verify(
        set_exam_mode(linked, ExamMode.INLINE), stored_maya, repo, exam=False, background=True
    )

    assert (report.deferred, report.background_started, started) == (SKIPPED, False, [])


def test_an_inline_verify_starts_no_background_exam(
    linked: Session, stored_maya: Profile, git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_examiner(monkeypatch, make_verdict("pass"))
    started = fake_popen(monkeypatch)
    repo = find_repo(linked, stored_maya, git_repo.root)

    report = verify(set_exam_mode(linked, ExamMode.INLINE), stored_maya, repo)

    assert (report.deferred, report.background_started, started) == (None, False, [])
