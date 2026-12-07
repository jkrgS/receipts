"""Detectors for the written notes that stand in for code a detector can't read."""

import re
from collections.abc import Iterator

from receipts.evidence.detectors.framework import FileContext, Match, detector

_NOTE_PATH = re.compile(r"(?:^|/)learning/([^/]+)/level-([1-5])\.md$")
_MIN_WORDS = 120


@detector(
    "notes.level_note",
    description="a learning note of 120 words or more",
    paths="*learning/*/level-*.md",
)
def find_level_notes(context: FileContext) -> Iterator[Match]:
    """Match a learning note of 120 words or more."""
    found = _NOTE_PATH.search(context.path)
    if found and len(context.text.split()) >= _MIN_WORDS:
        yield Match(1, len(context.lines), f"{found[1]}/level-{found[2]}")
