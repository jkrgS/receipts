"""Detectors for Docker, Compose and GitHub Actions files."""

import re
from collections.abc import Iterator

from receipts.evidence.detectors.files import (
    COMPOSE_FILES,
    DOCKERFILES,
    match_lines,
    match_whole_file,
)
from receipts.evidence.detectors.framework import FileContext, Match, detector

_FROM = re.compile(r"^\s*FROM\s", re.IGNORECASE)
_FROM_AS = re.compile(r"^\s*FROM\s.*\sAS\s+\S+", re.IGNORECASE)
_COPY_FROM = re.compile(r"^\s*COPY\s+(?:--\S+\s+)*--from=", re.IGNORECASE)
_USER = re.compile(r"^\s*USER\s+([^\s:]+)", re.IGNORECASE)
_ON_KEY = re.compile(r"""^(?:on|"on"|'on'):""")
_START = re.compile(r"^\s*(?:CMD|ENTRYPOINT)\s", re.IGNORECASE)
_MATRIX_OR_CACHE = re.compile(r"matrix:|uses:\s+actions/cache|cache:")
_ROOT_USERS = frozenset({"root", "0"})
_MIN_IGNORE_PATTERNS = 3


def _find_lines(context: FileContext, pattern: re.Pattern[str]) -> list[int]:
    return [number for number, line in enumerate(context.lines, 1) if pattern.match(line)]


@detector(
    "docker.multistage",
    description="a multi-stage Dockerfile that copies between stages",
    paths=DOCKERFILES,
)
def find_multistage(context: FileContext) -> Iterator[Match]:
    """Match a Dockerfile with a named stage and a copy from another stage."""
    stages = _find_lines(context, _FROM)
    copies = _find_lines(context, _COPY_FROM)
    named = any(_FROM_AS.match(context.lines[number - 1]) for number in stages)
    if len(stages) > 1 and named and copies and copies[-1] > stages[0]:
        yield Match(stages[0], copies[-1], context.path)


@detector(
    "docker.non_root", description="a Dockerfile USER line that isn't root", paths=DOCKERFILES
)
def find_non_root(context: FileContext) -> Iterator[Match]:
    """Match a `USER` line whose user is not root."""
    for number, line in enumerate(context.lines, 1):
        found = _USER.match(line)
        if found and found[1] not in _ROOT_USERS:
            yield Match(number, number, context.path)


@detector(
    "docker.compose",
    description="a Docker Compose file with services",
    paths=COMPOSE_FILES,
)
def find_compose(context: FileContext) -> Iterator[Match]:
    """Match the whole of a Compose file with a top-level `services:` key."""
    if any(line.startswith("services:") for line in context.lines):
        yield from match_whole_file(context)


@detector(
    "github_actions.workflow",
    description="a GitHub Actions workflow with triggers and jobs",
    paths=".github/workflows/*.y*ml",
)
def find_workflows(context: FileContext) -> Iterator[Match]:
    """Match the whole of a workflow with top-level `on:` and `jobs:` keys."""
    triggers = any(_ON_KEY.match(line) for line in context.lines)
    if triggers and any(line.startswith("jobs:") for line in context.lines):
        yield from match_whole_file(context)


@detector(
    "docker.dockerfile",
    description="a Dockerfile with a base image and a start command",
    paths=DOCKERFILES,
)
def find_dockerfiles(context: FileContext) -> Iterator[Match]:
    """Match the whole of a Dockerfile with a `FROM` line and a `CMD` or `ENTRYPOINT` line."""
    if _find_lines(context, _FROM) and _find_lines(context, _START):
        yield from match_whole_file(context)


@detector(
    "github_actions.matrix_or_cache",
    description="a workflow line with a build matrix or a cache",
    paths=".github/workflows/*.y*ml",
)
def find_matrices_or_caches(context: FileContext) -> Iterator[Match]:
    """Match each line that holds `matrix:`, `uses: actions/cache` or `cache:`."""
    yield from match_lines(context, _MATRIX_OR_CACHE)


@detector(
    "git.gitignore", description="a .gitignore file with three or more patterns", paths=".gitignore"
)
def find_gitignores(context: FileContext) -> Iterator[Match]:
    """Match the whole of a `.gitignore` with three or more lines that are not blank or comments."""
    patterns = sum(
        1 for line in context.lines if line.strip() and not line.lstrip().startswith("#")
    )
    if patterns >= _MIN_IGNORE_PATTERNS:
        yield from match_whole_file(context)
