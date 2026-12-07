"""Helpers the CLI tests share: run a command against a data folder, and read its output."""

from pathlib import Path

from rich.text import Text
from typer.testing import CliRunner, Result

from receipts.cli import app


def run_cli(home: Path, *args: str, stdin: str | None = None, columns: int = 1000) -> Result:
    """Run `receipts --home HOME ARGS` on a terminal `columns` wide, by default too wide to wrap."""
    return CliRunner().invoke(
        app, ["--home", str(home), *args], input=stdin, env={"COLUMNS": str(columns)}
    )


def squash(output: str) -> str:
    """Return output as plain text: spaces collapsed, blank lines and table rules dropped."""
    lines = (" ".join(line.split()) for line in Text.from_ansi(output).plain.splitlines())
    return "\n".join(line for line in lines if line.strip("─"))


def plain_lines(output: str) -> list[str]:
    """Return output as plain text, line by line, with no spacing or rules touched."""
    return Text.from_ansi(output).plain.splitlines()


def read_golden(name: str) -> str:
    """Return a golden output from `tests/cli/golden/`, without its final newline."""
    return (Path(__file__).parent / "golden" / name).read_text(encoding="utf-8").rstrip("\n")


def read_plain(home: Path, *command: str) -> list[str]:
    """Run a command that must succeed cleanly, and return its plain output, line by line."""
    result = run_cli(home, *command)
    assert (result.exit_code, result.stderr) == (0, "")
    return plain_lines(result.stdout)
