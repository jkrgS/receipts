from pathlib import Path

import pytest

from receipts.errors import ReceiptsError
from receipts.evidence.git import GitRepo
from tests.repos import TempRepo


def test_the_hooks_folder_is_the_repositorys_own_by_default(git_repo: TempRepo) -> None:
    repo = GitRepo(git_repo.root)

    assert repo.hooks_dir() == (git_repo.root / ".git" / "hooks").resolve()
    assert repo.common_dir() == (git_repo.root / ".git").resolve()


def test_a_relative_hooks_path_is_resolved_against_the_root(git_repo: TempRepo) -> None:
    git_repo.git("config", "core.hooksPath", ".githooks")

    assert GitRepo(git_repo.root).hooks_dir() == (git_repo.root / ".githooks").resolve()


def test_an_absolute_hooks_path_is_kept(git_repo: TempRepo, tmp_path: Path) -> None:
    elsewhere = tmp_path / "shared hooks"
    git_repo.git("config", "core.hooksPath", str(elsewhere))

    assert GitRepo(git_repo.root).hooks_dir() == elsewhere.resolve()


def test_a_hooks_path_inside_git_is_a_folder_of_the_common_git_folder(git_repo: TempRepo) -> None:
    git_repo.git("config", "core.hooksPath", ".git/custom")
    repo = GitRepo(git_repo.root)

    assert repo.hooks_dir() == (git_repo.root / ".git" / "custom").resolve()
    assert repo.hooks_dir().is_relative_to(repo.common_dir())


def test_a_linked_worktree_shares_the_hooks_and_git_folder_of_its_main_repository(
    git_repo: TempRepo, tmp_path: Path
) -> None:
    git_repo.commit({"a.txt": "a\n"}, "Add a")
    linked = tmp_path / "linked"
    git_repo.git("worktree", "add", str(linked))
    repo = GitRepo(linked)

    assert repo.common_dir() == (git_repo.root / ".git").resolve()
    assert repo.hooks_dir() == (git_repo.root / ".git" / "hooks").resolve()


def test_the_folders_work_from_a_repository_with_no_commits(git_repo: TempRepo) -> None:
    assert GitRepo(git_repo.root).head() is None
    assert GitRepo(git_repo.root).hooks_dir().name == "hooks"


@pytest.mark.usefixtures("home")
def test_a_failing_git_names_the_subcommand(plain_folder: Path) -> None:
    with pytest.raises(ReceiptsError, match="git rev-parse failed"):
        GitRepo(plain_folder).hooks_dir()
