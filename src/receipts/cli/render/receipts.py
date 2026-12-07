"""Output for one receipt: its proof, its hits and the commands that change it."""

from receipts.cli.render import console
from receipts.cli.render.plans import print_revision_panel
from receipts.domain.hits import Hit, number_lines
from receipts.domain.path import Step
from receipts.domain.receipts import ExamStatus
from receipts.domain.skills import SkillGraph
from receipts.service.receipts import ReceiptDetail, StepChange


def describe_step(step: Step, graph: SkillGraph) -> str:
    """Return a step's title with its skill and level, as `Typed functions (Python 1)`."""
    template = step.template
    return f"{template.title} ({graph[template.skill_id].name} {template.level})"


def describe_lines(hit: Hit) -> str:
    """Return a hit's lines as `3-5`, or the one line a single-line hit covers."""
    if hit.line_start == hit.line_end:
        return str(hit.line_start)
    return f"{hit.line_start}-{hit.line_end}"


def print_hit_lines(hits: tuple[Hit, ...]) -> None:
    """Show each hit as `path:lines · detector`, indented under its receipt."""
    for hit in hits:
        console.print(f"  {hit.path}:{describe_lines(hit)} · {hit.detector}")


def print_receipt(detail: ReceiptDetail, graph: SkillGraph) -> None:
    """Show a receipt, then each hit with its permalink and its excerpt, numbered."""
    print_revision_panel(detail.view, graph)
    receipt = detail.receipt
    head = f"{describe_step(detail.step, graph)} · {receipt.proof}"
    if receipt.commit_sha is not None:
        head += f" · {receipt.commit_sha[:7]}"
    console.print(head)
    if receipt.skipped_reason is not None:
        console.print(f"Skipped: {receipt.skipped_reason}")
    if receipt.exam_status is not ExamStatus.NONE:
        note = f": {receipt.exam_note}" if receipt.exam_note else ""
        console.print(f"Exam: {receipt.exam_status}{note}")
    for hit, permalink in zip(detail.hits, detail.permalinks, strict=True):
        console.print()
        console.print(f"{hit.path}:{describe_lines(hit)} · {hit.detector}")
        if permalink is not None:
            console.print(permalink, soft_wrap=True)
        for line in number_lines(hit.line_start, hit.excerpt.split("\n"), hit.added):
            console.print(line, soft_wrap=True)


def print_claimed(change: StepChange, graph: SkillGraph) -> None:
    """Show that a step now counts as done, and how to back it with evidence."""
    print_revision_panel(change.view, graph)
    console.print(
        f"Claimed {change.step.template.title}. It counts as done; "
        "commit the code and run receipts verify to back it with evidence."
    )


def print_skipped(change: StepChange, graph: SkillGraph) -> None:
    """Show that a step was skipped, with the reason as saved."""
    print_revision_panel(change.view, graph)
    console.print(f"Skipped {change.step.template.title}: {change.receipt.skipped_reason}")
