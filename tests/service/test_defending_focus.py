import dataclasses
from datetime import UTC, datetime

import pytest

from receipts.domain.hits import StoredHit
from receipts.domain.profile import Profile
from receipts.examiner.schema import Citation
from receipts.service.defending import DefenseTarget, ask_defense
from receipts.service.session import Session
from tests.examiner.samples import make_question
from tests.repos import TempRepo
from tests.service.defending import issue_defendable, use_questioner


def make_commit_hit(repo_id: int, hit_id: int, sha: str, subject: str) -> StoredHit:
    """Build a stored commit hit, which has no path and one line."""
    return StoredHit(
        "python.typed_functions",
        sha,
        datetime(2026, 12, 7, tzinfo=UTC),
        "",
        1,
        1,
        sha,
        subject,
        (1,),
        id=hit_id,
        repo_id=repo_id,
    )


@pytest.fixture
def target(session: Session, stored_maya: Profile, git_repo: TempRepo) -> DefenseTarget:
    """The defense target of python:1, with two commit hits in place of its file hits."""
    base = issue_defendable(session, stored_maya, git_repo)
    repo_id = base.hits[0].repo_id
    older = make_commit_hit(repo_id, 900, "a1b2c3d" + "0" * 33, "feat: add the util module")
    newer = make_commit_hit(repo_id, 901, "b2c3d4e" + "0" * 33, "fix(api): guard the parser")
    return dataclasses.replace(base, hits=(older, newer))


@pytest.mark.parametrize(
    ("quote", "commit"),
    [("add the util module", "a1b2c3d"), ("guard the parser", "b2c3d4e")],
    ids=["older-commit", "newer-commit"],
)
def test_the_focus_line_is_numbered_from_the_excerpt_the_focus_cites(
    session: Session,
    target: DefenseTarget,
    monkeypatch: pytest.MonkeyPatch,
    quote: str,
    commit: str,
) -> None:
    question = make_question(Citation(path="", line=1, quote=quote))
    use_questioner(monkeypatch, question)

    start = ask_defense(session, target)

    assert start.shown.focus.commit == commit
    assert quote in start.focus_line
    assert (
        start.focus_line
        == {
            "a1b2c3d": "   1 + | feat: add the util module",
            "b2c3d4e": "   1 + | fix(api): guard the parser",
        }[commit]
    )
