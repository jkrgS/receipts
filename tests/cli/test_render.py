from pathlib import Path

import pytest

from receipts.cli.render import pluralize
from tests.cli.runner import run_cli, squash


@pytest.mark.parametrize(
    ("count", "text"),
    [(0, "0 commits"), (1, "1 commit"), (2, "2 commits"), (11, "11 commits")],
)
def test_pluralize_adds_an_s_unless_the_count_is_one(count: int, text: str) -> None:
    assert pluralize(count, "commit") == text


@pytest.mark.usefixtures("stored_maya", "fixed_today")
def test_the_progress_line_of_path_counts_a_single_session_in_the_singular(
    tmp_path: Path,
) -> None:
    run_cli(tmp_path, "profile", "daily", "1000")

    result = run_cli(tmp_path, "path")

    assert squash(result.stdout).splitlines()[-2] == (
        "724 of 724 minutes to go · 1 session at 1000 min a day · ETA 2026-12-08"
    )
