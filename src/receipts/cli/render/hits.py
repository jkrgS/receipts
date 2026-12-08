"""Output for hits: where each one sits in its file."""

from collections.abc import Iterable

from receipts.cli.render import console
from receipts.domain.hits import Hit, describe_lines


def print_hit_lines(hits: Iterable[Hit]) -> None:
    """Show each hit as `path:lines · detector`, indented under its receipt."""
    for hit in hits:
        console.print(f"  {hit.path}:{describe_lines(hit)} · {hit.detector}")
