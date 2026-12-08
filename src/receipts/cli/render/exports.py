"""Output for `export`: the portfolio as written, or where it was saved."""

from pathlib import Path

from receipts.cli.render import console
from receipts.errors import format_path


def print_portfolio(text: str) -> None:
    """Show the portfolio as it is: no markup, emoji or highlight read into it, no link wrapped."""
    console.print(text, markup=False, highlight=False, emoji=False, soft_wrap=True)


def print_written(path: Path) -> None:
    """Say which file the portfolio went to."""
    console.print(f"Wrote {format_path(path)}.", soft_wrap=True)
