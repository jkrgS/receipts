"""Output for hits: where each one sits in its file, or which commit's subject it is."""

from collections.abc import Iterable

from receipts.cli.render import console
from receipts.domain.hits import SHORT_SHA, Hit, describe_lines


def describe_hit(hit: Hit) -> str:
    """Return a commit hit as `commit {sha}: {subject}`, any other as `path:lines · detector`."""
    if not hit.path:
        return f"commit {hit.commit_sha[:SHORT_SHA]}: {hit.excerpt}"
    return f"{hit.path}:{describe_lines(hit)} · {hit.detector}"


def print_hit_lines(hits: Iterable[Hit]) -> None:
    """Show each hit as `describe_hit` reads it, indented under its receipt."""
    for hit in hits:
        console.print(f"  {describe_hit(hit)}", soft_wrap=True)
