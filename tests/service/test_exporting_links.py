from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.evidence.detectors import REGISTRY
from receipts.service.exporting import export_portfolio
from receipts.service.session import Session
from tests.service.portfolios import (
    FASTAPI,
    GITHUB,
    GITLAB,
    PYTHON,
    SHA,
    issue_every_kind,
    issue_receipt,
    link_remote,
    make_commit_hit,
)

USE = REGISTRY["python.typed_functions"].description


@pytest.mark.parametrize("remote", [None, GITLAB], ids=["no-remote", "another-host"])
def test_without_a_github_remote_the_text_stays_in_its_backticks(
    session: Session, stored_maya: Profile, home: Path, remote: str | None
) -> None:
    issue_every_kind(session, stored_maya, link_remote(session, stored_maya, home / "p", remote))

    text = export_portfolio(session, stored_maya)

    assert text.split("\n## ")[1] == (
        "1. Typed functions and modules (Python 1) · defended\n\n"
        "- Commit: `a1b2c3d`\n"
        f"- Evidence: `app/util.py:1-2` · {USE}\n"
        f"- Evidence: `app/util.py:5-6` · {USE}\n"
        "- Exam: pass at level 1, by fake-examiner: "
        "Both parameters and the return type are annotated.\n"
        "- Defense: pass, graded by fake-grader\n"
    )
    assert "](" not in text
    assert "https://" not in text


def test_each_receipt_links_through_the_remote_of_its_own_repository(
    session: Session, stored_maya: Profile, home: Path
) -> None:
    github = link_remote(session, stored_maya, home / "github", GITHUB)
    gitlab = link_remote(session, stored_maya, home / "gitlab", GITLAB)
    issue_receipt(
        session, stored_maya, PYTHON, Proof.EVIDENCED, repo=github, hits=[make_commit_hit()]
    )
    issue_receipt(
        session,
        stored_maya,
        FASTAPI,
        Proof.EVIDENCED,
        repo=gitlab,
        hits=[make_commit_hit("fastapi.app", sha="c" * 40)],
    )

    first, second = export_portfolio(session, stored_maya).split("\n## ")[1:3]

    assert f"- Commit: [`a1b2c3d`](https://github.com/maya/practice/commit/{SHA})" in first
    assert "- Commit: `ccccccc`\n" in second
    assert "https://" not in second
