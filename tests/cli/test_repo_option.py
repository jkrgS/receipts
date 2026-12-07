from pathlib import Path

import pytest

from tests.cli.runner import run_cli, squash

COMMANDS = [("hook", "install"), ("hook", "uninstall"), ("verify",)]
HELP = "A folder inside a linked repository; default: the current folder."


@pytest.mark.parametrize("command", COMMANDS)
def test_a_repo_that_does_not_exist_is_a_usage_error(
    tmp_path: Path, command: tuple[str, ...]
) -> None:
    result = run_cli(tmp_path, *command, "--repo", str(tmp_path / "missing"))

    assert result.exit_code == 2


@pytest.mark.parametrize("command", COMMANDS)
def test_a_repo_that_is_a_file_is_a_usage_error(tmp_path: Path, command: tuple[str, ...]) -> None:
    file = tmp_path / "notes.txt"
    file.write_text("hello", encoding="utf-8")

    result = run_cli(tmp_path, *command, "--repo", str(file))

    assert result.exit_code == 2


@pytest.mark.parametrize("command", COMMANDS)
def test_the_help_describes_the_repo_option(tmp_path: Path, command: tuple[str, ...]) -> None:
    result = run_cli(tmp_path, *command, "--help")

    assert HELP in squash(result.stdout)
    assert "<RepoOption>" not in result.stdout
