import subprocess

import pytest

from receipts.domain.profile import Profile
from receipts.service.hooks import install_hook
from receipts.service.session import Session
from tests.practice import UTIL
from tests.repos import TempRepo
from tests.service.hooks import hooks_folder, write_foreign_hook
from tests.service.repos import link_practice

pytestmark = pytest.mark.usefixtures("stored_maya")


@pytest.fixture
def hooked(
    session: Session, stored_maya: Profile, git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> TempRepo:
    """A linked repository whose own hook was kept as post-commit.local, and receipts' installed."""
    link_practice(session, stored_maya, git_repo)
    write_foreign_hook(hooks_folder(git_repo)).write_text(
        "#!/bin/sh\necho ran > .git/local-ran\n", encoding="utf-8"
    )
    install_hook(session, stored_maya, git_repo.root, force=True)
    monkeypatch.setenv("RECEIPTS_EXAM_MODE", "off")
    return git_repo


def commit_util(repo: TempRepo) -> subprocess.CompletedProcess[str]:
    """Commit `app/util.py` with the hook in place, and return git's finished process."""
    (repo.root / "app").mkdir()
    (repo.root / "app" / "util.py").write_text(UTIL, encoding="utf-8")
    repo.git("add", "--all")
    return repo.git("commit", "--message", "Add util")


def test_a_commit_runs_the_old_hook_then_stores_the_receipt(
    session: Session, stored_maya: Profile, hooked: TempRepo
) -> None:
    result = commit_util(hooked)

    receipts = session.store.receipts.list_for(stored_maya.id)
    assert list(receipts) == ["python:1:typed-functions"]
    assert (
        receipts["python:1:typed-functions"].commit_sha
        == hooked.git("rev-parse", "HEAD").stdout.strip()
    )
    assert (hooked.root / ".git" / "local-ran").read_text(encoding="utf-8") == "ran\n"
    # git sends a hook's stdout to its own stderr
    assert result.stderr.splitlines() == [
        "receipts: receipt for Typed functions and modules (Python 1)"
    ]


def test_a_failing_hook_never_fails_the_commit(
    hooked: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("RECEIPTS_EXAM_MODE", "sometimes")

    result = commit_util(hooked)

    assert result.returncode == 0
    assert "receipts: " in result.stderr
    assert "RECEIPTS_EXAM_MODE" in result.stderr
    assert hooked.git("log", "--format=%s").stdout.strip() == "Add util"
