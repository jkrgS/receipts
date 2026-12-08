"""Output for one receipt: its proof, its hits and the commands that change it."""

from receipts.cli.render import console
from receipts.cli.render.defenses import print_kept_defense
from receipts.cli.render.exams import print_verdict
from receipts.cli.render.hits import describe_hit
from receipts.cli.render.plans import print_revision_panel
from receipts.domain.hits import SHORT_SHA, number_lines
from receipts.domain.path import describe_step
from receipts.domain.receipts import ExamStatus
from receipts.domain.skills import SkillGraph
from receipts.service.receipts import ReceiptDetail, StepChange


def print_receipt(detail: ReceiptDetail, graph: SkillGraph) -> None:
    """Show a receipt, then its hits: a file's with a permalink and code, a commit's as a line."""
    print_revision_panel(detail.view, graph)
    receipt = detail.receipt
    head = f"{describe_step(detail.step, graph)} · {receipt.proof}"
    if receipt.commit_sha is not None:
        head += f" · {receipt.commit_sha[:SHORT_SHA]}"
    console.print(head)
    if receipt.skipped_reason is not None:
        console.print(f"Skipped: {receipt.skipped_reason}")
    if receipt.exam_status is not ExamStatus.NONE:
        waiting = receipt.exam_status is ExamStatus.PENDING and receipt.exam_note is not None
        note = f": {receipt.exam_note}" if waiting else ""
        console.print(f"Exam: {receipt.exam_status}{note}")
    if detail.verdict is not None:
        print_verdict(detail.verdict, 0)
    if detail.defense is not None:
        print_kept_defense(detail.defense)
    for hit, permalink in zip(detail.hits, detail.permalinks, strict=True):
        console.print()
        console.print(describe_hit(hit), soft_wrap=True)
        if not hit.path:
            continue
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
