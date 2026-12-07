"""Defending a receipt: answer a question about the code behind it, and have the answer graded."""

from collections.abc import Sequence
from dataclasses import dataclass

from receipts.domain.exams import QuestionView
from receipts.domain.hits import StoredHit, number_lines
from receipts.domain.path import Step, find_step
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import Receipt
from receipts.errors import ReceiptsError
from receipts.examiner.grounding import find_excerpt
from receipts.examiner.schema import Citation, Excerpt, Question
from receipts.examiner.service import ask
from receipts.service.exam_records import build_template_question, view_question
from receipts.service.examining import build_context, list_linked
from receipts.service.planning import PathView, refresh_path
from receipts.service.receipts import NoReceiptError, RejectedStepError
from receipts.service.session import Session


@dataclass(frozen=True, slots=True)
class DefenseTarget:
    """A step ready to defend: the path, the step, its receipt and the hits behind it."""

    view: PathView
    step: Step
    receipt: Receipt
    hits: tuple[StoredHit, ...]


@dataclass(frozen=True, slots=True)
class DefenseStart:
    """A question asked: what to show, and what `finish_defense` needs back."""

    target: DefenseTarget
    question: Question  # for finish_defense; the CLI never reads it
    shown: QuestionView
    focus_line: str


def find_defense(session: Session, profile: Profile, step_text: str) -> DefenseTarget:
    """Find an evidenced or examined step to defend, with the hits its receipt links."""
    view = refresh_path(session, profile)
    step = find_step(view.path, step_text)
    receipt = session.store.receipts.list_for(profile.id).get(step.key)
    title = step.template.title
    if receipt is None:
        raise NoReceiptError(title)
    match receipt.proof:
        case Proof.REJECTED:
            raise RejectedStepError(title)
        case Proof.DEFENDED:
            raise ReceiptsError(f"{title} is already defended.")
        case Proof.CLAIMED:
            raise ReceiptsError(
                f"{title} has no evidence to defend.", "Commit the code, then run receipts verify."
            )
    return DefenseTarget(view, step, receipt, list_linked(session, receipt))


def ask_defense(session: Session, target: DefenseTarget) -> DefenseStart:
    """Ask one question about the target's code; the template asks when the examiner can't."""
    ctx = build_context(session, target.step, target.hits)
    answer = ask(ctx, session.settings)
    if answer.output is not None:
        question, shown = answer.output, view_question(answer.output, answer.model, None)
    else:
        question = build_template_question(ctx.evidence)
        shown = view_question(question, None, answer.failure)
    return DefenseStart(target, question, shown, _number_focus(question.focus, ctx.evidence))


def _number_focus(focus: Citation, evidence: Sequence[Excerpt]) -> str:
    """Return the focus line as its excerpt numbers it, or its quote when no excerpt holds it."""
    excerpt = find_excerpt(focus, evidence)
    if excerpt is None:
        return focus.quote
    numbered = number_lines(excerpt.line_start, excerpt.lines, excerpt.added)
    return numbered[focus.line - excerpt.line_start]
