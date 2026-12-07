"""Parsing `git log -p` output into commits and the lines each one added."""

import ast
import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime

# A record starts at a separator that a sha follows, so a stray separator in a diff line is text.
_RECORD = re.compile(r"\x1e(?=(?:[0-9a-f]{40}|[0-9a-f]{64})\x1f)")
_HUNK = re.compile(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


@dataclass(frozen=True, slots=True)
class Commit:
    """A commit's id, time and subject; the author is never read."""

    sha: str
    committed_at: datetime
    subject: str


@dataclass(frozen=True, slots=True)
class FileChange:
    """A file a commit changed, with the 1-based lines it added or changed."""

    commit: Commit
    path: str
    added: frozenset[int]


def parse_log(output: str) -> Iterator[tuple[Commit, list[FileChange]]]:
    """Yield each commit of `git log -p` output in git's order, with its files' added lines."""
    for record in _RECORD.split(output)[1:]:
        header, _, body = record.partition("\n")
        sha, date, subject = header.split("\x1f", 2)
        commit = Commit(sha, datetime.fromisoformat(date), subject)
        yield commit, list(_parse_files(commit, body))


def _parse_files(commit: Commit, body: str) -> Iterator[FileChange]:
    """Yield a change for each file of a commit's diff that has an added line."""
    path: str | None = None
    added: set[int] = set()
    in_header = False
    for line in body.split("\n"):
        if line.startswith("diff --git "):
            if path and added:
                yield FileChange(commit, path, frozenset(added))
            path, added, in_header = None, set(), True
        elif in_header and line.startswith("+++ "):
            path = _read_path(line[4:])
        elif hunk := _HUNK.match(line):
            in_header = False
            first, count = int(hunk[1]), int(hunk[2] or 1)
            added.update(range(first, first + count))
    if path and added:
        yield FileChange(commit, path, frozenset(added))


def _read_path(text: str) -> str | None:
    """Return the path a `+++` line names, or None for a deleted or undecodable file."""
    text = text.removesuffix("\t")
    if text == "/dev/null":
        return None
    if text.startswith('"'):
        try:
            decoded = ast.literal_eval(text)
        except (SyntaxError, ValueError):
            return None
        if not isinstance(decoded, str):
            return None
        text = decoded
    return text.removeprefix("b/") if text.startswith("b/") else None
