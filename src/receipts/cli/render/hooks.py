"""Output for the post-commit hook: what `hook install` and `hook uninstall` did."""

from receipts.cli.render import console
from receipts.errors import format_path
from receipts.service.hooks import HookChange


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
