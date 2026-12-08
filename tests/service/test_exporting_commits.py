import dataclasses
from pathlib import Path

import pytest

from receipts.domain.hits import Hit
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.service.exporting import export_portfolio
from receipts.service.profiles import load_profile, remove_skill
from receipts.service.session import Session
from tests.service.portfolios import GITHUB, GITLAB, SHA, issue_receipt, link_remote, make_hit_at

GIT_1 = "git:1:commit-messages"
OTHER = "b" * 40


def make_commit_hit(sha: str, subject: str) -> Hit:
    """Build the hit of a commit detector: no path, line 1, the sha as its symbol."""
    return dataclasses.replace(
        make_hit_at("git.conventional_commit", sha=sha),
        path="",
        line_start=1,
        line_end=1,
        symbol=sha,
        excerpt=subject,
        added=(1,),
    )


def export_commits(session: Session, profile: Profile, home: Path, remote: str | None) -> str:
    """Export the portfolio of a profile whose git:1 receipt links two commit hits."""
    remove_skill(session, profile, "Git")
    profile = load_profile(session, "maya")
    hits = [
        make_commit_hit(SHA, "feat: add the util module"),
        make_commit_hit(OTHER, "fix: stop leaking ops@example.com"),
    ]
    link = link_remote(session, profile, home / "practice", remote)
    issue_receipt(session, profile, GIT_1, Proof.EVIDENCED, repo=link, hits=hits)
    return export_portfolio(session, profile).split("\n## ")[1]


def test_a_commit_hit_is_linked_to_its_commit_on_a_github_remote(
    session: Session, stored_maya: Profile, home: Path
) -> None:
    section = export_commits(session, stored_maya, home, GITHUB)

    assert section == (
        "5. Commit messages that explain (Git 1) · evidenced\n\n"
        f"- Commit: [`bbbbbbb`](https://github.com/maya/practice/commit/{OTHER})\n"
        f"- Evidence: commit [`a1b2c3d`](https://github.com/maya/practice/commit/{SHA}): "
        "feat: add the util module\n"
        f"- Evidence: commit [`bbbbbbb`](https://github.com/maya/practice/commit/{OTHER}): "
        "fix: stop leaking «redacted»\n"
    )


@pytest.mark.parametrize("remote", [None, GITLAB], ids=["no-remote", "another-host"])
def test_without_a_github_remote_a_commit_hit_stays_in_its_backticks(
    session: Session, stored_maya: Profile, home: Path, remote: str | None
) -> None:
    section = export_commits(session, stored_maya, home, remote)

    assert "- Evidence: commit `a1b2c3d`: feat: add the util module\n" in section
    assert "- Evidence: commit `bbbbbbb`: fix: stop leaking «redacted»\n" in section
    assert "](" not in section
