import io

import pytest

from scripts.githooks.pre_push import check_push, main
from tests.conftest import TempRepo

ZERO = "0" * 40
REF = "refs/heads/main"


def _make_line(local_sha: str, remote_sha: str, remote_ref: str = REF) -> str:
    """Build one line of the stdin that git hands to a pre-push hook."""
    return f"{REF} {local_sha} {remote_ref} {remote_sha}\n"


def test_a_fast_forward_passes(git_repo_in_cwd: TempRepo) -> None:
    first = git_repo_in_cwd.commit({"a.txt": "a"}, "feat: first")
    second = git_repo_in_cwd.commit({"b.txt": "b"}, "feat: second")

    assert check_push([_make_line(second, first)]) == []


def test_pushing_what_the_remote_already_has_passes(git_repo_in_cwd: TempRepo) -> None:
    sha = git_repo_in_cwd.commit({"a.txt": "a"}, "feat: first")

    assert check_push([_make_line(sha, sha)]) == []


@pytest.mark.parametrize(
    "zeros", [pytest.param("0" * 40, id="sha1"), pytest.param("0" * 64, id="sha256")]
)
def test_a_new_remote_ref_passes(git_repo_in_cwd: TempRepo, zeros: str) -> None:
    sha = git_repo_in_cwd.commit({"a.txt": "a"}, "feat: first")

    assert check_push([_make_line(sha, zeros, "refs/heads/new")]) == []


@pytest.mark.parametrize(
    "zeros", [pytest.param("0" * 40, id="sha1"), pytest.param("0" * 64, id="sha256")]
)
def test_a_deletion_is_refused(git_repo_in_cwd: TempRepo, zeros: str) -> None:
    sha = git_repo_in_cwd.commit({"a.txt": "a"}, "feat: first")

    assert check_push([f"(delete) {zeros} refs/heads/old {sha}\n"]) == [
        "refusing to delete refs/heads/old"
    ]


def test_rewritten_history_is_refused(git_repo_in_cwd: TempRepo) -> None:
    first = git_repo_in_cwd.commit({"a.txt": "a"}, "feat: first")
    published = git_repo_in_cwd.commit({"b.txt": "b"}, "feat: published")
    git_repo_in_cwd.git("checkout", "--quiet", "-b", "rewritten", first)
    rewritten = git_repo_in_cwd.commit({"c.txt": "c"}, "feat: rewritten")

    assert check_push([_make_line(rewritten, published)]) == [
        "refusing a non-fast-forward push to refs/heads/main: published history is never rewritten"
    ]


def test_an_unknown_remote_sha_asks_for_a_fetch(git_repo_in_cwd: TempRepo) -> None:
    sha = git_repo_in_cwd.commit({"a.txt": "a"}, "feat: first")

    assert check_push([_make_line(sha, "1" * 40)]) == [
        "cannot check the push to refs/heads/main; run git fetch first"
    ]


def test_every_ref_is_checked_and_blank_lines_are_skipped(git_repo_in_cwd: TempRepo) -> None:
    sha = git_repo_in_cwd.commit({"a.txt": "a"}, "feat: first")

    lines = [
        _make_line(ZERO, sha, "refs/heads/a"),
        "\n",
        _make_line(sha, "1" * 40, "refs/heads/b"),
        _make_line(sha, ZERO, "refs/heads/c"),
    ]

    assert check_push(lines) == [
        "refusing to delete refs/heads/a",
        "cannot check the push to refs/heads/b; run git fetch first",
    ]


def test_an_unreadable_line_is_reported() -> None:
    assert check_push(["refs/heads/main abc\n"]) == [
        "cannot read the push line 'refs/heads/main abc'"
    ]


def test_main_prints_problems_to_stderr_and_exits_1(
    git_repo_in_cwd: TempRepo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    sha = git_repo_in_cwd.commit({"a.txt": "a"}, "feat: first")
    monkeypatch.setattr("sys.stdin", io.StringIO(f"(delete) {ZERO} refs/heads/old {sha}\n"))

    assert main() == 1

    assert capsys.readouterr().err == "pre-push: refusing to delete refs/heads/old\n"


def test_main_is_silent_when_the_push_is_fine(
    git_repo_in_cwd: TempRepo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    sha = git_repo_in_cwd.commit({"a.txt": "a"}, "feat: first")
    monkeypatch.setattr("sys.stdin", io.StringIO(_make_line(sha, ZERO)))

    assert main() == 0

    assert capsys.readouterr().err == ""
