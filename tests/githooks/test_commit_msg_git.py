import subprocess

import pytest

from scripts.githooks.commit_msg import _run_git
from tests.conftest import TempRepo


@pytest.fixture
def repo(git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch) -> TempRepo:
    """A temporary repository that is also the working directory."""
    monkeypatch.chdir(git_repo.root)
    return git_repo


def test_run_git_returns_the_output_of_a_command_that_succeeds(repo: TempRepo) -> None:
    sha = repo.commit({"a.txt": "a"}, "feat: add a")

    assert _run_git("rev-parse", "HEAD").stdout.strip() == sha


@pytest.mark.usefixtures("repo")
def test_run_git_raises_when_git_fails_by_default() -> None:
    with pytest.raises(subprocess.CalledProcessError) as caught:
        _run_git("rev-parse", "--verify", "HEAD")

    assert caught.value.returncode != 0


@pytest.mark.usefixtures("repo")
def test_run_git_returns_the_failure_to_a_caller_that_reads_the_return_code() -> None:
    result = _run_git("rev-parse", "--verify", "HEAD", check=False)

    assert result.returncode != 0
    assert result.stdout == ""
