"""What detectors find in a commit, and what the store keeps of it."""

from dataclasses import dataclass
from datetime import datetime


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
