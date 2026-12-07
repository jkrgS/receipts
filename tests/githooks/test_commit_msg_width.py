"""The body-width rule: checked in the hook's mode, never in the range mode."""

import pytest

from scripts.githooks.commit_msg import check_message, main
from tests.repos import TempRepo

URL = "https://example.com/" + "a" * 80


def _words(width: int) -> str:
    """A line of single-letter words, `width` characters long."""
    return ("w " * width)[:width]


def _body(*lines: str) -> str:
    return "feat: x\n\n" + "\n".join(lines)


@pytest.mark.parametrize(
    "message",
    [
        pytest.param(_body(_words(72)), id="72-characters"),
        pytest.param(_body(URL), id="bare-url"),
        pytest.param(_body(f"  {URL}"), id="indented-url"),
        pytest.param(_body(f"- {URL}"), id="bullet-url"),
        pytest.param(_body(f"  * {URL}"), id="indented-star-bullet-url"),
        pytest.param(_body(f"12. {URL}"), id="numbered-url"),
    ],
)
def test_a_body_line_that_fits_or_cannot_break_passes(message: str) -> None:
    assert check_message(message, "", body_width=True) == []


@pytest.mark.parametrize(
    ("message", "problem"),
    [
        pytest.param(
            _body(_words(73)), "body line 3 has 73 characters; the limit is 72", id="73-characters"
        ),
        pytest.param(
            _body("short", "word " * 15),
            "body line 4 has 75 characters; the limit is 72",
            id="second-body-line",
        ),
        pytest.param(
            _body(f"- see {URL}"),
            f"body line 3 has {len(f'- see {URL}')} characters; the limit is 72",
            id="bullet-with-prose-and-url",
        ),
        pytest.param(
            _body(f"{URL} "),
            f"body line 3 has {len(URL) + 1} characters; the limit is 72",
            id="url-with-trailing-space",
        ),
        pytest.param(
            "feat: x\n" + _words(73),
            "body line 2 has 73 characters; the limit is 72",
            id="no-blank-line",
        ),
    ],
)
def test_a_long_breakable_body_line_is_reported(message: str, problem: str) -> None:
    assert problem in check_message(message, "", body_width=True)


def test_the_subject_is_not_a_body_line() -> None:
    assert check_message("feat: " + "x" * 66, "", body_width=True) == []


def test_the_width_problem_comes_after_the_blank_line_rule_and_before_the_decisions() -> None:
    message = "feat: x\n" + _words(73) + "\n\nDecision: D99"

    assert check_message(message, "", body_width=True) == [
        "the body must follow a blank line",
        "body line 2 has 73 characters; the limit is 72",
        "D99 is not logged in .worklog/README.md",
    ]


def test_width_is_not_checked_by_default() -> None:
    assert check_message(_body(_words(100)), "") == []


def test_the_hook_rejects_a_long_body_line(
    git_repo_in_cwd: TempRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    message_file = git_repo_in_cwd.root / "COMMIT_EDITMSG"
    message_file.write_text(_body(_words(73)), encoding="utf-8")

    assert main([str(message_file)]) == 1
    assert "commit-msg: body line 3 has 73 characters; the limit is 72" in capsys.readouterr().err


def test_range_mode_accepts_a_long_body_line(
    git_repo_in_cwd: TempRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    git_repo_in_cwd.commit({"a.txt": "a"}, _body(_words(100)))
    capsys.readouterr()

    assert main(["--range", "HEAD"]) == 0
    assert capsys.readouterr().out == "commit-msg: checked 1 commit\n"
