from pathlib import Path

import pytest

from receipts.domain.profile import Profile, RepoLink
from receipts.errors import ReceiptsError
from receipts.evidence.git import NotAGitRepoError
from receipts.service.profiles import link_repo, list_repos
from receipts.service.session import Session
from tests.repos import TempRepo


def test_link_repo_links_the_repository_at_head(
    session: Session, blank_maya: Profile, git_repo: TempRepo
) -> None:
    sha = git_repo.commit({"src/app.py": "print('hi')\n"}, "feat: add app")
    git_repo.git("remote", "add", "origin", "git@example.com:maya/practice.git")

    link = link_repo(session, blank_maya, git_repo.root / "src", all_history=False)

    assert link == RepoLink(
        link.id,
        blank_maya.id,
        git_repo.root.resolve(),
        sha,
        None,
        "git@example.com:maya/practice.git",
    )
    assert list_repos(session, blank_maya) == [link]


def test_link_repo_with_all_history_sets_no_baseline(
    session: Session, blank_maya: Profile, git_repo: TempRepo
) -> None:
    git_repo.commit({"a.txt": "a\n"}, "chore: add a")

    link = link_repo(session, blank_maya, git_repo.root, all_history=True)

    assert link.baseline_sha is None


def test_link_repo_of_a_repository_without_commits_has_no_baseline(
    session: Session, blank_maya: Profile, git_repo: TempRepo
) -> None:
    assert link_repo(session, blank_maya, git_repo.root, all_history=False).baseline_sha is None


@pytest.mark.usefixtures("home")
def test_link_repo_twice_raises_and_keeps_the_first_link(
    session: Session, blank_maya: Profile, git_repo: TempRepo
) -> None:
    first = link_repo(session, blank_maya, git_repo.root, all_history=False)
    (git_repo.root / "src").mkdir()

    with pytest.raises(ReceiptsError) as failure:
        link_repo(session, blank_maya, git_repo.root / "src", all_history=True)

    assert failure.value.message == f"{git_repo.root.resolve()} is already linked."
    assert list_repos(session, blank_maya) == [first]


def test_link_repo_may_link_a_second_repository(
    session: Session, blank_maya: Profile, git_repo: TempRepo, tmp_path: Path
) -> None:
    link_repo(session, blank_maya, git_repo.root, all_history=False)
    other = tmp_path / "other"
    other.mkdir()
    TempRepo(other).git("init", "--initial-branch", "main")

    link_repo(session, blank_maya, other, all_history=False)

    assert [link.root.name for link in list_repos(session, blank_maya)] == ["other", "repo"]


def test_link_repo_outside_a_repository_raises_and_writes_nothing(
    session: Session, blank_maya: Profile, plain_folder: Path
) -> None:
    with pytest.raises(NotAGitRepoError):
        link_repo(session, blank_maya, plain_folder, all_history=False)

    assert list_repos(session, blank_maya) == []
