"""Helpers the git tests share: what a repository's commits added, as plain tuples."""

from receipts.evidence.git import GitRepo
from tests.repos import TempRepo

type Added = list[tuple[str, list[int]]]


def read_changes(repo: TempRepo, since: str | None = None) -> list[tuple[str, Added]]:
    """Return each commit's subject with its files' paths and sorted added lines, oldest first."""
    return [
        (commit.subject, [(change.path, sorted(change.added)) for change in changes])
        for commit, changes in GitRepo(repo.root).changes(since)
    ]
