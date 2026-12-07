from collections.abc import Callable
from pathlib import Path

import pytest

from receipts.errors import ReceiptsError
from receipts.evidence.git import GitRepo
from tests.repos import TempRepo


def test_run_returns_the_result_of_a_successful_command(git_repo: TempRepo) -> None:
    repo = GitRepo.discover(git_repo.root)

    assert repo.run("rev-parse", "--is-inside-work-tree").stdout == "true\n"


def test_run_leaves_a_failed_command_to_the_caller_without_check(git_repo: TempRepo) -> None:
    repo = GitRepo.discover(git_repo.root)

    assert repo.run("rev-parse", "--verify", "--quiet", "HEAD", check=False).returncode == 1


def test_run_turns_a_failed_command_into_a_receipts_error(git_repo: TempRepo, home: Path) -> None:
    repo = GitRepo.discover(git_repo.root)

    with pytest.raises(ReceiptsError) as failure:
        repo.run("show", f"{home}/missing")

    assert failure.value.message.startswith(
        "git show failed: fatal: ambiguous argument '~/missing'"
    )
    assert str(home) not in failure.value.message


@pytest.mark.parametrize(
    "call",
    [
        pytest.param(lambda repo: GitRepo.discover(repo.root), id="discover"),
        pytest.param(lambda repo: repo.head(), id="head"),
        pytest.param(lambda repo: repo.remote_url(), id="remote-url"),
        pytest.param(lambda repo: repo.run("status"), id="run"),
    ],
)
def test_every_call_reports_a_missing_git_executable(
    git_repo: TempRepo,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    call: Callable[[GitRepo], object],
) -> None:
    repo = GitRepo(git_repo.root)
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))

    with pytest.raises(ReceiptsError) as failure:
        call(repo)

    assert failure.value.message == "git is not installed or not on PATH."
    assert failure.value.hint == "Install git, then run the command again."
