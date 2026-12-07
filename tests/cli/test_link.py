from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.service.profiles import list_repos
from receipts.service.session import Session
from tests.cli.runner import run_cli, squash
from tests.repos import TempRepo

pytestmark = pytest.mark.usefixtures("stored_maya", "home")


def test_link_with_a_path_links_the_repository_from_head(
    tmp_path: Path, git_repo: TempRepo
) -> None:
    sha = git_repo.commit({"src/app.py": "print('hi')\n"}, "feat: add app")

    result = run_cli(tmp_path, "link", str(git_repo.root / "src"))

    assert result.exit_code == 0
    assert squash(result.stdout) == f"Linked {git_repo.root.resolve()} from {sha[:7]}."
    assert result.stderr == ""


def test_link_without_a_path_links_the_current_folder(
    tmp_path: Path, git_repo_in_cwd: TempRepo
) -> None:
    sha = git_repo_in_cwd.commit({"a.txt": "a\n"}, "chore: add a")

    result = run_cli(tmp_path, "link")

    assert squash(result.stdout) == f"Linked {git_repo_in_cwd.root.resolve()} from {sha[:7]}."


def test_link_with_all_history_counts_every_commit(tmp_path: Path, git_repo: TempRepo) -> None:
    git_repo.commit({"a.txt": "a\n"}, "chore: add a")

    result = run_cli(tmp_path, "link", str(git_repo.root), "--all-history")

    assert squash(result.stdout) == f"Linked {git_repo.root.resolve()}; every commit counts."


@pytest.mark.usefixtures("git_repo")
def test_link_shows_a_repository_inside_home_as_a_tilde_path_and_stores_it_so(
    tmp_path: Path, home: Path
) -> None:
    practice = TempRepo(home / "practice")
    practice.root.mkdir()
    practice.git("init", "--initial-branch", "main")
    sha = practice.commit({"a.txt": "a\n"}, "chore: add a")

    result = run_cli(tmp_path, "link", str(practice.root))

    assert squash(result.stdout) == f"Linked ~/practice from {sha[:7]}."
    assert b"~/practice" in (tmp_path / "receipts.db").read_bytes()
    assert str(home).encode() not in (tmp_path / "receipts.db").read_bytes()


def test_link_keeps_no_credential_of_the_remote(
    tmp_path: Path, git_repo: TempRepo, session: Session, stored_maya: Profile
) -> None:
    git_repo.git("remote", "add", "origin", "https://user:s3cret@example.com/maya/practice.git")

    run_cli(tmp_path, "link", str(git_repo.root))

    [link] = list_repos(session, stored_maya)
    assert link.remote_url == "https://example.com/maya/practice.git"
    assert b"s3cret" not in (tmp_path / "receipts.db").read_bytes()


def test_link_of_a_linked_repository_prints_the_error(tmp_path: Path, git_repo: TempRepo) -> None:
    run_cli(tmp_path, "link", str(git_repo.root))

    result = run_cli(tmp_path, "link", str(git_repo.root))

    assert result.exit_code == 1
    assert result.stdout == ""
    assert squash(result.stderr) == f"Error: {git_repo.root.resolve()} is already linked."


def test_link_outside_a_repository_prints_the_error_and_the_hint(
    tmp_path: Path, plain_folder: Path
) -> None:
    result = run_cli(tmp_path, "link", str(plain_folder))

    assert result.exit_code == 1
    assert squash(result.stderr) == (
        f"Error: {plain_folder.resolve()} is not inside a git repository.\n"
        "Run git init there, or pass a path inside a repository."
    )


def test_link_rejects_a_missing_path_and_a_file_as_usage_errors(
    tmp_path: Path, plain_folder: Path
) -> None:
    a_file = plain_folder / "notes.txt"
    a_file.write_text("notes\n", encoding="utf-8")

    assert run_cli(tmp_path, "link", str(plain_folder / "missing")).exit_code == 2
    assert run_cli(tmp_path, "link", str(a_file)).exit_code == 2
