from receipts.domain.profile import Profile
from receipts.evidence.detectors import COMMIT_REGISTRY
from receipts.service.planning import refresh_path
from receipts.service.progress import describe_detector, describe_proof
from receipts.service.session import Session
from tests.service.maya import drop_git

CONVENTIONAL = "git.conventional_commit"


def test_a_commit_detector_is_described_by_its_description() -> None:
    assert describe_detector(CONVENTIONAL) == COMMIT_REGISTRY[CONVENTIONAL].description


def test_the_proof_of_a_commit_step_names_what_to_commit_and_how_many(
    session: Session, stored_maya: Profile
) -> None:
    steps = refresh_path(session, drop_git(session, stored_maya)).path.steps
    step = next(step for step in steps if step.key == "git:1:commit-messages")

    assert describe_proof(step) == (f"{COMMIT_REGISTRY[CONVENTIONAL].description} \u00d75",)
