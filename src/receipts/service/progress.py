"""Use cases that read progress: the status, and what a step needs as proof."""

from dataclasses import dataclass

from receipts.domain.catalog import Requirement
from receipts.domain.path import Step
from receipts.domain.profile import Profile
from receipts.evidence.detectors import COMMIT_REGISTRY, REGISTRY
from receipts.examiner.limits import describe_limits
from receipts.service.planning import PathView, refresh_path
from receipts.service.session import Session

# Escaped: ruff's RUF001 flags this as a look-alike of x.
_TIMES = "\u00d7"


@dataclass(frozen=True, slots=True)
class StatusView:
    """The path as it stands, how far its ETA moved, and what holds the examiner back."""

    view: PathView
    eta_change: int | None
    examiner: str | None = None


def show_status(session: Session, profile: Profile) -> StatusView:
    """Refresh the path, compare its ETA with the one the last status showed, and remember it."""
    view = refresh_path(session, profile)
    profiles = session.store.profiles
    previous, current = profiles.get_last_eta(profile.id), view.progress.eta
    profiles.set_last_eta(profile.id, current)
    change = (current - previous).days if previous is not None and current is not None else None
    return StatusView(view, change, describe_limits(session.settings))


def describe_proof(step: Step) -> tuple[str, ...]:
    """Say what each requirement of a step asks the learner to commit."""
    return tuple(_describe_requirement(requirement) for requirement in step.template.proof)


def describe_detector(detector_id: str) -> str:
    """Return a detector's description, or its id when none is registered."""
    registered = REGISTRY.get(detector_id) or COMMIT_REGISTRY.get(detector_id)
    return detector_id if registered is None else registered.description


def _describe_requirement(requirement: Requirement) -> str:
    """Return a detector's description with its count and symbol."""
    text = describe_detector(requirement.detector)
    if requirement.min_hits > 1:
        text += f" {_TIMES}{requirement.min_hits}"
    if requirement.symbol is not None:
        text += f" ({requirement.symbol})"
    return text
