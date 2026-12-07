"""Detectors for Docker, Compose and GitHub Actions files."""

import re
from collections.abc import Iterator

from receipts.evidence.detectors.files import match_whole_file
from receipts.evidence.detectors.framework import FileContext, Match, detector

_DOCKERFILES = ("Dockerfile*", "*.Dockerfile")
_COMPOSE_FILES = ("compose.y*ml", "docker-compose.y*ml")
_FROM = re.compile(r"^\s*FROM\s", re.IGNORECASE)
_FROM_AS = re.compile(r"^\s*FROM\s.*\sAS\s+\S+", re.IGNORECASE)
_COPY_FROM = re.compile(r"^\s*COPY\s+(?:--\S+\s+)*--from=", re.IGNORECASE)
_USER = re.compile(r"^\s*USER\s+([^\s:]+)", re.IGNORECASE)
_ON_KEY = re.compile(r"""^(?:on|"on"|'on'):""")
_ROOT_USERS = frozenset({"root", "0"})


def _find_lines(context: FileContext, pattern: re.Pattern[str]) -> list[int]:
    return [number for number, line in enumerate(context.lines, 1) if pattern.match(line)]


@detector(
    "docker.multistage",
    description="a multi-stage Dockerfile that copies between stages",
    paths=_DOCKERFILES,
    """Match a Dockerfile with a named stage and a copy from another stage."""
)
def find_multistage(context: FileContext) -> Iterator[Match]:
    stages = _find_lines(context, _FROM)
    copies = _find_lines(context, _COPY_FROM)
    named = any(_FROM_AS.match(context.lines[number - 1]) for number in stages)
    if len(stages) > 1 and named and copies and copies[-1] > stages[0]:
        yield Match(stages[0], copies[-1], context.path)


@detector(
    "docker.non_root", description="a Dockerfile USER line that isn't root", paths=_DOCKERFILES
    """Match a `USER` line whose user is not root."""
)
def find_non_root(context: FileContext) -> Iterator[Match]:
    for number, line in enumerate(context.lines, 1):
        found = _USER.match(line)
        if found and found[1] not in _ROOT_USERS:
            yield Match(number, number, context.path)


@detector(
    "docker.compose",
    description="a Docker Compose file with services",
    paths=_COMPOSE_FILES,
    """Match the whole of a Compose file with a top-level `services:` key."""
)
def find_compose(context: FileContext) -> Iterator[Match]:
    if any(line.startswith("services:") for line in context.lines):
        yield from match_whole_file(context)


@detector(
    "github_actions.workflow",
    description="a GitHub Actions workflow with triggers and jobs",
    paths=".github/workflows/*.y*ml",
    """Match the whole of a workflow with top-level `on:` and `jobs:` keys."""
)
def find_workflows(context: FileContext) -> Iterator[Match]:
    triggers = any(_ON_KEY.match(line) for line in context.lines)
    if triggers and any(line.startswith("jobs:") for line in context.lines):
        yield from match_whole_file(context)
