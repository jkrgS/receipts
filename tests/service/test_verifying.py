import dataclasses

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import PathDiff, Proof, StepState
from receipts.domain.receipts import ExamStatus
from receipts.service.planning import refresh_path
from receipts.service.profiles import load_profile, set_skill
from receipts.service.session import Session
from receipts.settings import ExamMode
from tests.practice import MAIN, UTIL
from tests.repos import TempRepo
from tests.service.receipts import claim
from tests.service.repos import link_practice, verify_repo

PYTHON_1 = "python:1:typed-functions"
FASTAPI_1 = "fastapi:1:first-endpoints"


@pytest.fixture
def linked(session: Session, stored_maya: Profile, git_repo: TempRepo) -> Session:
    """The session after Maya linked an empty practice repository."""
    link_practice(session, stored_maya, git_repo)
    return session


def test_a_commit_that_proves_a_step_issues_an_evidenced_pending_receipt(
    linked: Session, stored_maya: Profile, git_repo: TempRepo
) -> None:
    sha = git_repo.commit({"app/util.py": UTIL}, "Add util")

    report = verify_repo(linked, stored_maya, git_repo)

    [issued] = report.issued
    assert issued.step.key == PYTHON_1
    assert [hit.line_start for hit in issued.hits] == [1, 5, 9]
    receipt = issued.receipt
    assert (receipt.proof, receipt.exam_status) == (Proof.EVIDENCED, ExamStatus.PENDING)
    assert (receipt.commit_sha, receipt.exam_note, receipt.skipped_reason) == (sha, None, None)
    assert receipt.repo_id == report.repo.id
    assert linked.store.receipts.list_for(stored_maya.id) == {PYTHON_1: receipt}
    assert receipt.id is not None
    assert linked.store.receipts.list_hits(receipt.id) == list(issued.hits)


def test_receipts_are_issued_in_path_order_with_the_most_recent_commit(
    linked: Session, stored_maya: Profile, git_repo: TempRepo
) -> None:
    git_repo.commit({"app/main.py": MAIN}, "Add app")
    last = git_repo.commit({"app/util.py": UTIL}, "Add util")

    report = verify_repo(linked, stored_maya, git_repo)

    assert [issued.step.key for issued in report.issued] == [PYTHON_1, FASTAPI_1]
    assert report.issued[0].receipt.commit_sha == last
    assert report.issued[0].hits[0].path == "app/util.py"
    assert {hit.detector for hit in report.issued[1].hits} == {"fastapi.app", "fastapi.route"}


