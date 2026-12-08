"""Scanning a linked repository's new commits into stored hits."""

from dataclasses import dataclass

from receipts.domain.profile import RepoLink
from receipts.evidence.detectors import run_commit, run_file
from receipts.evidence.git import GitRepo
from receipts.service.session import Session

_HISTORY_CHANGED = "History changed since the last scan; scanning again."
_BASELINE_GONE = "The baseline commit is gone from history; scanning every commit."


@dataclass(frozen=True, slots=True)
class ScanReport:
    """What a scan read: the HEAD it reached, the commits and new hits, and what to warn about."""

    head: str | None
    scanned_commits: int
    new_hits: int
    warnings: tuple[str, ...]


def scan_repo(session: Session, repo: RepoLink) -> ScanReport:
    """Save the hits of the commits since the last scan, and move the repository's cursor."""
    git = GitRepo.discover(repo.root)
    head = git.head()
    if head is None:
        return ScanReport(None, 0, 0, ())
    since, warnings = _find_start(git, repo, head)
    commits = new_hits = 0
    with git.blobs() as blobs:
        for commit, changes in git.changes(since):
            hits = [
                *run_commit(commit),
                *(
                    hit
                    for change in changes
                    if (text := blobs.read(commit.sha, change.path)) is not None
                    for hit in run_file(change, text)
                ),
            ]
            new_hits += session.store.hits.save(repo.id, hits)
            commits += 1
    session.store.repos.set_cursor(repo.id, head)
    return ScanReport(head, commits, new_hits, tuple(warnings))


def _find_start(git: GitRepo, repo: RepoLink, head: str) -> tuple[str | None, list[str]]:
    """Return the commit to scan after, or None for every commit, with what to warn about."""
    if repo.cursor_sha is not None and git.is_ancestor(repo.cursor_sha, head):
        return repo.cursor_sha, []
    warnings = [_HISTORY_CHANGED] if repo.cursor_sha is not None else []
    if repo.baseline_sha is None:
        return None, warnings
    if git.is_ancestor(repo.baseline_sha, head):
        return repo.baseline_sha, warnings
    return None, [*warnings, _BASELINE_GONE]
