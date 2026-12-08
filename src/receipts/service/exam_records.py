"""Reading an exam or defense a receipt keeps, showing it, and writing the template question."""

from collections.abc import Sequence
from datetime import UTC, datetime

from receipts.domain.exams import (
    CitedLine,
    DefenseView,
    ExamView,
    GradeMark,
    GradeView,
    QuestionView,
    VerdictOutcome,
    VerdictView,
)
from receipts.domain.hits import Hit
from receipts.domain.path import Step
from receipts.domain.profile import Profile
from receipts.domain.receipts import Receipt
from receipts.errors import ReceiptsError
from receipts.examiner.grounding import norm
from receipts.examiner.schema import (
    Citation,
    Defense,
    ExamOutcome,
    ExamRecord,
    Excerpt,
    Grade,
    Question,
    Verdict,
)
from receipts.examiner.service import Answer
from receipts.service.planning import PathView
from receipts.service.session import Session

_QUOTE_CAP = 160
_TEXT_CAP = 300
_PLACE_CAP = 120
_MIN_QUOTE = 3
_SHORT_SHA = 7
_TEMPLATE_POINTS = ["what the line does", "what would break without it"]
_TEMPLATE_ASK = " What does it do, and what would break without it?"


def read_record(receipt: Receipt) -> ExamRecord | None:
    """Return the verdict a receipt keeps, or None when it has none."""
    if receipt.verdict_json is None:
        return None
    return ExamRecord.model_validate_json(receipt.verdict_json)


def view_record(record: ExamRecord, hits: Sequence[Hit]) -> VerdictView:
    """Copy a stored verdict into the view the CLI shows, with the sha of each commit citation."""
    verdict = record.verdict
    return VerdictView(
        outcome=VerdictOutcome(verdict.outcome),
        level=verdict.demonstrated_level,
        reasoning=verdict.reasoning,
        citations=tuple(_cite(cite, hits) for cite in verdict.citations),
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


def view_outcome(outcome: ExamOutcome, hits: Sequence[Hit]) -> ExamView:
    """Copy an exam's outcome into the view the CLI shows."""
    if (record := make_record(outcome)) is not None:
        return ExamView(view_record(record, hits), None)
    return ExamView(None, outcome.failure)


def read_defense(receipt: Receipt) -> Defense | None:
    """Return the defense a receipt keeps, or None when it has none."""
    if receipt.defense_json is None:
        return None
    return Defense.model_validate_json(receipt.defense_json)


def build_template_question(evidence: Sequence[Excerpt]) -> Question:
    """Ask, with no model, about the first line the developer wrote that is long enough to quote."""
    for excerpt in evidence:
        for number, text in enumerate(excerpt.lines, start=excerpt.line_start):
            quote = text.strip()[:_QUOTE_CAP]
            if number in excerpt.added and len(quote) >= _MIN_QUOTE:
                return Question(
                    question=_write_template_text(excerpt, number, quote),
                    focus=Citation(path=excerpt.path, line=number, quote=quote),
                    key_points=list(_TEMPLATE_POINTS),
                )
    raise ReceiptsError("The evidence holds no line you wrote to ask about.")


def view_question(
    question: Question, asked_by: str | None, failure: str | None, hits: Sequence[Hit]
) -> QuestionView:
    """Copy a question into the view the CLI shows, with who asked it or why the template did."""
    return QuestionView(question.question, _cite(question.focus, hits), asked_by, failure)


def view_grade(answer: Answer[Grade]) -> GradeView:
    """Copy a grading run into the view the CLI shows: a mark, or the failure that left none."""
    if answer.output is None:
        return GradeView(None, "", (), None, answer.failure)
    return _make_grade_view(answer.output, answer.model)


def view_defense(defense: Defense) -> DefenseView:
    """Copy a stored defense into the view the CLI shows."""
    grade = None if defense.grade is None else _make_grade_view(defense.grade, defense.graded_by)
    return DefenseView(defense.question.question, defense.answer, grade)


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


def _cite(citation: Citation, hits: Sequence[Hit]) -> CitedLine:
    """Copy a citation, and name the commit of one that has no path: the commit hit it quotes."""
    commit = "" if citation.path else _find_commit(citation.quote, hits)
    return CitedLine(citation.path, citation.line, citation.quote, commit)


def _find_commit(quote: str, hits: Sequence[Hit]) -> str:
    """Return the short sha of the first commit hit that holds the quote, else of the first."""
    subjects = [hit for hit in hits if not hit.path]
    wanted = norm(quote)
    chosen = next((hit for hit in subjects if wanted in norm(hit.excerpt)), None)
    if chosen is None and subjects:
        chosen = subjects[0]
    return "" if chosen is None else chosen.commit_sha[:_SHORT_SHA]


def _write_template_text(excerpt: Excerpt, number: int, quote: str) -> str:
    """Write the template question, cutting a long place, then the quote, to fit the cap."""
    where = f"{excerpt.path} line {number}" if excerpt.path else f"commit {excerpt.commit}"
    if len(where) > _PLACE_CAP:
        where = "…" + where[-(_PLACE_CAP - 1) :]
    head = f"In {where} you wrote: "
    room = _TEXT_CAP - len(head) - len(_TEMPLATE_ASK)
    return f"{head}{quote[:room]}{_TEMPLATE_ASK}"


def _make_grade_view(grade: Grade, graded_by: str | None) -> GradeView:
    """Copy a grade into the view the CLI shows."""
    return GradeView(
        GradeMark(grade.outcome), grade.feedback, tuple(grade.missed_points), graded_by, None
    )


def _get_recency(receipt: Receipt) -> tuple[datetime, int]:
    """Order receipts by when they were saved, then by row."""
    return receipt.updated_at or datetime.min.replace(tzinfo=UTC), receipt.id or 0
