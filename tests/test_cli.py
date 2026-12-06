import subprocess
import sys

from rich.text import Text
from typer.testing import CliRunner

from receipts import __version__
from receipts.cli import app

EXPECTED = f"receipts {__version__}\n"


def test_version_flag_prints_the_version() -> None:
    result = CliRunner().invoke(app, ["--version"])

    assert result.exit_code == 0
    assert result.output == EXPECTED


def test_module_entry_point_prints_the_version() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "receipts", "--version"],
        check=True,
        capture_output=True,
        encoding="utf-8",
    )

    assert result.stdout == EXPECTED


def test_help_describes_the_tool() -> None:
    result = CliRunner().invoke(app, ["--help"])
    help_text = Text.from_ansi(result.output).plain

    assert result.exit_code == 0
    assert "A learning path that checks its own homework." in help_text
    assert "--version" in help_text
