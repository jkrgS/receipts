"""Verifying a repository: scan its new commits, then issue a receipt for each step they prove."""

import dataclasses
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from receipts.domain.exams import ExamView
from receipts.domain.hits import StoredHit
from receipts.domain.path import Step
from receipts.domain.profile import Profile, RepoLink
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus, Receipt
from receipts.errors import ReceiptsError, format_path
from receipts.evidence.git import GitRepo
from receipts.evidence.match import requirements_met
from receipts.service.examining import examine_receipt, hold_exam_lock, start_background_exam
from receipts.service.planning import PathView, refresh_path, require_goal
from receipts.service.scanning import ScanReport, scan_repo
from receipts.service.session import Session
from receipts.settings import ExamMode

_IN_BACKGROUND = "Exams run in the background; receipts status counts the ones still pending."
_SKIPPED = "Exams skipped; run receipts exam --pending when you're ready."


@dataclass(frozen=True, slots=True)
class IssuedReceipt:
    """A receipt that a verify issued, with the hits that met its step's proof."""

    step: Step
    receipt: Receipt
    hits: tuple[StoredHit, ...]
    exam: ExamView | None = None


@dataclass(frozen=True, slots=True)
class VerifyReport:
    """What a verify did: the scan, the receipts issued, and the path as it stands after."""

    repo: RepoLink
    scan: ScanReport
    issued: tuple[IssuedReceipt, ...]
    view: PathView | None
    deferred: str | None = None
    background_started: bool = False


def find_repo(session: Session, profile: Profile, start: Path) -> RepoLink:
    """Return the profile's link to the repository around `start`, or raise if it isn't linked."""
    root = GitRepo.discover(start).root
    for link in session.store.repos.list_for(profile.id):
        if link.root == root:
            return link
    raise ReceiptsError(
        f"{format_path(root)} is not linked to {profile.handle}.",
        f"Run receipts link {format_path(root)} first.",
    )


@dataclass(frozen=True, slots=True)
class _Examined:
    """The receipts after their exam step, why no exam ran here, and whether one started apart."""

    issued: tuple[IssuedReceipt, ...]
    deferred: str | None = None
    background_started: bool = False


def verify(
    session: Session,
    profile: Profile,
    repo: RepoLink,
    *,
    exam: bool = True,
    background: bool = False,
) -> VerifyReport:
    """Scan the new commits, issue a receipt for each step they prove, and examine them."""
    require_goal(profile)
    scan = scan_repo(session, repo)
    if scan.head is None:
        return VerifyReport(repo, scan, (), None)
    planned = refresh_path(session, profile)
    examined = _examine_issued(
        session,
        profile,
        _issue_receipts(session, profile, planned),
        exam=exam,
        background=background,
    )
    view = dataclasses.replace(refresh_path(session, profile), diff=planned.diff)
    return VerifyReport(
        repo, scan, examined.issued, view, examined.deferred, examined.background_started
    )


def _examine_issued(
    session: Session,
    profile: Profile,
    issued: tuple[IssuedReceipt, ...],
    *,
    exam: bool,
    background: bool,
) -> _Examined:
    """Examine the new receipts now, start their exams in the background, or say why not."""
    mode = session.settings.exam_mode
    if background and mode is ExamMode.INLINE:
        mode = ExamMode.BACKGROUND
    if not issued or mode is ExamMode.OFF:
        return _Examined(issued)
    if not exam:
        return _Examined(issued, _SKIPPED)
    if mode is ExamMode.BACKGROUND:
        start_background_exam(session.settings, profile.handle)
        return _Examined(issued, _IN_BACKGROUND, background_started=True)
    with hold_exam_lock(session.settings):
        results = [examine_receipt(session, item.step, item.receipt, item.hits) for item in issued]
    return _Examined(tuple(IssuedReceipt(r.step, r.receipt, r.hits, r.exam) for r in results))


def _issue_receipts(
    session: Session, profile: Profile, planned: PathView
) -> tuple[IssuedReceipt, ...]:
    """Save an evidenced receipt for each step whose proof the counted hits meet, in path order."""
    store = session.store
    receipts = store.receipts.list_for(profile.id)
    detectors = {req.detector for step in planned.path.steps for req in step.template.proof}
    hits = store.hits.list_for(profile.id, detectors)
    status = ExamStatus.NONE if session.settings.exam_mode is ExamMode.OFF else ExamStatus.PENDING
    issued: list[IssuedReceipt] = []
    for step in planned.path.steps:
        counted = _list_counted_hits(session, receipts.get(step.key), hits)
        met = requirements_met(step.template.proof, counted)
        if met is None:
            continue
        newest = max(met, key=lambda hit: (hit.committed_at, hit.id))
        receipt = Receipt(
            id=None,
            profile_id=profile.id,
            step_key=step.key,
            skill_id=step.template.skill_id,
            level=step.template.level,
            proof=Proof.EVIDENCED,
            repo_id=newest.repo_id,
            commit_sha=newest.commit_sha,
            exam_status=status,
            exam_note=None,
            skipped_reason=None,
        )
        saved = store.receipts.save(receipt, [hit.id for hit in met])
        issued.append(IssuedReceipt(step, saved, met))
    return tuple(issued)


def _list_counted_hits(
    session: Session, receipt: Receipt | None, hits: Sequence[StoredHit]
) -> Sequence[StoredHit]:
    """Return the hits that may earn a step: all of them, none, or those after a rejection."""
    if receipt is None or (receipt.proof is Proof.CLAIMED and receipt.skipped_reason is None):
        return hits
    if receipt.proof is not Proof.REJECTED:
        return []
    linked = session.store.receipts.list_hits(receipt.id) if receipt.id is not None else []
    newest_id = max((hit.id for hit in linked), default=0)
    return [hit for hit in hits if hit.id > newest_id]
