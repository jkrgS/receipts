import dataclasses
from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus
from receipts.errors import ReceiptsError
from receipts.service.receipts import RejectedStepError, StepChange, claim_step
from receipts.service.session import Session
from tests.service.receipts import KEY, save_proof
from tests.store.records import make_hit


def test_a_step_with_no_receipt_is_claimed_without_evidence(
    session: Session, stored_maya: Profile
) -> None:
    change = claim_step(session, stored_maya, "4")

    assert isinstance(change, StepChange)
    assert change.step.key == "automation-testing:1:first-tests"
    assert change.step.template.title == "Your first pytest tests"
    receipt = change.receipt
    assert receipt.id is not None
    assert (receipt.proof, receipt.exam_status) == (Proof.CLAIMED, ExamStatus.NONE)
    assert (receipt.repo_id, receipt.commit_sha, receipt.exam_note, receipt.skipped_reason) == (
        None,
        None,
        None,
        None,
    )
    assert session.store.receipts.list_for(stored_maya.id) == {change.step.key: receipt}
    assert session.store.receipts.list_hits(receipt.id) == []


def test_the_change_holds_the_path_as_it_was_before_the_claim(
    session: Session, stored_maya: Profile
) -> None:
    change = claim_step(session, stored_maya, "4")

    assert change.view.revision == 1
    assert change.view.progress.by_proof[Proof.CLAIMED] == 0
    assert change.view.progress.remaining_minutes == 724


def test_a_step_is_found_by_its_key_or_the_start_of_it(
    session: Session, stored_maya: Profile
) -> None:
    assert claim_step(session, stored_maya, "Postgresql:1").step.key == "postgresql:1:connect"


def test_a_skipped_claim_can_be_claimed_and_loses_its_skip(
    session: Session, stored_maya: Profile
) -> None:
    skipped = save_proof(session, stored_maya, Proof.CLAIMED, skipped_reason="At work.")

    change = claim_step(session, stored_maya, KEY)

    assert change.receipt.id == skipped.id
    assert (change.receipt.proof, change.receipt.skipped_reason) == (Proof.CLAIMED, None)


def test_claiming_a_skipped_claim_removes_the_links_it_had(
    session: Session, stored_maya: Profile, home: Path
) -> None:
    repo = session.store.repos.link(stored_maya.id, home / "practice", None, None)
    session.store.hits.save(repo.id, [make_hit()])
    [hit] = session.store.hits.list_for(stored_maya.id, ["python.typed_functions"])
    skipped = save_proof(
        session, stored_maya, Proof.CLAIMED, skipped_reason="At work.", hit_ids=(hit.id,)
    )

    claim_step(session, stored_maya, KEY)

    assert skipped.id is not None
    assert session.store.receipts.list_hits(skipped.id) == []


def test_a_claimed_step_cannot_be_claimed_again(session: Session, stored_maya: Profile) -> None:
    claim_step(session, stored_maya, "4")

    with pytest.raises(ReceiptsError) as raised:
        claim_step(session, stored_maya, "4")

    assert raised.value.message == "Your first pytest tests is already claimed."
    assert raised.value.hint is None


@pytest.mark.parametrize("skipped_reason", [None, "At work."])
def test_a_rejected_step_cannot_be_claimed_skipped_or_not(
    session: Session, stored_maya: Profile, skipped_reason: str | None
) -> None:
    rejected = save_proof(session, stored_maya, Proof.REJECTED, skipped_reason=skipped_reason)

    with pytest.raises(RejectedStepError) as raised:
        claim_step(session, stored_maya, KEY)

    assert raised.value.message == "Your first pytest tests was rejected."
    assert raised.value.hint == "Commit code that shows the skill, then run receipts verify."
    assert session.store.receipts.list_for(stored_maya.id) == {KEY: rejected}


@pytest.mark.parametrize("proof", [Proof.EVIDENCED, Proof.EXAMINED, Proof.DEFENDED])
def test_a_step_with_a_higher_proof_cannot_be_claimed(
    session: Session, stored_maya: Profile, proof: Proof
) -> None:
    save_proof(session, stored_maya, proof)

    with pytest.raises(ReceiptsError) as raised:
        claim_step(session, stored_maya, KEY)

    assert raised.value.message == f"Your first pytest tests already has a receipt: {proof.value}."
    assert raised.value.hint is None
    assert session.store.receipts.list_for(stored_maya.id)[KEY].proof is proof


def test_a_step_that_is_not_in_the_path_raises_and_claims_nothing(
    session: Session, stored_maya: Profile
) -> None:
    with pytest.raises(ReceiptsError, match=r"Step 99 is not in the path\."):
        claim_step(session, stored_maya, "99")

    assert session.store.receipts.list_for(stored_maya.id) == {}


def test_claiming_without_a_goal_raises(session: Session, blank_maya: Profile) -> None:
    with pytest.raises(ReceiptsError, match=r"maya has no goal yet\."):
        claim_step(session, dataclasses.replace(blank_maya), "1")
