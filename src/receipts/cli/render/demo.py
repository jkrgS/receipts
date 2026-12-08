"""Output for `demo`: the lines it shows, its pause, and where its data ended up."""

import sys
from pathlib import Path

from receipts.cli.render import console
from receipts.errors import format_path


def print_line(text: str) -> None:
    """Show a line of the demo, flushed so the output of the command that follows comes after."""
    console.print(text, style="bold" if text.startswith("#") else "cyan", soft_wrap=True)
    console.file.flush()


def wait_for_enter() -> None:
    """Ask for Enter, and read a line; an input that has ended counts as one."""
    console.print("Press Enter to continue.", style="dim", end=" ")
    console.file.flush()
    sys.stdin.readline()


def print_done(folder: Path) -> None:
    """Say where the demo's data is, and how to look around in it."""
    console.print(
        f"Demo done. Its data is in {format_path(folder)}; delete the folder when you're done, "
        f"or run receipts --home {format_path(folder / 'home')} status to look around.",
        soft_wrap=True,
    )
