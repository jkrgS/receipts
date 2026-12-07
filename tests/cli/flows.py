"""What the flow tests share: Maya's profile in a fresh home, and commands that must succeed."""

import os
from pathlib import Path

import pytest

from tests.cli.runner import run_cli, squash
from tests.personas import MAYA_SKILLS

INIT = [
    "init",
    "--handle",
    "maya",
    "--goal",
    "python-backend",
    "--daily-minutes",
    "20",
    "--years",
    "5",
]
SKILLS = [
    ["profile", "skill", "set", name, str(level), "--years", str(years)]
    for name, (level, years) in MAYA_SKILLS.items()
]


def start_maya(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Give Maya a receipts home with her ten skills and the repository around the cwd linked."""
    for name in [name for name in os.environ if name.startswith("RECEIPTS_")]:
        monkeypatch.delenv(name)
    home = tmp_path / "data"
    for command in (INIT, *SKILLS):
        assert run_cli(home, *command).exit_code == 0
    return home


def read_lines(home: Path, *command: str) -> list[str]:
    """Run a command that must succeed cleanly, and return its output squashed into lines."""
    result = run_cli(home, *command)
    assert (result.exit_code, result.stderr) == (0, "")
    return squash(result.stdout).splitlines()