def test_the_receipt_names_the_commit_with_the_latest_date_not_the_latest_id(
    linked: Session, stored_maya: Profile, git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    two = "def one(a: int) -> int:\n    return a\n\n\ndef two(a: int) -> int:\n    return a\n"
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2026-12-07T09:00:00+00:00")
    newer = git_repo.commit({"app/two.py": two}, "Add two")
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2020-01-01T09:00:00+00:00")
    git_repo.commit({"app/three.py": "def three(a: int) -> int:\n    return a\n"}, "Add three")

    [issued] = verify_repo(linked, stored_maya, git_repo).issued

    assert len(issued.hits) == 3
    assert issued.receipt.commit_sha == newer


def test_a_step_that_already_has_evidence_is_left_alone(
    linked: Session, stored_maya: Profile, git_repo: TempRepo
) -> None:
    git_repo.commit({"app/util.py": UTIL}, "Add util")
    first = verify_repo(linked, stored_maya, git_repo)
    git_repo.commit({"app/more.py": UTIL}, "Add more")

    second = verify_repo(linked, stored_maya, git_repo)

    assert second.issued == ()
    assert linked.store.receipts.list_for(stored_maya.id)[PYTHON_1] == first.issued[0].receipt


def test_exam_mode_off_issues_receipts_with_no_exam(
    linked: Session, stored_maya: Profile, git_repo: TempRepo
) -> None:
    quiet = dataclasses.replace(
        linked, settings=dataclasses.replace(linked.settings, exam_mode=ExamMode.OFF)
    )
    git_repo.commit({"app/util.py": UTIL}, "Add util")

    report = verify_repo(quiet, stored_maya, git_repo)

    assert report.issued[0].receipt.exam_status is ExamStatus.NONE


def test_exam_mode_background_issues_pending_receipts(
    linked: Session, stored_maya: Profile, git_repo: TempRepo
) -> None:
    waiting = dataclasses.replace(
        linked, settings=dataclasses.replace(linked.settings, exam_mode=ExamMode.BACKGROUND)
    )
    git_repo.commit({"app/util.py": UTIL}, "Add util")

    report = verify_repo(waiting, stored_maya, git_repo)

    assert report.issued[0].receipt.exam_status is ExamStatus.PENDING


def test_a_claimed_step_backed_by_evidence_becomes_evidenced_and_linked(
    linked: Session, stored_maya: Profile, git_repo: TempRepo
) -> None:
    path = refresh_path(linked, stored_maya).path
    claimed = claim(linked, stored_maya.id, path, PYTHON_1)
    git_repo.commit({"app/util.py": UTIL}, "Add util")

    report = verify_repo(linked, stored_maya, git_repo)

    [issued] = report.issued
    assert issued.receipt.id == claimed.id
    assert issued.receipt.proof is Proof.EVIDENCED
    assert issued.receipt.created_at == claimed.created_at
    assert claimed.id is not None
    assert len(linked.store.receipts.list_hits(claimed.id)) == 3


def test_a_claimed_step_without_evidence_stays_claimed(
    linked: Session, stored_maya: Profile, git_repo: TempRepo
) -> None:
    path = refresh_path(linked, stored_maya).path
    claimed = claim(linked, stored_maya.id, path, PYTHON_1)
    git_repo.commit({"app/other.py": "x = 1\n"}, "Add other")

    report = verify_repo(linked, stored_maya, git_repo)

    assert report.issued == ()
    assert linked.store.receipts.list_for(stored_maya.id) == {PYTHON_1: claimed}


def test_a_skipped_step_is_left_alone_even_with_evidence(
    linked: Session, stored_maya: Profile, git_repo: TempRepo
) -> None:
    path = refresh_path(linked, stored_maya).path
    skipped = linked.store.receipts.save(
        dataclasses.replace(
            claim(linked, stored_maya.id, path, PYTHON_1), skipped_reason="I know it."
        ),
        (),
    )
    git_repo.commit({"app/util.py": UTIL}, "Add util")

    report = verify_repo(linked, stored_maya, git_repo)

    assert report.issued == ()
    assert linked.store.receipts.list_for(stored_maya.id) == {PYTHON_1: skipped}


def test_the_view_counts_the_receipts_just_issued(
    linked: Session, stored_maya: Profile, git_repo: TempRepo
) -> None:
    git_repo.commit({"app/util.py": UTIL}, "Add util")

    report = verify_repo(linked, stored_maya, git_repo)

    assert report.view is not None
    assert report.view.progress.by_proof[Proof.EVIDENCED] == 1
    assert report.view.progress.steps[0].state is StepState.DONE
    assert report.view.diff is None


def test_the_view_keeps_the_diff_of_a_revision_the_verify_saved(
    linked: Session, stored_maya: Profile, git_repo: TempRepo
) -> None:
    git_repo.commit({"app/util.py": UTIL}, "Add util")
    first = verify_repo(linked, stored_maya, git_repo)
    set_skill(linked, stored_maya, "Java", 2, 1)
    git_repo.commit({"app/more.py": "x = 1\n"}, "Add more")

    report = verify_repo(linked, load_profile(linked, "maya"), git_repo)

    assert first.view is not None
    assert report.view is not None
    keys = tuple(entry.step.key for entry in report.view.progress.steps)
    assert (report.view.revision, report.view.reason) == (2, "Java level set to 2")
    assert report.view.diff == PathDiff((), (), keys, (PYTHON_1,))
