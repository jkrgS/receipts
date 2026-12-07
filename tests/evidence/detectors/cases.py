"""Helpers the detector tests share: files built from source text, and what detectors find."""

from datetime import UTC, datetime

from receipts.domain.hits import Hit
from receipts.evidence.detectors import REGISTRY, Match, build_context, run_file
from receipts.evidence.git import Commit, FileChange

COMMIT = Commit("c" * 40, datetime(2026, 12, 7, 9, 30, tzinfo=UTC), "feat: add code")


def line_count(text: str) -> int:
    """Return how many lines git counts in the text."""
    return len(build_context("x", text).lines)


def make_change(path: str, text: str, added: set[int] | None = None) -> FileChange:
    """Build a change that adds the given lines of the text, or every line."""
    lines = added if added is not None else set(range(1, line_count(text) + 1))
    return FileChange(COMMIT, path, frozenset(lines))


def hits_in(path: str, text: str, added: set[int] | None = None) -> list[Hit]:
    """Run every registered detector over the file, as a commit that added `added` lines."""
    return list(run_file(make_change(path, text, added), text))


def find_symbols(detector_id: str, path: str, text: str) -> list[str]:
    """Return the symbols the detector matches in the file, or none when it skips the path."""
    return [match.symbol for match in _matches(detector_id, path, text)]


def find_spans(detector_id: str, path: str, text: str) -> list[tuple[int, int]]:
    """Return the line ranges the detector matches in the file."""
    return [(match.line_start, match.line_end) for match in _matches(detector_id, path, text)]


def _matches(detector_id: str, path: str, text: str) -> list[Match]:
    registered = REGISTRY[detector_id]
    if not registered.applies_to(path):
        return []
    return list(registered.find(build_context(path, text)))
