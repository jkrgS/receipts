"""Reading what a receipt keeps of its exam, and turning an exam into what the CLI shows."""

from datetime import UTC, datetime

from receipts.domain.exams import CitedLine, ExamView, VerdictOutcome, VerdictView
from receipts.domain.path import Step
from receipts.domain.profile import Profile
from receipts.domain.receipts import Receipt
from receipts.examiner.schema import ExamOutcome, ExamRecord, Verdict
from receipts.service.planning import PathView
from receipts.service.session import Session


def read_record(receipt: Receipt) -> ExamRecord | None:
    """Return the verdict a receipt keeps, or None when it has none."""
    if receipt.verdict_json is None:
        return None
    return ExamRecord.model_validate_json(receipt.verdict_json)


def view_record(record: ExamRecord) -> VerdictView:
    """Copy a stored verdict into the view the CLI shows."""
    verdict = record.verdict
    return VerdictView(
        outcome=VerdictOutcome(verdict.outcome),
        level=verdict.demonstrated_level,
        reasoning=verdict.reasoning,
        citations=tuple(CitedLine(cite.path, cite.line, cite.quote) for cite in verdict.citations),
        strengths=tuple(verdict.strengths),
        gaps=tuple(verdict.gaps),
        micro_task=verdict.next_micro_task,
        model=record.model,
        failed_models=record.failed_models,
    )


def make_record(outcome: ExamOutcome) -> ExamRecord | None:
    """Return the record of an exam that gave a verdict, or None for one that failed."""
    match outcome:
        case ExamOutcome(verdict=Verdict() as verdict, model=str() as model):
            return ExamRecord(verdict=verdict, model=model, failed_models=outcome.failed_models)
        case _:
            return None


def view_outcome(outcome: ExamOutcome) -> ExamView:
    """Copy an exam's outcome into the view the CLI shows."""
    if (record := make_record(outcome)) is not None:
        return ExamView(view_record(record), None)
    return ExamView(None, outcome.failure or "the examiner gave no answer")


def find_last_micro_task(
    session: Session, profile: Profile, view: PathView
) -> tuple[Step, str] | None:
    """Return the step whose verdict was saved last, and the micro-task that verdict set."""
    receipts = session.store.receipts.list_for(profile.id)
    judged = []
    for step in view.path.steps:
        receipt = receipts.get(step.key)
        if receipt is None or receipt.skipped_reason is not None:
            continue
        if (record := read_record(receipt)) is not None:
            judged.append((receipt, step, record))
    if not judged:
        return None
    _, step, record = max(judged, key=lambda item: _get_recency(item[0]))
    return step, record.verdict.next_micro_task


def _get_recency(receipt: Receipt) -> tuple[datetime, int]:
    """Order receipts by when they were saved, then by row."""
    return receipt.updated_at or datetime.min.replace(tzinfo=UTC), receipt.id or 0
