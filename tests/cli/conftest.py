"""Fixtures the CLI tests share."""

from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.service.profiles import remove_skill
from receipts.service.session import Session
from tests.cli.runner import run_cli
from tests.practice import COMMIT_SUBJECTS, MAIN, UTIL
from tests.repos import TempRepo, commit_subjects
from tests.service.repos import link_practice


@pytest.fixture
def waiting(
    session: Session, stored_maya: Profile, git_repo_in_cwd: TempRepo, tmp_path: Path
) -> tuple[Path, str]:
    """A home where `app/util.py` was verified with no key: python:1 is evidenced and pending."""
    link_practice(session, stored_maya, git_repo_in_cwd)
    sha = git_repo_in_cwd.commit({"app/util.py": UTIL}, "Add util")
    assert run_cli(tmp_path, "verify").exit_code == 0
    return tmp_path, sha


@pytest.fixture
def committed(
    session: Session, stored_maya: Profile, git_repo_in_cwd: TempRepo, tmp_path: Path
) -> tuple[Path, str]:
    """A home where Maya linked the working repository and committed `app/util.py`."""
    link_practice(session, stored_maya, git_repo_in_cwd)
    return tmp_path, git_repo_in_cwd.commit({"app/util.py": UTIL}, "Add util")


@pytest.fixture
def linked_in_cwd(linked_repo: TempRepo, monkeypatch: pytest.MonkeyPatch) -> TempRepo:
    """`linked_repo`, with the working directory moved to its root."""
    monkeypatch.chdir(linked_repo.root)
    return linked_repo


@pytest.fixture
def two_waiting(waiting: tuple[Path, str], git_repo_in_cwd: TempRepo) -> Path:
    """A home where python:1 and fastapi:1 are both evidenced, each with its exam pending."""
    home, _ = waiting
    git_repo_in_cwd.commit({"app/main.py": MAIN}, "Add app")
    assert run_cli(home, "verify").exit_code == 0
    return home


@pytest.fixture
def commits(
    session: Session, stored_maya: Profile, git_repo_in_cwd: TempRepo, tmp_path: Path
) -> tuple[Path, list[str]]:
    """A home where Maya, with no Git skill, committed five conventional subjects, unverified."""
    remove_skill(session, stored_maya, "Git")
    link_practice(
        session, stored_maya, git_repo_in_cwd, remote="https://github.com/maya/practice.git"
    )
    return tmp_path, commit_subjects(git_repo_in_cwd, COMMIT_SUBJECTS)
