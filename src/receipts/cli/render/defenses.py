"""Output for defenses: the question asked, the grade given, and a defense a receipt keeps."""

from collections.abc import Sequence

from receipts.cli.render import console
from receipts.cli.render.plans import print_revision_panel
from receipts.domain.exams import DefenseView, GradeView, describe_place
from receipts.domain.path import describe_step
from receipts.domain.progress import Proof
from receipts.domain.skills import SkillGraph
from receipts.service.defending import DefenseResult, DefenseStart, DefenseTarget
from receipts.service.planning import PathView

_BODY = 2


def print_target(target: DefenseTarget, graph: SkillGraph) -> None:
    """Show the revision panel, if the path changed, then say the question is being asked for."""
    print_revision_panel(target.view, graph)
    console.print("Asking the examiner for a question…")


def print_question(start: DefenseStart, graph: SkillGraph) -> None:
    """Show the question, the line it is about, and the prompt for the answer."""
    shown = start.shown
    head = f"Question on {describe_step(start.target.step, graph)}"
    if shown.asked_by is not None:
        console.print(f"{head}, asked by {shown.asked_by}:")
    else:
        console.print(f"{head} (the examiner is unavailable: {shown.failure}):")
    console.print(f"{' ' * _BODY}{shown.text}", soft_wrap=True)
    console.print(f"{' ' * _BODY}{describe_place(shown.focus)}", soft_wrap=True)
    console.print(f"{' ' * _BODY}{start.focus_line}", soft_wrap=True)
    console.print("Your answer; an empty line ends it:")


def print_grading() -> None:
    """Say the answer is being graded."""
    console.print("Grading your answer…")


def print_grade_block(grade: GradeView, indent: int) -> None:
    """Show a grade and its feedback, or why grading waits, indented by `indent`."""
    pad = " " * indent
    if grade.mark is None:
        console.print(f"{pad}Grading pending: {grade.failure}")
        console.print(f"{pad}{' ' * _BODY}Your answer is saved; receipts exam --pending grades it.")
        return
    console.print(f"{pad}Grade: {grade.mark} · {grade.graded_by}")
    console.print(f"{pad}{' ' * _BODY}{grade.feedback}", soft_wrap=True)
    if grade.missed:
        console.print(f"{pad}{' ' * _BODY}Missed: {'; '.join(grade.missed)}", soft_wrap=True)


def print_result(result: DefenseResult, view: PathView) -> None:
    """Show the grade block, then what the proof saved says: defended, rejected or not yet."""
    print_grade_block(result.grade, 0)
    if result.grade.mark is None:
        return
    title = result.step.template.title
    match result.receipt.proof:
        case Proof.DEFENDED:
            console.print(f"Defended: {title} is now defended.")
        case Proof.REJECTED:
            console.print(
                f"Still rejected: an exam rejected {title} meanwhile. "
                "Commit code that shows the skill, then run receipts verify.",
                soft_wrap=True,
            )
        case _:
            position = view.path.steps.index(result.step) + 1
            console.print(f"Not defended yet: run receipts defend {position} for a new question.")


def print_defense_results(
    results: Sequence[DefenseResult], graph: SkillGraph, *, after_exams: bool
) -> None:
    """Show each defense `exam --pending` graded, a blank line before it unless it comes first."""
    for position, result in enumerate(results):
        if position or after_exams:
            console.print()
        console.print(f"Defense for {describe_step(result.step, graph)}:")
        print_grade_block(result.grade, _BODY)


def print_kept_defense(defense: DefenseView) -> None:
    """Show the defense a receipt keeps: its grade, or that grading waits, and the exchange."""
    grade = defense.grade
    if grade is None:
        console.print("Defense: waiting for grading")
    else:
        console.print(f"Defense: {grade.mark} · {grade.graded_by}")
    console.print(f"{' ' * _BODY}Q: {defense.question}", soft_wrap=True)
    answer_prefix = f"{' ' * _BODY}A: "
    answer = defense.answer.replace("\n", "\n" + " " * len(answer_prefix))
    console.print(f"{answer_prefix}{answer}", soft_wrap=True)
