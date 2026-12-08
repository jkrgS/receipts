"""Use cases on one receipt: claim a step, skip it, or show the proof behind it."""

import dataclasses
from dataclasses import dataclass

from receipts.domain.exams import DefenseView, VerdictView
from receipts.domain.hits import StoredHit, build_permalink
from receipts.domain.path import Step, find_step
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus, Receipt
from receipts.errors import ReceiptsError
from receipts.service.exam_records import read_defense, read_record, view_defense, view_record
from receipts.service.planning import PathView, refresh_path
from receipts.service.session import Session


class NoReceiptError(ReceiptsError):
    """A step that has no receipt to show."""

    def __init__(self, title: str) -> None:
        super().__init__(
            f"{title} has no receipt yet.", "Commit the code, then run receipts verify."
        )


class RejectedStepError(ReceiptsError):
    """A step whose receipt was rejected, which only new code can answer."""

    def __init__(self, title: str) -> None:
        super().__init__(
            f"{title} was rejected.", "Commit code that shows the skill, then run receipts verify."
        )


@dataclass(frozen=True, slots=True)
class StepChange:
    """A step a command changed: the path from before the change, and the receipt as saved."""

    view: PathView
    step: Step
    receipt: Receipt


@dataclass(frozen=True, slots=True)
class ReceiptDetail:
    """A receipt with its hits, and a permalink for each hit that has one."""

    view: PathView
    step: Step
    receipt: Receipt
    hits: tuple[StoredHit, ...]
    permalinks: tuple[str | None, ...]
    verdict: VerdictView | None = None
    defense: DefenseView | None = None


def claim_step(session: Session, profile: Profile, step_text: str) -> StepChange:
    """Mark a step done without evidence."""
    view, step, receipt = _find_receipt(session, profile, step_text)
    title = step.template.title
    if receipt is not None:
        match (receipt.proof, receipt.skipped_reason):
            case (Proof.CLAIMED, None):
                raise ReceiptsError(f"{title} is already claimed.")
            case (Proof.CLAIMED, _):
                pass  # a skipped step can still be claimed
            case (Proof.REJECTED, _):
                raise RejectedStepError(title)
            case _:
                raise ReceiptsError(f"{title} already has a receipt: {receipt.proof}.")
    return StepChange(view, step, _save_claim(session, profile, step, None))


def skip_step(session: Session, profile: Profile, step_text: str, reason: str) -> StepChange:
    """Mark a step skipped, with the reason; code that was rejected can never earn it later."""
    reason = reason.strip()
    if not reason:
        raise ReceiptsError("A skip needs a reason.", "Pass --reason TEXT.")
    view, step, receipt = _find_receipt(session, profile, step_text)
    if receipt is None or receipt.proof is Proof.CLAIMED:
        return StepChange(view, step, _save_claim(session, profile, step, reason))
    if receipt.proof is not Proof.REJECTED and receipt.skipped_reason is None:
        raise ReceiptsError(
            f"{step.template.title} already has a receipt: {receipt.proof}.",
            "A step with evidence counts as done; there is nothing to skip.",
        )
    kept = dataclasses.replace(receipt, skipped_reason=reason)
    return StepChange(view, step, session.store.receipts.save(kept, None))


def show_receipt(session: Session, profile: Profile, step_text: str) -> ReceiptDetail:
    """Return a step's receipt with its hits and their GitHub permalinks."""
    view, step, receipt = _find_receipt(session, profile, step_text)
    if receipt is None or receipt.id is None:
        raise NoReceiptError(step.template.title)
    hits = tuple(session.store.receipts.list_hits(receipt.id))
    remotes = {link.id: link.remote_url for link in session.store.repos.list_for(profile.id)}
    permalinks = tuple(build_permalink(remotes.get(hit.repo_id), hit) for hit in hits)
    record = read_record(receipt)
    verdict = None if record is None else view_record(record, hits)
    defense = read_defense(receipt)
    return ReceiptDetail(
        view=view,
        step=step,
        receipt=receipt,
        hits=hits,
        permalinks=permalinks,
        verdict=verdict,
        defense=None if defense is None else view_defense(defense),
    )


def _find_receipt(
    session: Session, profile: Profile, step_text: str
) -> tuple[PathView, Step, Receipt | None]:
    """Refresh the path, and return it with the step the text names and that step's receipt."""
    view = refresh_path(session, profile)
    step = find_step(view.path, step_text)
    return view, step, session.store.receipts.list_for(profile.id).get(step.key)


def _save_claim(session: Session, profile: Profile, step: Step, reason: str | None) -> Receipt:
    """Save the receipt of a claim, which has no repository, commit, note or links."""
    claim = Receipt(
        id=None,
        profile_id=profile.id,
        step_key=step.key,
        skill_id=step.template.skill_id,
        level=step.template.level,
        proof=Proof.CLAIMED,
        repo_id=None,
        commit_sha=None,
        exam_status=ExamStatus.NONE,
        exam_note=None,
        skipped_reason=reason,
    )
    return session.store.receipts.save(claim, ())
