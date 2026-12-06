"""Checkers for the two rules of `docs/conventions.md` that a tool can verify."""

import re
from collections.abc import Mapping

MAX_WIDTH = 100
MAX_LINES = 200
WORKLOG = ".worklog/README.md"
STARTER_KIT = "docs/challenge/"
COMMITS_PREFIX = "- **Commits:**"
FENCE = re.compile(r"`{3,}|~{3,}")
HEADING = re.compile(r"#{1,6}(\s|$)")


def _count_frontmatter(lines: list[str]) -> int:
    """Return how many leading lines are frontmatter, the closing `---` included."""
    if lines[:1] != ["---"]:
        return 0
    return next((number for number, line in enumerate(lines[1:], 2) if line == "---"), len(lines))


def _is_closing_fence(stripped: str, fence: str) -> bool:
    """Say whether a stripped line closes a fence opened with `fence`, as CommonMark has it."""
    return len(stripped) >= len(fence) and not stripped.strip(fence[0])


def find_wide_lines(path: str, text: str) -> list[str]:
    """Return `<path>:<line> (<width>)` for every prose line wider than MAX_WIDTH.

    The starter kit's files are exempt whole, and so are the forms the conventions list.
    """
    if path.startswith(STARTER_KIT):
        return []
    lines = text.splitlines()
    skipped = _count_frontmatter(lines)
    found: list[str] = []
    fence = ""
    for number, line in enumerate(lines[skipped:], skipped + 1):
        stripped = line.strip()
        if fence:
            if _is_closing_fence(stripped, fence):
                fence = ""
        elif opening := FENCE.match(stripped):
            fence = opening[0]
        elif len(line) > MAX_WIDTH and not (
            stripped.startswith("|")
            or HEADING.match(stripped)
            or (path == WORKLOG and line.startswith(COMMITS_PREFIX))
        ):
            found.append(f"{path}:{number} ({len(line)})")
    return found


def find_long_modules(files: Mapping[str, str]) -> list[str]:
    """Return `<path> (<n> lines)` for every text with more than MAX_LINES lines."""
    counts = {path: len(text.splitlines()) for path, text in files.items()}
    return [f"{path} ({count} lines)" for path, count in counts.items() if count > MAX_LINES]
