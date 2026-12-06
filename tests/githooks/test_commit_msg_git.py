import subprocess

import pytest

from scripts.githooks.commit_msg import run_git
from tests.conftest import TempRepo


def test_run_git_returns_the_output_of_a_command_that_succeeds(git_repo_in_cwd: TempRepo) -> None:
    sha = git_repo_in_cwd.commit({"a.txt": "a"}, "feat: add a")

    assert run_git("rev-parse", "HEAD").stdout.strip() == sha


@pytest.mark.usefixtures("git_repo_in_cwd")
def test_run_git_raises_when_git_fails_by_default() -> None:
    with pytest.raises(subprocess.CalledProcessError) as caught:
        run_git("rev-parse", "--verify", "HEAD")

    assert caught.value.returncode != 0


@pytest.mark.usefixtures("git_repo_in_cwd")
def test_run_git_returns_the_failure_to_a_caller_that_reads_the_return_code() -> None:
    result = run_git("rev-parse", "--verify", "HEAD", check=False)

    assert result.returncode != 0
    assert result.stdout == ""
