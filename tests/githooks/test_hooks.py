"""The shims and scripts working together, run by git itself in temporary repositories."""

import shutil
import subprocess
from pathlib import Path

import pytest

from tests.conftest import TempRepo

ROOT = Path(__file__).parents[2]
WORKLOG_FILES = {".worklog/README.md": "### D1. First decision\n"}


@pytest.mark.parametrize(
    ("hook", "script"), [("commit-msg", "commit_msg.py"), ("pre-push", "pre_push.py")]
)
def test_each_shim_is_a_two_liner_committed_as_executable(hook: str, script: str) -> None:
    shim = ROOT / ".githooks" / hook

    assert shim.read_text(encoding="utf-8") == (
        f'#!/bin/sh\nexec uv run --quiet --script scripts/githooks/{script} "$@"\n'
    )
    if not (ROOT / ".git").exists():
        pytest.skip("not a git checkout (an sdist or an exported tree), so there is no index")
    staged = subprocess.run(
        ["git", "ls-files", "--stage", "--", str(shim)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        encoding="utf-8",
    )
    assert staged.stdout.startswith("100755 ")


@pytest.fixture
def hooked(git_repo: TempRepo) -> TempRepo:
    """A temporary repository with the hooks copied in and switched on for it alone."""
    if shutil.which("uv") is None:
        pytest.skip("uv is not on PATH, and the shims run through uv")
    shutil.copytree(ROOT / ".githooks", git_repo.root / ".githooks")
    shutil.copytree(
        ROOT / "scripts" / "githooks",
        git_repo.root / "scripts" / "githooks",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    git_repo.git("config", "core.hooksPath", ".githooks")
    return git_repo


def _assert_commit_rejected(repo: TempRepo, files: dict[str, str], message: str) -> str:
    """Assert that the hook rejects the commit, and return what git printed."""
    for name, content in files.items():
        (repo.root / name).parent.mkdir(parents=True, exist_ok=True)
        (repo.root / name).write_text(content, encoding="utf-8")
    repo.git("add", "--all")
    result = repo.git("commit", "--message", message, check=False)
    assert result.returncode != 0
    assert repo.git("rev-parse", "HEAD", check=False).returncode != 0
    return result.stderr


def test_a_well_formed_commit_with_a_logged_decision_succeeds(hooked: TempRepo) -> None:
    sha = hooked.commit(WORKLOG_FILES, "feat: use the first decision\n\nDecision: D1")

    assert hooked.git("rev-parse", "HEAD").stdout.strip() == sha


def test_a_decision_missing_from_the_work_log_is_rejected(hooked: TempRepo) -> None:
    stderr = _assert_commit_rejected(hooked, WORKLOG_FILES, "feat: use a decision\n\nDecision: D99")

    assert "commit-msg: D99 is not logged in .worklog/README.md" in stderr
    assert "git commit -e -F .git/COMMIT_EDITMSG" in stderr


def test_a_malformed_subject_is_rejected(hooked: TempRepo) -> None:
    stderr = _assert_commit_rejected(hooked, {"a.txt": "a"}, "added some things")

    assert "commit-msg: the first line must look like type(scope): description" in stderr


def test_a_co_authored_by_trailer_is_rejected(hooked: TempRepo) -> None:
    message = "feat: add a\n\nCo-authored-by: Someone <someone@example.com>"

    assert "Co-authored-by lines are not allowed" in _assert_commit_rejected(
        hooked, {"a.txt": "a"}, message
    )


@pytest.fixture
def pushable(hooked: TempRepo, tmp_path: Path) -> TempRepo:
    """The hooked repository with a bare `origin` and one commit already pushed."""
    bare = tmp_path / "origin.git"
    hooked.git("init", "--bare", "--initial-branch", "main", str(bare))
    hooked.git("remote", "add", "origin", str(bare))
    hooked.commit({"a.txt": "a"}, "feat: add a")
    hooked.git("push", "origin", "main")
    return hooked


def test_a_fast_forward_and_a_new_branch_are_pushed(pushable: TempRepo) -> None:
    pushable.commit({"b.txt": "b"}, "feat: add b")

    assert pushable.git("push", "origin", "main").returncode == 0
    assert pushable.git("push", "origin", "main:feature").returncode == 0


def test_a_force_push_of_rewritten_history_is_rejected(pushable: TempRepo) -> None:
    pushable.git("commit", "--amend", "--message", "feat: rewrite a")

    result = pushable.git("push", "--force", "origin", "main", check=False)

    assert result.returncode != 0
    assert "pre-push: refusing a non-fast-forward push to refs/heads/main" in result.stderr


def test_a_branch_deletion_is_rejected(pushable: TempRepo) -> None:
    pushable.git("push", "origin", "main:feature")

    result = pushable.git("push", "origin", "--delete", "feature", check=False)

    assert result.returncode != 0
    assert "pre-push: refusing to delete refs/heads/feature" in result.stderr
