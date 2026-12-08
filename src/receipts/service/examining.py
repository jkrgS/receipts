"""Examining receipts: judge the code behind them, save the verdict, and take turns doing it."""

import fcntl
import subprocess
import sys
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, replace

from receipts.domain.exams import ExamView
from receipts.domain.hits import SHORT_SHA, StoredHit
from receipts.domain.path import Step, find_step
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus, Receipt
from receipts.errors import ReceiptsError
from receipts.evidence.match import pick_evidence, requirements_met
from receipts.examiner.context import make_context
from receipts.examiner.schema import ExamContext, ExamOutcome, Excerpt
from receipts.examiner.service import examine
from receipts.service.exam_records import make_record, view_outcome
from receipts.service.planning import PathView, refresh_path
from receipts.service.receipts import NoReceiptError, RejectedStepError
from receipts.service.session import Session
from receipts.settings import Settings


@dataclass(frozen=True, slots=True)
class ExamResult:
    """A receipt as saved after its exam, the hits it was examined on, and what the exam gave."""

    step: Step
    receipt: Receipt
    hits: tuple[StoredHit, ...]
    exam: ExamView


def build_context(session: Session, step: Step, hits: Sequence[StoredHit]) -> ExamContext:
    """Return what the examiner reads: the step's rubric and the hits that best show its proof."""
    template = step.template
    evidence = tuple(
        Excerpt(
            hit.path,
            hit.commit_sha[:SHORT_SHA],
            hit.line_start,
            tuple(hit.excerpt.split("\n")),
            frozenset(hit.added),
        )
        for hit in pick_evidence(template.proof, hits)
    )
    return make_context(session.graph[template.skill_id].name, template, evidence)


def examine_receipt(
    session: Session, step: Step, receipt: Receipt, hits: Sequence[StoredHit]
) -> ExamResult:
    """Examine a receipt on its hits and save what the exam made of it, linked to those hits."""
    outcome = examine(build_context(session, step, hits), session.settings)
    # `defend` may have saved the receipt during the call, so the outcome goes on a fresh copy.
    current = replace(
        session.store.receipts.list_for(receipt.profile_id)[receipt.step_key],
        repo_id=receipt.repo_id,
        commit_sha=receipt.commit_sha,
    )
    saved = session.store.receipts.save(_apply_outcome(current, outcome), [hit.id for hit in hits])
    return ExamResult(step, saved, tuple(hits), view_outcome(outcome, hits))


def examine_step(session: Session, profile: Profile, step_text: str) -> tuple[PathView, ExamResult]:
    """Examine one evidenced step, on the freshest evidence the profile has for it."""
    view = refresh_path(session, profile)
    step = find_step(view.path, step_text)
    receipt = session.store.receipts.list_for(profile.id).get(step.key)
    title = step.template.title
    if receipt is None:
        raise NoReceiptError(title)
    match receipt.proof:
        case Proof.REJECTED:
            raise RejectedStepError(title)
        case Proof.CLAIMED:
            raise ReceiptsError(
                f"{title} has no evidence to examine.", "Commit the code, then run receipts verify."
            )
        case Proof.EXAMINED | Proof.DEFENDED:
            raise ReceiptsError(f"{title} is already {receipt.proof}.")
    receipt, hits = _find_freshest(session, profile, step, receipt)
    return view, examine_receipt(session, step, receipt, hits)


def examine_pending(session: Session, profile: Profile) -> tuple[PathView, tuple[ExamResult, ...]]:
    """Examine every receipt whose exam is pending and whose step is on the path, in path order."""
    view = refresh_path(session, profile)
    receipts = session.store.receipts.list_for(profile.id)
    results = []
    for step in view.path.steps:
        receipt = receipts.get(step.key)
        if receipt is not None and receipt.exam_status is ExamStatus.PENDING:
            results.append(examine_receipt(session, step, receipt, list_linked(session, receipt)))
    return view, tuple(results)


def start_background_exam(settings: Settings, handle: str) -> None:
    """Start `receipts exam --pending` apart from this process, logging to the failure log."""
    settings.log_path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        sys.executable,
        "-P",  # keeps the working folder off the path, so a learner's receipts.py can't stand in
        "-m",
        "receipts",
        "--home",
        str(settings.home),
        "--profile",
        handle,
        "exam",
        "--pending",
        "--quiet",
    ]
    with settings.log_path.open("ab") as log:
        subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
            start_new_session=True,
        )


@contextmanager
def hold_exam_lock(settings: Settings) -> Iterator[None]:
    """Hold the exam lock, waiting for whoever has it, so runs take turns."""
    settings.home.mkdir(parents=True, exist_ok=True)
    with (settings.home / "exam.lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def _apply_outcome(receipt: Receipt, outcome: ExamOutcome) -> Receipt:
    """Return the receipt as the exam leaves it: examined, rejected, or still waiting."""
    record = make_record(outcome)
    if record is None:
        return replace(receipt, exam_status=ExamStatus.PENDING, exam_note=outcome.failure)
    proof, note = receipt.proof, None
    match record.verdict.outcome:
        case "pass":
            proof = Proof.DEFENDED if receipt.proof is Proof.DEFENDED else Proof.EXAMINED
        case "needs_work":
            pass
        case "not_evidence":
            proof, note = Proof.REJECTED, record.verdict.reasoning
    return replace(
        receipt,
        proof=proof,
        exam_status=ExamStatus.DONE,
        exam_note=note,
        verdict_json=record.model_dump_json(),
    )


def _find_freshest(
    session: Session, profile: Profile, step: Step, receipt: Receipt
) -> tuple[Receipt, tuple[StoredHit, ...]]:
    """Return the receipt and the hits to examine: the newest code that meets the step's proof."""
    linked = list_linked(session, receipt)
    proof = step.template.proof
    hits = session.store.hits.list_for(profile.id, {req.detector for req in proof})
    fresh = requirements_met(proof, hits)
    if fresh is None or fresh == linked:
        return receipt, linked
    newest = max(fresh, key=lambda hit: (hit.committed_at, hit.id))
    return replace(receipt, repo_id=newest.repo_id, commit_sha=newest.commit_sha), fresh


def list_linked(session: Session, receipt: Receipt) -> tuple[StoredHit, ...]:
    """Return the hits a saved receipt is linked to."""
    if receipt.id is None:
        return ()
    return tuple(session.store.receipts.list_hits(receipt.id))
