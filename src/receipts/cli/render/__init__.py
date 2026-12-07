"""All terminal output: the Rich consoles, tables and panels. No decisions live here."""

from rich.console import Console

console = Console()


def print_version(version: str) -> None:
    """Print the program name and version."""
    console.print(f"receipts {version}", markup=False, highlight=False)
