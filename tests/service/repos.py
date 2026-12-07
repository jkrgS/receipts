"""Helpers the scan and verify tests share: link a temporary repository, and verify it."""

from receipts.domain.profile import Profile, RepoLink
from receipts.service.session import Session
from receipts.service.verifying import VerifyReport, find_repo, verify
from tests.repos import TempRepo


def link_practice(
    session: Session,
    profile: Profile,
    repo: TempRepo,
    baseline: str | None = None,
    remote: str | None = None,
) -> RepoLink:
    """Link the repository to the profile and return the link as the store holds it."""
    session.store.repos.link(profile.id, repo.root, baseline, remote)
    return find_repo(session, profile, repo.root)


def verify_repo(session: Session, profile: Profile, repo: TempRepo) -> VerifyReport:
    """Verify the repository as the CLI does: look its link up fresh, then verify."""
    return verify(session, profile, find_repo(session, profile, repo.root))
