from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.service.exporting import export_portfolio
from receipts.service.session import Session
from tests.service.portfolios import (
    GITHUB,
    PYTHON,
    TESTING,
    issue_every_kind,
    issue_receipt,
    keep_exam,
    link_remote,
    make_commit_hit,
    make_record,
)


def leak(home: Path) -> str:
    """Return text that holds a home path, an email address and a secret."""
    key = "sk-ant-" + "x" * 24
    return f"see {home}/code/app.py, mail maya@example.com, key {key}"


def test_the_portfolio_holds_no_code_excerpt(
    session: Session, stored_maya: Profile, home: Path
) -> None:
    issue_every_kind(session, stored_maya, link_remote(session, stored_maya, home / "p", GITHUB))

    text = export_portfolio(session, stored_maya)

    assert "return a + b" not in text
    assert "def add" not in text


@pytest.mark.parametrize("where", ["reasoning", "skip"])
def test_free_text_is_masked_and_redacted(
    session: Session, stored_maya: Profile, home: Path, where: str
) -> None:
    if where == "reasoning":
        receipt = issue_receipt(session, stored_maya, PYTHON, Proof.EXAMINED)
        keep_exam(session, receipt, make_record(reasoning=leak(home)))
    else:
        issue_receipt(session, stored_maya, TESTING, Proof.CLAIMED, skipped_reason=leak(home))

    text = export_portfolio(session, stored_maya)

    assert "see ~/code/app.py, mail «redacted», key «redacted»" in text
    assert str(home) not in text
    assert "example.com" not in text
    assert "sk-ant" not in text


def test_a_commit_only_receipt_shows_no_path_of_the_machine(
    session: Session, stored_maya: Profile, home: Path
) -> None:
    repo = link_remote(session, stored_maya, home / "practice", None)
    issue_receipt(
        session, stored_maya, PYTHON, Proof.EVIDENCED, repo=repo, hits=[make_commit_hit()]
    )

    assert str(home) not in export_portfolio(session, stored_maya)
