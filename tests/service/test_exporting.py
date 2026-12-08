from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.evidence.detectors import REGISTRY
from receipts.service.exporting import export_portfolio
from receipts.service.planning import refresh_path
from receipts.service.session import Session
from tests.service.portfolios import (
    GITHUB,
    PYTHON,
    SHA,
    issue_every_kind,
    issue_receipt,
    keep_exam,
    link_remote,
    make_commit_hit,
    make_defense,
)
from tests.service.receipts import claim

USE = REGISTRY["python.typed_functions"].description
VERBS = REGISTRY["rest.verbs"].description
COMMIT = f"https://github.com/maya/practice/commit/{SHA}"
BLOB = f"https://github.com/maya/practice/blob/{SHA}/app/util.py"
OTHER = "b" * 40


@pytest.fixture
def text(session: Session, stored_maya: Profile, home: Path) -> str:
    """The portfolio of Maya's receipts of every kind, from a repository on GitHub."""
    issue_every_kind(session, stored_maya, link_remote(session, stored_maya, home / "p", GITHUB))
    return export_portfolio(session, stored_maya)


@pytest.fixture
def sections(text: str) -> list[str]:
    """The portfolio's `##` sections, each without its `## `: the receipts, then Still to do."""
    return text.split("\n## ")[1:]


def test_the_portfolio_opens_with_the_handle_the_goal_and_the_counts(text: str) -> None:
    assert text.startswith(
        "# Proof portfolio: maya\n\n"
        "Goal: Python backend engineer · path revision 1 · exported 2026-12-07\n\n"
        "3 of 17 steps done. Proof: claimed 1 · evidenced 0 · examined 0 · defended 1 · rejected 1"
        "\n\n## 1. "
    )


def test_a_defended_step_shows_its_commit_hits_exam_and_defense(sections: list[str]) -> None:
    assert sections[0] == (
        "1. Typed functions and modules (Python 1) · defended\n\n"
        f"- Commit: [`a1b2c3d`]({COMMIT})\n"
        f"- Evidence: [`app/util.py:1-2`]({BLOB}#L1-L2) · {USE}\n"
        f"- Evidence: [`app/util.py:5-6`]({BLOB}#L5-L6) · {USE}\n"
        "- Exam: pass at level 1, by fake-examiner: "
        "Both parameters and the return type are annotated.\n"
        "- Defense: pass, graded by fake-grader\n"
    )


def test_a_claimed_step_has_a_heading_and_no_lines(sections: list[str]) -> None:
    assert sections[1] == "2. First endpoints (FastAPI 1) · claimed\n"


def test_a_rejected_step_reads_its_outcome_as_the_exam_block_does(sections: list[str]) -> None:
    assert sections[2] == (
        "3. Resource routes with the right verbs (REST API 1) · rejected\n\n"
        f"- Commit: [`bbbbbbb`](https://github.com/maya/practice/commit/{OTHER})\n"
        f"- Evidence: [`app/util.py:1-2`]({BLOB.replace(SHA, OTHER)}#L1-L2) · {VERBS}\n"
        "- Exam: not evidence at level 1, by fake-examiner: The code never routes a verb.\n"
    )


def test_a_skipped_step_shows_its_reason_on_one_line(sections: list[str]) -> None:
    assert sections[3] == (
        "4. Your first pytest tests (Automation Testing 1) · claimed\n\n"
        "- Skipped: I run pytest at work.\n"
    )


def test_still_to_do_lists_the_rejected_step_and_those_with_no_receipt(sections: list[str]) -> None:
    todo = sections[4].splitlines()

    assert todo[:4] == [
        "Still to do",
        "",
        "- 3. Resource routes with the right verbs (REST API 1)",
        "- 5. Run Postgres and connect (PostgreSQL 1)",
    ]
    assert todo[-1] == "- 17. Pagination and filtering (REST API 3)"
    assert len(todo) == 2 + 14
    assert len(sections) == 5


def test_a_path_with_a_receipt_on_every_step_leaves_still_to_do_out(
    session: Session, stored_maya: Profile
) -> None:
    path = refresh_path(session, stored_maya).path
    for step in path.steps:
        claim(session, stored_maya.id, path, step.key)

    text = export_portfolio(session, stored_maya)

    assert "Still to do" not in text
    assert "17 of 17 steps done." in text


def test_a_defense_that_waits_and_no_verdict_add_no_line(
    session: Session, stored_maya: Profile, home: Path
) -> None:
    repo = link_remote(session, stored_maya, home / "p", GITHUB)
    receipt = issue_receipt(
        session, stored_maya, PYTHON, Proof.EVIDENCED, repo=repo, hits=[make_commit_hit()]
    )
    keep_exam(session, receipt, None, make_defense(graded=False))

    text = export_portfolio(session, stored_maya)

    assert "Defense:" not in text
    assert "Exam:" not in text
    assert "- Commit:" in text
