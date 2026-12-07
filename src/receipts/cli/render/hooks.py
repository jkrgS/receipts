"""Output for the post-commit hook: what `hook install` and `hook uninstall` did."""

from receipts.cli.render import console, err_console
from receipts.cli.render.plans import describe_step
from receipts.domain.skills import SkillGraph
from receipts.errors import format_path
from receipts.service.hooks import HookChange
from receipts.service.verifying import IN_BACKGROUND, VerifyReport


def print_installed(change: HookChange) -> None:
    """Say where the hook went, whether the old one runs first, and what each commit does now."""
    console.print(f"Installed the post-commit hook in {format_path(change.hook)}.")
    if change.chained:
        console.print("Your old hook runs first, as post-commit.local.")
    console.print("Each commit now runs receipts verify; exams run in the background.")


def print_uninstalled(change: HookChange) -> None:
    """Say that the hook was removed and the old one restored, or that there was none."""
    if not change.changed:
        console.print(f"No receipts hook in {format_path(change.repo.root)}.")
        return
    console.print(f"Removed the post-commit hook from {format_path(change.hook)}.")
    if change.chained:
        console.print("Restored your old hook.")


def print_hook_report(report: VerifyReport, graph: SkillGraph) -> None:
    """Show one line per receipt a commit earned, and that their exams run in the background."""
    for issued in report.issued:
        console.print(f"receipts: receipt for {describe_step(issued.step, graph)}", soft_wrap=True)
    if report.deferred == IN_BACKGROUND:
        console.print(
            "receipts: exams run in the background; receipts status shows them.", soft_wrap=True
        )


def print_hook_error(message: str) -> None:
    """Show a failure of the hook's run as one line on stderr, with no hint."""
    err_console.print(f"receipts: {message}", soft_wrap=True)
