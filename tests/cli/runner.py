"""Helpers the CLI tests share: run a command against a data folder, and read its output."""

from pathlib import Path

from rich.text import Text
from typer.testing import CliRunner, Result

from receipts.cli import app


def run_cli(home: Path, *args: str, input: str | None = None) -> Result:
    """Run `receipts --home HOME ARGS` on a terminal wide enough that nothing wraps."""
    return CliRunner().invoke(
        app, ["--home", str(home), *args], input=input, env={"COLUMNS": "1000"}
    )


def squash(output: str) -> str:
    """Return output as plain text: spaces collapsed, blank lines and table rules dropped."""
    lines = (" ".join(line.split()) for line in Text.from_ansi(output).plain.splitlines())
    return "\n".join(line for line in lines if line.strip("─"))


def read_golden(name: str) -> str:
    """Return a golden output from `tests/cli/golden/`, without its final newline."""
    return (Path(__file__).parent / "golden" / name).read_text(encoding="utf-8").rstrip("\n")
