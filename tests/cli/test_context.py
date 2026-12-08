from pathlib import Path

import pytest
import typer
import typer.main

from receipts.cli import app
from receipts.cli.context import Options, handle_errors
from receipts.errors import ReceiptsError


def make_context(*, debug: bool = False) -> typer.Context:
    """Return a context holding the global options, as the app's callback leaves it."""
    ctx = typer.Context(typer.main.get_command(app))
    ctx.obj = Options(None, None, debug)
    return ctx


def test_a_receipts_error_prints_its_message_and_hint_and_exits_1(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(typer.Exit) as raised, handle_errors(make_context()):
        raise ReceiptsError("No way.", "Try again.")

    assert raised.value.exit_code == 1
    assert capsys.readouterr().err == "Error: No way.\nTry again.\n"


def test_an_unexpected_error_prints_its_class_only(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    with pytest.raises(typer.Exit) as raised, handle_errors(make_context()):
        raise RuntimeError(f"disk trouble at {tmp_path}")

    assert raised.value.exit_code == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "Error: unexpected failure (RuntimeError).\n"
        "Run the command again with --debug to see the traceback.\n"
    )


def test_the_hook_prints_one_line_and_exits_0(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(typer.Exit) as raised, handle_errors(make_context(), hook=True):
        raise ReceiptsError("No way.", "Try again.")

    assert raised.value.exit_code == 0
    assert capsys.readouterr().err == "receipts: No way.\n"


@pytest.mark.parametrize("debug", [True, False])
def test_debug_alone_lets_the_error_propagate(
    capsys: pytest.CaptureFixture[str], *, debug: bool
) -> None:
    expected = RuntimeError if debug else typer.Exit

    with pytest.raises(expected), handle_errors(make_context(debug=debug)):
        raise RuntimeError("boom")

    assert (capsys.readouterr().err == "") is debug


@pytest.mark.parametrize("failure", [typer.Exit(3), typer.Abort(), typer.BadParameter("no way")])
def test_typers_own_exceptions_pass_through(
    capsys: pytest.CaptureFixture[str], failure: Exception
) -> None:
    with pytest.raises(type(failure)) as raised, handle_errors(make_context()):
        raise failure

    assert raised.value is failure
    assert capsys.readouterr().err == ""


def test_no_error_runs_the_block_and_prints_nothing(capsys: pytest.CaptureFixture[str]) -> None:
    ran = []

    with handle_errors(make_context()):
        ran.append(True)

    assert ran == [True]
    assert capsys.readouterr() == ("", "")
