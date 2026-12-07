from pathlib import Path

import pytest
import typer
from rich.text import Text
from typer.testing import CliRunner

from receipts.cli import app
from receipts.errors import ReceiptsError
from receipts.service import profiles
from receipts.service.session import Session
from tests.cli.runner import run_cli, squash

UNEXPECTED = (
    "Error: unexpected failure (RuntimeError).\n"
    "Run the command again with --debug to see the traceback."
)


def explode(session: Session) -> object:
    """Fail the way an unexpected bug does, with a message that holds a path."""
    raise RuntimeError(f"disk trouble at {session.settings.home}")


def test_home_option_chooses_where_the_data_lives(tmp_path: Path) -> None:
    run_cli(tmp_path / "data", "profile", "list")

    assert (tmp_path / "data" / "receipts.db").is_file()


def test_home_environment_variable_is_used_without_the_option(tmp_path: Path) -> None:
    result = CliRunner().invoke(
        app, ["profile", "list"], env={"RECEIPTS_HOME": str(tmp_path / "env")}
    )

    assert result.exit_code == 0
    assert (tmp_path / "env" / "receipts.db").is_file()


def test_home_option_wins_over_the_environment_variable(tmp_path: Path) -> None:
    result = CliRunner().invoke(
        app,
        ["--home", str(tmp_path / "option"), "profile", "list"],
        env={"RECEIPTS_HOME": str(tmp_path / "env")},
    )

    assert result.exit_code == 0
    assert (tmp_path / "option" / "receipts.db").is_file()
    assert not (tmp_path / "env").exists()


def test_a_bad_setting_prints_its_error_and_exits_1(tmp_path: Path) -> None:
    result = CliRunner().invoke(
        app, ["--home", str(tmp_path), "profile", "list"], env={"RECEIPTS_LLM_TIMEOUT": "soon"}
    )

    assert result.exit_code == 1
    assert squash(result.stderr) == (
        "Error: RECEIPTS_LLM_TIMEOUT must be a number of seconds above 0, not 'soon'\n"
        "Unset it to use the default."
    )


def test_profile_option_with_an_unknown_handle_prints_the_error(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "--profile", "nobody", "profile", "show")

    assert result.exit_code == 1
    assert squash(result.stderr) == "Error: No profile named 'nobody'.\nRun receipts profile list."


@pytest.mark.usefixtures("stored_maya")
def test_short_profile_option_works_like_the_long_one(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "-p", "maya", "profile", "daily", "45")

    assert squash(result.stdout) == "Daily budget set to 45 minutes."


def test_an_unexpected_error_prints_a_message_without_a_traceback_or_a_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(profiles, "list_profiles", explode)

    result = run_cli(tmp_path, "profile", "list")

    assert result.exit_code == 1
    assert result.stdout == ""
    assert squash(result.stderr) == UNEXPECTED
    assert "Traceback" not in result.output
    assert str(tmp_path) not in result.output


def test_debug_lets_an_unexpected_error_propagate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(profiles, "list_profiles", explode)

    result = run_cli(tmp_path, "--debug", "profile", "list")

    assert result.exit_code == 1
    assert isinstance(result.exception, RuntimeError)
    assert str(tmp_path) in str(result.exception)


def test_debug_lets_a_receipts_error_propagate(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "--debug", "profile", "show")

    assert result.exit_code == 1
    assert isinstance(result.exception, ReceiptsError)
    assert result.exception.message == "No profile yet."


@pytest.mark.parametrize(
    ("failure", "exit_code", "message"),
    [
        pytest.param(typer.Exit(3), 3, "", id="exit"),
        pytest.param(typer.Abort(), 1, "Aborted.", id="abort"),
        pytest.param(typer.BadParameter("no way"), 2, "Invalid value: no way", id="bad-parameter"),
    ],
)
def test_typers_own_exceptions_pass_through_the_boundary(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    failure: Exception,
    exit_code: int,
    message: str,
) -> None:
    def fail(_session: Session) -> object:
        """Raise the exception under test from inside the command."""
        raise failure

    monkeypatch.setattr(profiles, "list_profiles", fail)

    result = run_cli(tmp_path, "profile", "list")

    assert result.exit_code == exit_code
    assert message in Text.from_ansi(result.output).plain
    assert "unexpected failure" not in result.output


def test_help_lists_the_commands_and_the_global_options() -> None:
    result = CliRunner().invoke(app, ["--help"], env={"COLUMNS": "200"})
    help_text = Text.from_ansi(result.output).plain

    for word in ("init", "profile", "goals", "link", "gap", "path"):
        assert f"\n│ {word} " in help_text
    for option in ("--profile", "-p", "--home", "--debug", "--version"):
        assert option in help_text


@pytest.mark.parametrize(
    ("command", "flag"),
    [
        pytest.param("gap", "--no-reset", id="gap"),
        pytest.param("path", "--no-replan", id="path"),
        pytest.param("link", "--no-all-history", id="link"),
        pytest.param("exam", "--no-pending", id="exam-pending"),
        pytest.param("exam", "--no-quiet", id="exam-quiet"),
        pytest.param("verify", "--exam", id="verify"),
    ],
)
def test_a_flag_has_no_negated_form(tmp_path: Path, command: str, flag: str) -> None:
    result = run_cli(tmp_path, command, flag)

    assert result.exit_code == 2
    assert f"No such option: {flag}" in squash(result.stderr)
