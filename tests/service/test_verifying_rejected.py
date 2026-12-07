import dataclasses

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus, Receipt
from receipts.service.session import Session
from tests.practice import MATH, UTIL
from tests.repos import TempRepo
from tests.service.examining import OFFLINE
from tests.service.repos import link_practice, verify_repo

PYTHON_1 = "python:1:typed-functions"


@pytest.fixture
def rejected(session: Session, stored_maya: Profile, git_repo: TempRepo) -> tuple[Session, Receipt]:
    """Maya's python:1 receipt, issued for `app/util.py` and then rejected, links kept."""
    link_practice(session, stored_maya, git_repo)
    git_repo.commit({"app/util.py": UTIL}, "Add util")
    [issued] = verify_repo(session, stored_maya, git_repo).issued
    receipt = dataclasses.replace(
        issued.receipt,
        proof=Proof.REJECTED,
        exam_status=ExamStatus.DONE,
        exam_note="The functions are trivial.",
    )
    return session, session.store.receipts.save(receipt, None)


def test_the_code_a_receipt_was_rejected_for_cannot_earn_it_again(
    rejected: tuple[Session, Receipt], stored_maya: Profile, git_repo: TempRepo
) -> None:
    session, receipt = rejected
    git_repo.commit({"notes.md": "# Notes\n"}, "Add notes")

    report = verify_repo(session, stored_maya, git_repo)

    assert report.issued == ()
    assert session.store.receipts.list_for(stored_maya.id) == {PYTHON_1: receipt}


def test_new_code_earns_a_rejected_step_with_exactly_its_own_hits(
    rejected: tuple[Session, Receipt], stored_maya: Profile, git_repo: TempRepo
) -> None:
    session, receipt = rejected
    git_repo.commit({"app/math.py": MATH}, "Add math")

    report = verify_repo(session, stored_maya, git_repo)

    [issued] = report.issued
    assert (issued.receipt.id, issued.receipt.proof) == (receipt.id, Proof.EVIDENCED)
    assert (issued.receipt.exam_status, issued.receipt.exam_note) == (ExamStatus.PENDING, OFFLINE)
    assert {hit.path for hit in issued.hits} == {"app/math.py"}
    assert receipt.id is not None
    assert session.store.receipts.list_hits(receipt.id) == list(issued.hits)


def test_new_code_that_falls_short_even_with_the_last_rejected_hit_leaves_the_step_rejected(
    rejected: tuple[Session, Receipt], stored_maya: Profile, git_repo: TempRepo
) -> None:
    session, receipt = rejected
    two = "def one(a: int) -> int:\n    return a\n\n\ndef two(a: int) -> int:\n    return a\n"
    git_repo.commit({"app/two.py": two}, "Add two")

    report = verify_repo(session, stored_maya, git_repo)

    assert report.issued == ()
    assert session.store.receipts.list_for(stored_maya.id) == {PYTHON_1: receipt}
    assert receipt.id is not None
    assert len(session.store.receipts.list_hits(receipt.id)) == 3


def test_a_rejected_receipt_with_no_links_counts_every_hit(
    rejected: tuple[Session, Receipt], stored_maya: Profile, git_repo: TempRepo
) -> None:
    session, receipt = rejected
    session.store.receipts.save(receipt, ())
    git_repo.commit({"notes.md": "# Notes\n"}, "Add notes")

    report = verify_repo(session, stored_maya, git_repo)

    [issued] = report.issued
    assert issued.receipt.proof is Proof.EVIDENCED
    assert {hit.path for hit in issued.hits} == {"app/util.py"}


def test_a_rejected_receipt_with_no_id_counts_every_hit(
    rejected: tuple[Session, Receipt],
    stored_maya: Profile,
    git_repo: TempRepo,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session, receipt = rejected
    unsaved = dataclasses.replace(receipt, id=None)
    list_for = session.store.receipts.list_for

    def hide_id(profile_id: int) -> dict[str, Receipt]:
        """Show the rejected receipt without its id, until verify saves the new one."""
        saved = list_for(profile_id)
        return {PYTHON_1: unsaved} if saved[PYTHON_1].proof is Proof.REJECTED else saved

    monkeypatch.setattr(session.store.receipts, "list_for", hide_id)
    git_repo.commit({"notes.md": "# Notes\n"}, "Add notes")

    [issued] = verify_repo(session, stored_maya, git_repo).issued

    assert issued.receipt.proof is Proof.EVIDENCED
    assert {hit.path for hit in issued.hits} == {"app/util.py"}


def test_a_rejected_receipt_that_is_skipped_is_earned_by_new_code(
    rejected: tuple[Session, Receipt], stored_maya: Profile, git_repo: TempRepo
) -> None:
    session, receipt = rejected
    skipped = session.store.receipts.save(
        dataclasses.replace(receipt, skipped_reason="I know it."), None
    )
    git_repo.commit({"notes.md": "# Notes\n"}, "Add notes")
    assert verify_repo(session, stored_maya, git_repo).issued == ()
    assert session.store.receipts.list_for(stored_maya.id) == {PYTHON_1: skipped}
    git_repo.commit({"app/math.py": MATH}, "Add math")

    [issued] = verify_repo(session, stored_maya, git_repo).issued

    assert (issued.receipt.proof, issued.receipt.skipped_reason) == (Proof.EVIDENCED, None)
    assert {hit.path for hit in issued.hits} == {"app/math.py"}
