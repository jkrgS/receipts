from receipts.domain.profile import Profile
from receipts.evidence.detectors import COMMIT_REGISTRY
from receipts.service.planning import refresh_path
from receipts.service.profiles import load_profile, remove_skill
from receipts.service.progress import describe_detector, describe_proof
from receipts.service.session import Session

CONVENTIONAL = "git.conventional_commit"


def test_a_commit_detector_is_described_by_its_description() -> None:
    assert describe_detector(CONVENTIONAL) == COMMIT_REGISTRY[CONVENTIONAL].description


def test_the_proof_of_a_commit_step_names_what_to_commit_and_how_many(
    session: Session, stored_maya: Profile
) -> None:
    remove_skill(session, stored_maya, "Git")
    steps = refresh_path(session, load_profile(session, "maya")).path.steps
    step = next(step for step in steps if step.key == "git:1:commit-messages")

    assert describe_proof(step) == (f"{COMMIT_REGISTRY[CONVENTIONAL].description} \u00d75",)
