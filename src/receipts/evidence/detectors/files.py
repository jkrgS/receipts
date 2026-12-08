"""Helpers for detectors that read files as lines of text, and path rules they share."""

import re
from collections.abc import Iterator
from fnmatch import fnmatchcase

from receipts.evidence.detectors.framework import FileContext, Match, get_file_name

DOCKERFILES = ("Dockerfile*", "*.Dockerfile")
COMPOSE_FILES = ("compose.y*ml", "docker-compose.y*ml")


def is_test_file(path: str) -> bool:
    """Return whether the last part of the path is `test_*.py`, `*_test.py` or `conftest.py`."""
    name = get_file_name(path)
    return fnmatchcase(name, "test_*.py") or fnmatchcase(name, "*_test.py") or name == "conftest.py"


def is_dockerfile(path: str) -> bool:
    """Return whether the last part of the path is `Dockerfile*` or `*.Dockerfile`."""
    name = get_file_name(path)
    return any(fnmatchcase(name, glob) for glob in DOCKERFILES)


def match_whole_file(context: FileContext) -> Iterator[Match]:
    """Yield one match over every line, with the path as symbol; an empty file has none."""
    if context.lines:
        yield Match(1, len(context.lines), context.path)


def match_lines(context: FileContext, pattern: re.Pattern[str]) -> Iterator[Match]:
    """Yield a one-line match, with the path as symbol, for each line the pattern is found in."""
    for number, line in enumerate(context.lines, 1):
        if pattern.search(line):
            yield Match(number, number, context.path)
