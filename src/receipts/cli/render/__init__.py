"""All terminal output: the Rich consoles, tables and panels. No decisions live here."""

from rich import box
from rich.console import Console
from rich.table import Table

console = Console(markup=False, highlight=False, emoji=False)
err_console = Console(stderr=True, markup=False, highlight=False, emoji=False)


def make_table(*headers: str) -> Table:
    """Return an empty table with the headers every command's tables share."""
    return Table(*headers, box=box.SIMPLE_HEAD, header_style="bold", pad_edge=False)


def pluralize(count: int, word: str) -> str:
    """Return the count and the word, with an `s` on the word unless the count is 1."""
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def print_error(message: str, hint: str | None = None) -> None:
    """Print an error and, on its own line, how to fix it, to stderr."""
    err_console.print(f"Error: {message}", style="bold red")
    if hint is not None:
        err_console.print(hint)


def print_hook_error(message: str) -> None:
    """Show a failure of the hook's run as one line on stderr, with no hint."""
    err_console.print(f"receipts: {message}", soft_wrap=True)


def print_version(version: str) -> None:
    """Print the program name and version."""
    console.print(f"receipts {version}")
