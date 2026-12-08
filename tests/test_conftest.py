import os

import pytest
from pydantic_ai import models

from tests import conftest
from tests.conftest import REMOVED_KEYS
from tests.repos import TempRepo


def test_git_repo_starts_empty_on_main(git_repo: TempRepo) -> None:
    assert git_repo.git("symbolic-ref", "--short", "HEAD").stdout.strip() == "main"
    assert git_repo.git("rev-parse", "HEAD", check=False).returncode != 0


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


def test_the_key_variables_are_removed_and_kept_for_the_evals() -> None:
    assert "ANTHROPIC_API_KEY" not in os.environ
    assert "OPENAI_API_KEY" not in os.environ
    assert set(REMOVED_KEYS) <= {"ANTHROPIC_API_KEY", "OPENAI_API_KEY"}


def test_eval_keys_puts_the_removed_keys_back_and_allows_requests(
    monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> None:
    fake_key = "sk-ant-" + "x" * 24
    monkeypatch.setattr(conftest, "REMOVED_KEYS", {"ANTHROPIC_API_KEY": fake_key})
    monkeypatch.setattr(request.config.option, "markexpr", "eval")

    request.getfixturevalue("eval_keys")

    assert os.environ["ANTHROPIC_API_KEY"] == fake_key
    assert models.ALLOW_MODEL_REQUESTS is True


def test_eval_keys_skips_the_test_when_no_key_was_removed(
    monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> None:
    monkeypatch.setattr(conftest, "REMOVED_KEYS", {})
    monkeypatch.setattr(request.config.option, "markexpr", "eval")

    with pytest.raises(pytest.skip.Exception):
        request.getfixturevalue("eval_keys")

    assert models.ALLOW_MODEL_REQUESTS is False


@pytest.mark.parametrize("markexpr", ["", "not slow", "not eval", "eval or slow"])
def test_eval_keys_skips_the_test_unless_the_mark_expression_is_exactly_eval(
    monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest, markexpr: str
) -> None:
    fake_key = "sk-ant-" + "x" * 24
    monkeypatch.setattr(conftest, "REMOVED_KEYS", {"ANTHROPIC_API_KEY": fake_key})
    monkeypatch.setattr(request.config.option, "markexpr", markexpr)

    with pytest.raises(pytest.skip.Exception):
        request.getfixturevalue("eval_keys")

    assert "ANTHROPIC_API_KEY" not in os.environ
    assert models.ALLOW_MODEL_REQUESTS is False
