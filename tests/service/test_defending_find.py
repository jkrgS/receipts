import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.errors import ReceiptsError
from receipts.service.defending import find_defense
from receipts.service.receipts import NoReceiptError, RejectedStepError, claim_step, skip_step
from receipts.service.session import Session
from tests.repos import TempRepo
from tests.service.defending import TITLE, set_proof
from tests.service.examining import PYTHON_1, issue_python_1


@pytest.fixture
def issued(session: Session, stored_maya: Profile, git_repo: TempRepo) -> tuple[Session, Profile]:
    """A session whose profile has python:1 evidenced."""
    issue_python_1(session, stored_maya, git_repo)
    return session, stored_maya


def test_an_evidenced_receipt_is_found_with_its_step_its_hits_and_the_path(
    issued: tuple[Session, Profile],
) -> None:
    session, profile = issued
    receipt = session.store.receipts.list_for(profile.id)[PYTHON_1]
    assert receipt.id is not None

    target = find_defense(session, profile, "1")

    assert target.step.key == PYTHON_1
    assert target.receipt == receipt
    assert target.hits == tuple(session.store.receipts.list_hits(receipt.id))
    assert len(target.hits) == 3
    assert target.view.revision == 1
    assert target.view.path.steps[0] is target.step


def test_an_examined_receipt_is_found_too(issued: tuple[Session, Profile]) -> None:
    session, profile = issued
    set_proof(session, session.store.receipts.list_for(profile.id)[PYTHON_1], Proof.EXAMINED)

    assert find_defense(session, profile, PYTHON_1).receipt.proof is Proof.EXAMINED


def test_a_step_with_no_receipt_has_none_to_defend(session: Session, stored_maya: Profile) -> None:
    with pytest.raises(NoReceiptError) as error:
        find_defense(session, stored_maya, "1")

    assert error.value.message == f"{TITLE} has no receipt yet."
    assert error.value.hint == "Commit the code, then run receipts verify."


def test_a_rejected_receipt_can_only_be_answered_by_new_code(
    issued: tuple[Session, Profile],
) -> None:
    session, profile = issued
    set_proof(session, session.store.receipts.list_for(profile.id)[PYTHON_1], Proof.REJECTED)

    with pytest.raises(RejectedStepError) as error:
        find_defense(session, profile, PYTHON_1)

    assert error.value.message == f"{TITLE} was rejected."


def test_a_defended_receipt_is_never_defended_again(issued: tuple[Session, Profile]) -> None:
    session, profile = issued
    set_proof(session, session.store.receipts.list_for(profile.id)[PYTHON_1], Proof.DEFENDED)

    with pytest.raises(ReceiptsError) as error:
        find_defense(session, profile, PYTHON_1)

    assert (error.value.message, error.value.hint) == (f"{TITLE} is already defended.", None)


@pytest.mark.parametrize("skipped", [False, True], ids=["claimed", "claimed and skipped"])
def test_a_claim_has_no_evidence_to_defend(
    session: Session, stored_maya: Profile, *, skipped: bool
) -> None:
    if skipped:
        skip_step(session, stored_maya, PYTHON_1, "I know it.")
    else:
        claim_step(session, stored_maya, PYTHON_1)

    with pytest.raises(ReceiptsError) as error:
        find_defense(session, stored_maya, PYTHON_1)

    assert (error.value.message, error.value.hint) == (
        f"{TITLE} has no evidence to defend.",
        "Commit the code, then run receipts verify.",
    )
