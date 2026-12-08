from collections.abc import Callable
from pathlib import Path

import pytest

from receipts.errors import ReceiptsError
from receipts.evidence.git import GitRepo, require_git
from tests.repos import TempRepo


@pytest.mark.parametrize(
    "call",
    [
        pytest.param(lambda repo: GitRepo.discover(repo.root), id="discover"),
        pytest.param(lambda repo: repo.head(), id="head"),
        pytest.param(lambda repo: repo.remote_url(), id="remote-url"),
        pytest.param(lambda repo: repo.is_ancestor("a", "b"), id="is-ancestor"),
        pytest.param(lambda repo: repo.changes(None), id="changes"),
        pytest.param(lambda repo: repo.blobs(), id="blobs"),
        pytest.param(lambda repo: repo.hooks_dir(), id="hooks-dir"),
        pytest.param(lambda repo: repo.common_dir(), id="common-dir"),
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


def test_require_git_passes_with_git_and_reports_it_missing_without(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    require_git()
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))

    with pytest.raises(ReceiptsError) as failure:
        require_git()

    assert failure.value.message == "git is not installed or not on PATH."
    assert failure.value.hint == "Install git, then run the command again."
