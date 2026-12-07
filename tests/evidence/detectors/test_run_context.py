import ast

import pytest

from receipts.evidence.detectors import FileContext, build_context


@pytest.mark.parametrize(
    ("text", "lines"),
    [
        pytest.param("", (), id="empty-file"),
        pytest.param("\n", ("",), id="one-blank-line"),
        pytest.param("a\nb\n", ("a", "b"), id="trailing-newline"),
        pytest.param("a\nb", ("a", "b"), id="no-trailing-newline"),
        pytest.param("a\n\nb\n", ("a", "", "b"), id="blank-line-inside"),
        pytest.param("a\r\nb\r\n", ("a\r", "b\r"), id="carriage-returns-stay"),
        pytest.param("a\x0cb\u2028c\nd\n", ("a\x0cb\u2028c", "d"), id="only-newlines-split"),
    ],
)
def test_lines_agree_with_how_git_counts(text: str, lines: tuple[str, ...]) -> None:
    assert build_context("notes.md", text).lines == lines


def test_a_python_file_gets_a_tree() -> None:
    context = build_context("app/main.py", "x = 1\n")

    assert isinstance(context.tree, ast.Module)
    assert context.text == "x = 1\n"


@pytest.mark.parametrize("path", ["a.sql", "Dockerfile", "a.md", "main.pyi", "a.py.txt"])
def test_a_file_that_is_not_python_gets_no_tree(path: str) -> None:
    assert build_context(path, "x = 1\n").tree is None


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("def (:\n", id="syntax-error"),
        pytest.param("x = 1\0\n", id="null-byte"),
        pytest.param("1" + "+1" * 100_000, id="too-deep"),
    ],
)
def test_a_python_file_that_does_not_parse_gets_no_tree(text: str) -> None:
    assert build_context("a.py", text).tree is None


def test_a_syntax_warning_stays_silent(recwarn: pytest.WarningsRecorder) -> None:
    context = build_context("a.py", 'pattern = "\\d+"\nsame = 1 is 1\n')

    assert context.tree is not None
    assert len(recwarn) == 0


def test_the_context_of_a_file_is_what_run_file_gives_finders() -> None:
    context = build_context("a.py", "x = 1\n")

    assert context == FileContext("a.py", "x = 1\n", ("x = 1",), context.tree)
    assert context.tree is not None
