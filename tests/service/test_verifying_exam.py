import dataclasses

import pytest
from pydantic_ai import Agent

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus
from receipts.examiner.schema import ExamContext, Verdict
from receipts.service.session import Session
from receipts.service.verifying import find_repo, verify
from receipts.settings import ExamMode
from tests.examiner.fakes import Script, make_agent
from tests.examiner.samples import make_verdict
from tests.practice import UTIL
from tests.repos import TempRepo
from tests.service.examining import (
    IN_BACKGROUND,
    OFFLINE,
    SKIPPED,
    fake_popen,
    is_lock_held,
    use_agent,
    use_examiner,
)
from tests.service.repos import link_practice, verify_repo


def set_exam_mode(session: Session, mode: ExamMode) -> Session:
    """Return the session with its settings in the given exam mode."""
    return dataclasses.replace(
        session, settings=dataclasses.replace(session.settings, exam_mode=mode)
    )


@pytest.fixture
def linked(session: Session, stored_maya: Profile, git_repo: TempRepo) -> Session:
    """The session after Maya linked an empty practice repository and committed `app/util.py`."""
    link_practice(session, stored_maya, git_repo)
    git_repo.commit({"app/util.py": UTIL}, "Add util")
    return session


def test_an_inline_exam_examines_each_new_receipt_and_the_report_counts_it(
    linked: Session, stored_maya: Profile, git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = use_examiner(monkeypatch, make_verdict("pass"))

    report = verify_repo(linked, stored_maya, git_repo)

    [issued] = report.issued
    assert (issued.receipt.proof, issued.receipt.exam_status) == (Proof.EXAMINED, ExamStatus.DONE)
    assert linked.store.receipts.list_for(stored_maya.id)[issued.step.key] == issued.receipt
    assert issued.exam is not None
    assert issued.exam.verdict is not None
    assert (issued.exam.verdict.model, issued.exam.failure) == ("fake-examiner", None)
    assert (report.deferred, script.calls) == (None, 1)
    assert report.view is not None
    assert report.view.progress.by_proof[Proof.EXAMINED] == 1


def test_inline_exams_run_while_the_exam_lock_is_held(
    linked: Session, stored_maya: Profile, git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    held: list[bool] = []
    script = Script([make_verdict("pass")])

    def probe() -> Agent[ExamContext, Verdict]:
        held.append(is_lock_held(linked.settings.home))
        return make_agent(script)

    use_agent(monkeypatch, probe)
    verify_repo(linked, stored_maya, git_repo)

    assert held == [True]


def test_an_exam_that_rejects_the_receipt_reopens_the_step_in_the_report(
    linked: Session, stored_maya: Profile, git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_examiner(monkeypatch, make_verdict("not_evidence"))

    report = verify_repo(linked, stored_maya, git_repo)

    assert report.issued[0].receipt.proof is Proof.REJECTED
    assert report.view is not None
    assert report.view.progress.by_proof[Proof.REJECTED] == 1
    assert report.view.progress.by_proof[Proof.EVIDENCED] == 0


def test_an_offline_inline_exam_is_a_failure_and_the_receipt_waits(
    linked: Session, stored_maya: Profile, git_repo: TempRepo
) -> None:
    report = verify_repo(linked, stored_maya, git_repo)

    [issued] = report.issued
    assert issued.exam is not None
    assert (issued.exam.verdict, issued.exam.failure) == (None, OFFLINE)
    assert (issued.receipt.exam_status, issued.receipt.exam_note) == (ExamStatus.PENDING, OFFLINE)
    assert report.deferred is None


def test_a_background_exam_is_started_for_the_profile_and_the_receipts_wait(
    linked: Session, stored_maya: Profile, git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    started = fake_popen(monkeypatch)

    report = verify_repo(set_exam_mode(linked, ExamMode.BACKGROUND), stored_maya, git_repo)

    [issued] = report.issued
    assert (issued.exam, issued.receipt.exam_status) == (None, ExamStatus.PENDING)
    assert report.deferred == IN_BACKGROUND
    [process] = started
    assert process.command[-5:] == ["--profile", "maya", "exam", "--pending", "--quiet"]


def test_nothing_issued_starts_no_background_exam(
    linked: Session, stored_maya: Profile, git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    started = fake_popen(monkeypatch)
    git_repo.commit({"notes.md": "# Notes\n"}, "Add notes")
    verify_repo(set_exam_mode(linked, ExamMode.OFF), stored_maya, git_repo)
    git_repo.commit({"more.md": "# More\n"}, "Add more")

    report = verify_repo(set_exam_mode(linked, ExamMode.BACKGROUND), stored_maya, git_repo)

    assert (report.issued, report.deferred, started) == ((), None, [])


@pytest.mark.parametrize("mode", [ExamMode.INLINE, ExamMode.BACKGROUND])
def test_no_exam_leaves_the_receipts_pending_and_says_so(
    linked: Session,
    stored_maya: Profile,
    git_repo: TempRepo,
    monkeypatch: pytest.MonkeyPatch,
    mode: ExamMode,
) -> None:
    script = use_examiner(monkeypatch, make_verdict("pass"))
    started = fake_popen(monkeypatch)
    repo = find_repo(linked, stored_maya, git_repo.root)

    report = verify(set_exam_mode(linked, mode), stored_maya, repo, exam=False)

    [issued] = report.issued
    assert (issued.exam, issued.receipt.exam_status) == (None, ExamStatus.PENDING)
    assert (report.deferred, script.calls, started) == (SKIPPED, 0, [])


@pytest.mark.parametrize("exam", [True, False])
def test_with_exams_off_the_receipts_have_no_exam_and_nothing_is_deferred(
    linked: Session, stored_maya: Profile, git_repo: TempRepo, exam: bool
) -> None:
    repo = find_repo(linked, stored_maya, git_repo.root)

    report = verify(set_exam_mode(linked, ExamMode.OFF), stored_maya, repo, exam=exam)

    [issued] = report.issued
    assert (issued.exam, issued.receipt.exam_status) == (None, ExamStatus.NONE)
    assert report.deferred is None


def test_no_exam_with_nothing_issued_defers_nothing(
    linked: Session, stored_maya: Profile, git_repo: TempRepo
) -> None:
    git_repo.commit({"notes.md": "# Notes\n"}, "Add notes")
    repo = find_repo(linked, stored_maya, git_repo.root)
    verify(set_exam_mode(linked, ExamMode.OFF), stored_maya, repo)
    git_repo.commit({"more.md": "# More\n"}, "Add more")

    report = verify(linked, stored_maya, repo, exam=False)

    assert (report.issued, report.deferred) == ((), None)
