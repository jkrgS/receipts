import os
import re

import pytest
from pydantic_ai import models

from tests.conftest import TempRepo


def test_git_repo_starts_empty_on_main(git_repo: TempRepo) -> None:
    assert git_repo.git("symbolic-ref", "--short", "HEAD").stdout.strip() == "main"
    assert git_repo.git("rev-parse", "HEAD", check=False).returncode != 0


def test_commit_returns_the_full_sha_of_head(git_repo: TempRepo) -> None:
    sha = git_repo.commit({"src/app.py": "print('hi')\n", "README.md": "# app\n"}, "feat: add app")

    assert re.fullmatch(r"[0-9a-f]{40}", sha)
    assert sha == git_repo.git("rev-parse", "HEAD").stdout.strip()
    assert git_repo.git("ls-files").stdout.split() == ["README.md", "src/app.py"]


def test_commit_uses_the_test_identity(git_repo: TempRepo) -> None:
    git_repo.commit({"a.txt": "a\n"}, "chore: add a")

    assert git_repo.git("log", "-1", "--format=%an <%ae> %cn <%ce>").stdout.strip() == (
        "Test <test@example.com> Test <test@example.com>"
    )


def test_git_repo_isolates_git_from_the_environment(git_repo: TempRepo) -> None:
    git_env = {name for name in os.environ if name.startswith("GIT_")}

    assert git_env == {
        "GIT_CONFIG_GLOBAL",
        "GIT_CONFIG_NOSYSTEM",
        "GIT_AUTHOR_NAME",
        "GIT_AUTHOR_EMAIL",
        "GIT_COMMITTER_NAME",
        "GIT_COMMITTER_EMAIL",
    }
    assert git_repo.git("config", "--global", "--list").stdout == ""


def test_git_repo_removes_git_variables_inherited_from_a_hook(
    monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> None:
    monkeypatch.setenv("GIT_DIR", "/nonexistent/.git")
    monkeypatch.setenv("GIT_INDEX_FILE", "/nonexistent/index")

    repo: TempRepo = request.getfixturevalue("git_repo")

    assert "GIT_DIR" not in os.environ
    assert "GIT_INDEX_FILE" not in os.environ
    assert repo.git("rev-parse", "--git-dir").stdout.strip() == ".git"


def test_model_requests_are_disabled() -> None:
    assert models.ALLOW_MODEL_REQUESTS is False
