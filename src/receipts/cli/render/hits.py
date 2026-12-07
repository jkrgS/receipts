"""Output for hits: where each one sits in its file."""

from collections.abc import Iterable

from receipts.cli.render import console
from receipts.domain.hits import Hit


def describe_lines(hit: Hit) -> str:
    """Return a hit's lines as `3-5`, or the one line a single-line hit covers."""
    if hit.line_start == hit.line_end:
        return str(hit.line_start)
    return f"{hit.line_start}-{hit.line_end}"


def print_hit_lines(hits: Iterable[Hit]) -> None:
    """Show each hit as `path:lines · detector`, indented under its receipt."""
    for hit in hits:
        console.print(f"  {hit.path}:{describe_lines(hit)} · {hit.detector}")
