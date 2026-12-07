import dataclasses
from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus
from receipts.errors import ReceiptsError
from receipts.service.receipts import RejectedStepError, claim_step, skip_step
from receipts.service.session import Session
from tests.service.receipts import KEY, save_proof
from tests.store.records import make_hit


@pytest.fixture
def repo_id(session: Session, stored_maya: Profile, home: Path) -> int:
    """The id of a repository Maya linked, for hits to belong to."""
    return session.store.repos.link(stored_maya.id, home / "practice", None, None).id


def test_a_step_with_no_receipt_gets_a_claim_with_the_stripped_reason(
    session: Session, stored_maya: Profile
) -> None:
    change = skip_step(session, stored_maya, "5", "  I run Postgres at work.  ")

    assert change.step.template.title == "Run Postgres and connect"
    receipt = change.receipt
    assert (receipt.proof, receipt.exam_status) == (Proof.CLAIMED, ExamStatus.NONE)
    assert receipt.skipped_reason == "I run Postgres at work."
    assert session.store.receipts.list_for(stored_maya.id) == {change.step.key: receipt}
    assert change.view.revision == 1


def test_a_claimed_step_takes_the_skip_reason(session: Session, stored_maya: Profile) -> None:
    claimed = claim_step(session, stored_maya, "5").receipt

    change = skip_step(session, stored_maya, "5", "At work.")

    assert (change.receipt.id, change.receipt.proof) == (claimed.id, Proof.CLAIMED)
    assert change.receipt.skipped_reason == "At work."


def test_a_skipped_step_takes_a_new_reason(session: Session, stored_maya: Profile) -> None:
    skip_step(session, stored_maya, "5", "At work.")

    change = skip_step(session, stored_maya, "5", "Still at work.")

    assert change.receipt.skipped_reason == "Still at work."
    assert len(session.store.receipts.list_for(stored_maya.id)) == 1


def test_a_rejected_step_keeps_its_proof_note_and_links_and_takes_the_reason(
    session: Session, stored_maya: Profile, repo_id: int
) -> None:
    session.store.hits.save(repo_id, [make_hit(commit=1), make_hit(commit=2)])
    ids = [
        hit.id for hit in session.store.hits.list_for(stored_maya.id, ["python.typed_functions"])
    ]
    rejected = save_proof(session, stored_maya, Proof.REJECTED, note="Trivial.", hit_ids=tuple(ids))

    change = skip_step(session, stored_maya, KEY, "I know it.")

    assert change.receipt == dataclasses.replace(
        rejected, skipped_reason="I know it.", updated_at=change.receipt.updated_at
    )
    assert change.receipt.proof is Proof.REJECTED
    assert rejected.id is not None
    assert [hit.id for hit in session.store.receipts.list_hits(rejected.id)] == ids


def test_a_rejected_step_that_is_skipped_cannot_then_be_claimed(
    session: Session, stored_maya: Profile
) -> None:
    save_proof(session, stored_maya, Proof.REJECTED)
    skip_step(session, stored_maya, KEY, "I know it.")

    with pytest.raises(RejectedStepError):
        claim_step(session, stored_maya, KEY)


@pytest.mark.parametrize("proof", [Proof.EVIDENCED, Proof.EXAMINED, Proof.DEFENDED])
def test_a_step_with_a_higher_proof_cannot_be_skipped(
    session: Session, stored_maya: Profile, proof: Proof
) -> None:
    save_proof(session, stored_maya, proof)

    with pytest.raises(ReceiptsError) as raised:
        skip_step(session, stored_maya, KEY, "I know it.")

    assert raised.value.message == f"Your first pytest tests already has a receipt: {proof.value}."
    assert raised.value.hint == "A step with evidence counts as done; there is nothing to skip."
    assert session.store.receipts.list_for(stored_maya.id)[KEY].skipped_reason is None


@pytest.mark.parametrize("reason", ["", "   \n"])
def test_a_blank_reason_raises_before_the_step_or_the_path_is_looked_at(
    session: Session, stored_maya: Profile, reason: str
) -> None:
    with pytest.raises(ReceiptsError) as raised:
        skip_step(session, stored_maya, "no such step", reason)

    assert raised.value.message == "A skip needs a reason."
    assert raised.value.hint == "Pass --reason TEXT."
    assert session.store.paths.get_current(stored_maya.id) is None


def test_a_step_that_is_not_in_the_path_raises_and_skips_nothing(
    session: Session, stored_maya: Profile
) -> None:
    with pytest.raises(ReceiptsError, match=r"No step matches 'nope'\."):
        skip_step(session, stored_maya, "nope", "At work.")

    assert session.store.receipts.list_for(stored_maya.id) == {}


def test_a_skipped_receipt_of_any_proof_keeps_everything_and_takes_the_reason(
    session: Session, stored_maya: Profile
) -> None:
    kept = save_proof(session, stored_maya, Proof.EVIDENCED, skipped_reason="At work.")

    change = skip_step(session, stored_maya, KEY, "Still at work.")

    assert change.receipt == dataclasses.replace(
        kept, skipped_reason="Still at work.", updated_at=change.receipt.updated_at
    )


def test_skipping_without_a_goal_raises(session: Session, blank_maya: Profile) -> None:
    with pytest.raises(ReceiptsError, match=r"maya has no goal yet\."):
        skip_step(session, blank_maya, "1", "At work.")
