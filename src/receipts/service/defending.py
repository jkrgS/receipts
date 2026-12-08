"""Defending a receipt: answer a question about the code behind it, and have the answer graded."""

from collections.abc import Sequence
from dataclasses import dataclass, replace

from receipts.domain.exams import GradeView, QuestionView
from receipts.domain.hits import StoredHit, number_lines
from receipts.domain.path import Step, find_step
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import Receipt
from receipts.errors import ReceiptsError, mask_home
from receipts.evidence.redact import redact
from receipts.examiner.grounding import find_excerpt
from receipts.examiner.schema import Citation, Defense, Excerpt, GradeContext, Question
from receipts.examiner.service import ask, grade
from receipts.service.exam_records import (
    build_template_question,
    read_defense,
    view_grade,
    view_question,
)
from receipts.service.examining import build_context, list_linked
from receipts.service.planning import PathView, refresh_path
from receipts.service.receipts import NoReceiptError, RejectedStepError
from receipts.service.session import Session

_ANSWER_CAP = 1500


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


@dataclass(frozen=True, slots=True)
class DefenseResult:
    """A defense graded: the step, its receipt as saved, and the grade or why there is none."""

    step: Step
    receipt: Receipt
    grade: GradeView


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
        question = answer.output
        shown = view_question(question, answer.model, None, target.hits)
    else:
        question = build_template_question(ctx.evidence)
        shown = view_question(question, None, answer.failure, target.hits)
    return DefenseStart(target, question, shown, _number_focus(question.focus, ctx.evidence))


def finish_defense(session: Session, start: DefenseStart, answer: str) -> DefenseResult:
    """Grade the answer, then save it with its grade; a pass defends an evidenced receipt."""
    answer = answer.strip()[:_ANSWER_CAP]
    if not answer:
        raise ReceiptsError("No answer given.", "Run receipts defend STEP again when you're ready.")
    return _grade_answer(
        session, start.target, start.question, start.shown.asked_by, mask_home(redact(answer))
    )


def grade_pending_defenses(session: Session, profile: Profile) -> tuple[DefenseResult, ...]:
    """Grade every saved answer that waits for a grade, in path order."""
    view = refresh_path(session, profile)
    receipts = session.store.receipts.list_for(profile.id)
    results = []
    for step in view.path.steps:
        receipt = receipts.get(step.key)
        defense = None if receipt is None else read_defense(receipt)
        if receipt is not None and defense is not None and defense.grade is None:
            target = DefenseTarget(view, step, receipt, list_linked(session, receipt))
            results.append(
                _grade_answer(
                    session,
                    target,
                    defense.question,
                    defense.asked_by,
                    defense.answer,
                    save_failure=False,
                )
            )
    return tuple(results)


def _grade_answer(
    session: Session,
    target: DefenseTarget,
    question: Question,
    asked_by: str | None,
    answer: str,
    *,
    save_failure: bool = True,
) -> DefenseResult:
    """Grade a clean answer and save the defense; a failed grading is saved only if asked to."""
    evidence = build_context(session, target.step, target.hits).evidence
    graded = grade(GradeContext(question, answer, evidence), session.settings)
    # An exam may have saved the receipt while the grader ran, so its proof is read again.
    current = session.store.receipts.list_for(target.receipt.profile_id)[target.step.key]
    if graded.output is None and not save_failure:
        return DefenseResult(target.step, current, view_grade(graded))
    defense = Defense(
        question=question,
        answer=answer,
        asked_by=asked_by,
        grade=graded.output,
        graded_by=graded.model,
    )
    lifted = (
        graded.output is not None
        and graded.output.outcome == "pass"
        and current.proof in (Proof.EVIDENCED, Proof.EXAMINED)
    )
    kept = replace(
        current,
        defense_json=defense.model_dump_json(),
        proof=Proof.DEFENDED if lifted else current.proof,
    )
    saved = session.store.receipts.save(kept, None)
    return DefenseResult(target.step, saved, view_grade(graded))


def _number_focus(focus: Citation, evidence: Sequence[Excerpt]) -> str:
    """Return the focus line as its excerpt numbers it, or its quote when no excerpt holds it."""
    excerpt = find_excerpt(focus, evidence)
    if excerpt is None:
        return focus.quote
    numbered = number_lines(excerpt.line_start, excerpt.lines, excerpt.added)
    return numbered[focus.line - excerpt.line_start]
