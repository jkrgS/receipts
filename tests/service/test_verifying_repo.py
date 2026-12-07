import subprocess
from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.errors import ReceiptsError, format_path
from receipts.evidence.git import NotAGitRepoError
from receipts.service.session import Session
from receipts.service.verifying import find_repo, verify
from tests.practice import UTIL
from tests.repos import TempRepo
from tests.service.repos import link_practice


def test_find_repo_returns_the_link_of_the_repository_around_a_folder(
    session: Session, stored_maya: Profile, git_repo: TempRepo
) -> None:
    link = link_practice(session, stored_maya, git_repo)
    nested = git_repo.root / "app" / "deep"
    nested.mkdir(parents=True)

    assert find_repo(session, stored_maya, nested) == link
    assert find_repo(session, stored_maya, git_repo.root) == link


def test_find_repo_of_a_repository_the_profile_has_not_linked_raises(
    session: Session, stored_maya: Profile, git_repo: TempRepo
) -> None:
    with pytest.raises(ReceiptsError) as raised:
        find_repo(session, stored_maya, git_repo.root)

    root = format_path(git_repo.root.resolve())
    assert raised.value.message == f"{root} is not linked to maya."
    assert raised.value.hint == f"Run receipts link {root} first."


def test_find_repo_of_a_link_that_belongs_to_another_profile_raises(
    session: Session, stored_maya: Profile, git_repo: TempRepo
) -> None:
    sam = session.store.profiles.create("sam", 1, 30, None)
    session.store.repos.link(sam.id, git_repo.root, None, None)

    with pytest.raises(ReceiptsError, match="is not linked to maya"):
        find_repo(session, stored_maya, git_repo.root)


def test_find_repo_of_a_repository_other_than_the_linked_one_raises(
    session: Session, stored_maya: Profile, git_repo: TempRepo, tmp_path: Path
) -> None:
    link_practice(session, stored_maya, git_repo)
    other = tmp_path / "other"
    other.mkdir()
    subprocess.run(["git", "init", "--quiet", str(other)], check=True)

    with pytest.raises(ReceiptsError, match="is not linked to maya"):
        find_repo(session, stored_maya, other)


def test_find_repo_outside_a_repository_raises_the_discovery_error(
    session: Session, stored_maya: Profile, plain_folder: Path
) -> None:
    with pytest.raises(NotAGitRepoError):
        find_repo(session, stored_maya, plain_folder)


def test_find_repo_reads_the_cursor_the_store_holds_now(
    session: Session, stored_maya: Profile, git_repo: TempRepo
) -> None:
    link = link_practice(session, stored_maya, git_repo)
    session.store.repos.set_cursor(link.id, "a" * 40)

    assert find_repo(session, stored_maya, git_repo.root).cursor_sha == "a" * 40


def test_verify_without_a_goal_raises_before_scanning(
    session: Session, blank_maya: Profile, git_repo: TempRepo
) -> None:
    git_repo.commit({"app/util.py": UTIL}, "Add util")
    link = link_practice(session, blank_maya, git_repo)

    with pytest.raises(ReceiptsError, match=r"maya has no goal yet\."):
        verify(session, blank_maya, link)

    assert find_repo(session, blank_maya, git_repo.root).cursor_sha is None
    assert session.store.hits.list_for(blank_maya.id, ["python.typed_functions"]) == []


def test_verify_of_a_repository_with_no_commits_writes_nothing(
    session: Session, stored_maya: Profile, git_repo: TempRepo
) -> None:
    link = link_practice(session, stored_maya, git_repo)

    report = verify(session, stored_maya, link)

    assert (report.repo, report.issued, report.view) == (link, (), None)
    assert (report.scan.head, report.scan.scanned_commits) == (None, 0)
    assert session.store.paths.get_current(stored_maya.id) is None
    assert session.store.receipts.list_for(stored_maya.id) == {}
