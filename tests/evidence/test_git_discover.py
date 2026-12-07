from pathlib import Path

import pytest

from receipts.evidence.git import GitRepo, NotAGitRepoError
from tests.repos import TempRepo


@pytest.fixture
def plain_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A folder with no repository above it, however the test machine lays out its temp files."""
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    folder = tmp_path / "plain"
    folder.mkdir()
    return folder


def test_discover_returns_the_repository_at_its_root(git_repo: TempRepo) -> None:
    assert GitRepo.discover(git_repo.root) == GitRepo(git_repo.root.resolve())


def test_discover_finds_the_root_from_a_subfolder(git_repo: TempRepo) -> None:
    git_repo.commit({"src/app/main.py": "print('hi')\n"}, "feat: add app")

    assert GitRepo.discover(git_repo.root / "src" / "app").root == git_repo.root.resolve()


def test_discover_names_a_relative_start_in_full(
    git_repo_in_cwd: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    (git_repo_in_cwd.root / "src").mkdir()
    monkeypatch.chdir(git_repo_in_cwd.root / "src")

    assert GitRepo.discover(Path()).root == git_repo_in_cwd.root.resolve()


@pytest.mark.usefixtures("home")
def test_discover_outside_a_repository_raises(plain_folder: Path) -> None:
    with pytest.raises(NotAGitRepoError) as failure:
        GitRepo.discover(plain_folder)

    assert failure.value.start == plain_folder.resolve()
    assert failure.value.message == f"{plain_folder.resolve()} is not inside a git repository."
    assert failure.value.hint == "Run git init there, or pass a path inside a repository."


@pytest.mark.usefixtures("home")
def test_the_error_names_a_relative_start_in_full(
    plain_folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(plain_folder)

    with pytest.raises(NotAGitRepoError) as failure:
        GitRepo.discover(Path())

    assert failure.value.start == plain_folder.resolve()


def test_the_error_shows_a_start_inside_home_as_a_tilde_path(home: Path) -> None:
    folder = home / "practice"
    folder.mkdir()

    with pytest.raises(NotAGitRepoError) as failure:
        GitRepo.discover(folder)

    assert failure.value.message == "~/practice is not inside a git repository."


def test_discover_of_a_missing_folder_raises(plain_folder: Path) -> None:
    with pytest.raises(NotAGitRepoError, match="missing is not inside a git repository"):
        GitRepo.discover(plain_folder / "missing")


def test_head_is_none_before_the_first_commit(git_repo: TempRepo) -> None:
    assert GitRepo.discover(git_repo.root).head() is None


def test_head_is_the_sha_of_the_latest_commit(git_repo: TempRepo) -> None:
    git_repo.commit({"a.txt": "a\n"}, "chore: add a")
    sha = git_repo.commit({"b.txt": "b\n"}, "chore: add b")

    assert GitRepo.discover(git_repo.root).head() == sha
