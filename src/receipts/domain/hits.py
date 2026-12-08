"""What detectors find in a commit, and what the store keeps of it."""

import re
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import quote, urlsplit

SHORT_SHA = 7
_SCP_GITHUB = re.compile(r"(?i)(?:[^@/:]+@)?github\.com:(.*)")


@dataclass(frozen=True, slots=True)
class Hit:
    """A pattern a commit's added code shows, with the redacted lines that show it."""

    detector: str
    commit_sha: str
    committed_at: datetime
    path: str
    line_start: int
    line_end: int
    symbol: str
    excerpt: str
    added: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class StoredHit(Hit):
    """A hit the store has saved, with its row and its repository."""

    id: int
    repo_id: int


def describe_lines(hit: Hit) -> str:
    """Return a hit's lines as `3-5`, or the one line a single-line hit covers."""
    if hit.line_start == hit.line_end:
        return str(hit.line_start)
    return f"{hit.line_start}-{hit.line_end}"


def build_permalink(remote_url: str | None, hit: Hit) -> str | None:
    """Return a GitHub link to the hit's lines at its commit, or None if there is none to give."""
    repo = parse_github_repo(remote_url)
    if repo is None or not hit.path:
        return None
    owner, name = repo
    lines = (
        f"L{hit.line_start}"
        if hit.line_start == hit.line_end
        else f"L{hit.line_start}-L{hit.line_end}"
    )
    return f"https://github.com/{owner}/{name}/blob/{hit.commit_sha}/{quote(hit.path)}#{lines}"


def build_commit_link(remote_url: str | None, sha: str) -> str | None:
    """Return a GitHub link to the commit, or None when the remote isn't on GitHub."""
    repo = parse_github_repo(remote_url)
    if repo is None:
        return None
    owner, name = repo
    return f"https://github.com/{owner}/{name}/commit/{sha}"


def number_lines(line_start: int, lines: Sequence[str], added: Collection[int]) -> list[str]:
    """Number an excerpt's lines from `line_start`, marking with `+` those the commit added."""
    return [
        f"{number:>4} {'+' if number in added else ' '} | {text}"
        for number, text in enumerate(lines, start=line_start)
    ]


def parse_github_repo(remote_url: str | None) -> tuple[str, str] | None:
    """Read the owner and repository from a remote on github.com, in URL or scp-style form."""
    if not remote_url:
        return None
    text = remote_url.removesuffix("/").removesuffix(".git")
    parts = urlsplit(text)
    if parts.scheme and parts.hostname:
        host, path = parts.hostname, parts.path.removeprefix("/")
    elif scp := _SCP_GITHUB.fullmatch(text):
        host, path = "github.com", scp.group(1)
    else:
        return None
    match path.split("/"):
        case [owner, name] if host == "github.com" and owner and name:
            return owner, name
        case _:
            return None
