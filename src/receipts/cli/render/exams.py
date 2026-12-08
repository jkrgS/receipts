"""Output for exams: the block that shows a verdict or why there is none."""

from collections.abc import Iterable, Sequence

from receipts.cli.render import console
from receipts.cli.render.defenses import print_defense_results
from receipts.cli.render.hits import print_hit_lines
from receipts.cli.render.plans import print_revision_panel
from receipts.domain.exams import ExamView, VerdictView, describe_outcome, describe_place
from receipts.domain.hits import SHORT_SHA, StoredHit
from receipts.domain.path import Step, describe_step
from receipts.domain.receipts import Receipt
from receipts.domain.skills import SkillGraph
from receipts.service.defending import DefenseResult
from receipts.service.examining import ExamResult
from receipts.service.planning import PathView

_BODY = 2


def print_exam_block(exam: ExamView, indent: int) -> None:
    """Show an exam's verdict, or the failure that left it pending, indented by `indent`."""
    if exam.verdict is not None:
        print_verdict(exam.verdict, indent)
    elif exam.failure is not None:
        console.print(f"{' ' * indent}Exam pending: {exam.failure}")
        console.print(
            f"{' ' * (indent + _BODY)}Your receipt counts as evidenced; "
            "run receipts exam --pending to try again."
        )


def print_verdict(verdict: VerdictView, indent: int) -> None:
    """Show a verdict's first line, then its reasoning, citations, gaps and micro-task."""
    outcome = describe_outcome(verdict.outcome)
    console.print(f"{' ' * indent}Verdict: {outcome} · level {verdict.level} · {verdict.model}")
    body = [verdict.reasoning]
    body += [f"Cited {describe_place(cite)}: {cite.quote}" for cite in verdict.citations]
    if verdict.strengths:
        body.append(f"Strengths: {'; '.join(verdict.strengths)}")
    if verdict.gaps:
        body.append(f"Gaps: {'; '.join(verdict.gaps)}")
    body.append(f"Micro-task: {verdict.micro_task}")
    if verdict.failed_models:
        body.append(f"Answered by {verdict.model} after {', '.join(verdict.failed_models)} failed.")
    for line in body:
        console.print(f"{' ' * (indent + _BODY)}{line}")


def print_receipt_summary(
    step: Step,
    receipt: Receipt,
    hits: Iterable[StoredHit],
    exam: ExamView | None,
    graph: SkillGraph,
) -> None:
    """Show a receipt's line, its hits, and its exam block when an exam ran."""
    sha = (receipt.commit_sha or "")[:SHORT_SHA]
    console.print(f"Receipt: {describe_step(step, graph)} · {receipt.proof} · {sha}")
    print_hit_lines(hits)
    if exam is not None:
        print_exam_block(exam, _BODY)


def print_exams(
    view: PathView,
    results: Sequence[ExamResult],
    defenses: Sequence[DefenseResult],
    graph: SkillGraph,
) -> None:
    """Show the revision panel, each exam's receipt, then each defense graded after them."""
    print_revision_panel(view, graph)
    if not results and not defenses:
        console.print("No exams or defenses pending.")
    for position, result in enumerate(results):
        if position:
            console.print()
        print_receipt_summary(result.step, result.receipt, result.hits, result.exam, graph)
    print_defense_results(defenses, graph, after_exams=bool(results))
