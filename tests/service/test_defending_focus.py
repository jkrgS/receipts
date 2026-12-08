import pytest

from receipts.domain.profile import Profile
from receipts.examiner.schema import Citation
from receipts.service.defending import DefenseTarget, ask_defense, find_defense
from receipts.service.session import Session
from tests.examiner.samples import make_question
from tests.practice import COMMIT_SUBJECTS
from tests.repos import TempRepo, commit_subjects
from tests.service.defending import use_questioner
from tests.service.repos import link_novice, verify_repo


@pytest.fixture
def commits(
    session: Session, stored_maya: Profile, git_repo: TempRepo
) -> tuple[DefenseTarget, list[str]]:
    """The defense target of git:1, evidenced by five commit hits, with the commits' shas."""
    novice = link_novice(session, stored_maya, git_repo)
    shas = commit_subjects(git_repo, COMMIT_SUBJECTS)
    verify_repo(session, novice, git_repo)
    return find_defense(session, novice, "git:1"), shas


@pytest.mark.parametrize(
    ("quote", "index", "focus_line"),
    [
        ("add the util module", 0, "   1 + | feat: add the util module"),
        ("handle an empty body", 1, "   1 + | fix(api): handle an empty body"),
        ("bump the lockfile", 4, "   1 + | chore(deps): bump the lockfile"),
    ],
    ids=["oldest-commit", "second-commit", "newest-commit"],
)
def test_the_focus_line_is_numbered_from_the_excerpt_the_focus_cites(
    session: Session,
    commits: tuple[DefenseTarget, list[str]],
    monkeypatch: pytest.MonkeyPatch,
    quote: str,
    index: int,
    focus_line: str,
) -> None:
    target, shas = commits
    use_questioner(monkeypatch, make_question(Citation(path="", line=1, quote=quote)))

    start = ask_defense(session, target)

    assert start.shown.focus.commit == shas[index][:7]
    assert start.focus_line == focus_line
