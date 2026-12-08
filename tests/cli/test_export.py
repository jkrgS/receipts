import dataclasses
from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.errors import format_path
from receipts.service.exporting import export_portfolio
from receipts.service.profiles import create_profile
from receipts.service.session import Session
from tests.cli.runner import plain_lines, read_golden, run_cli, squash
from tests.service.portfolios import (
    GITHUB,
    PYTHON,
    TESTING,
    issue_every_kind,
    issue_receipt,
    link_remote,
    make_commit_hit,
)

pytestmark = pytest.mark.usefixtures("fixed_today")


@pytest.fixture
def portfolio(session: Session, stored_maya: Profile, home: Path) -> list[str]:
    """Maya's receipts of every kind, from a repository on GitHub, as `export` should print them."""
    issue_every_kind(session, stored_maya, link_remote(session, stored_maya, home / "p", GITHUB))
    return export_portfolio(session, stored_maya).splitlines()


def test_export_prints_the_portfolio(portfolio: list[str], tmp_path: Path) -> None:
    result = run_cli(tmp_path, "export")

    assert (result.exit_code, result.stderr) == (0, "")
    assert plain_lines(result.stdout) == portfolio


@pytest.mark.usefixtures("portfolio")
def test_export_matches_its_golden(tmp_path: Path) -> None:
    assert "\n".join(plain_lines(run_cli(tmp_path, "export").stdout)) == read_golden(
        "export_maya.txt"
    )


def test_export_with_no_remote_has_no_link(
    session: Session, stored_maya: Profile, home: Path, tmp_path: Path
) -> None:
    issue_every_kind(session, stored_maya, link_remote(session, stored_maya, home / "p", None))

    result = run_cli(tmp_path, "export")

    assert "https://" not in result.stdout
    assert "- Commit: `a1b2c3d`" in plain_lines(result.stdout)


def test_the_profile_option_chooses_whose_portfolio_prints(
    portfolio: list[str], session: Session, plain_folder: Path, tmp_path: Path
) -> None:
    create_profile(
        session, "sam", years=0, daily_minutes=30, goal_text="python-backend", here=plain_folder
    )

    assert plain_lines(run_cli(tmp_path, "export").stdout)[0] == "# Proof portfolio: sam"
    chosen = run_cli(tmp_path, "--profile", "maya", "export")
    assert plain_lines(chosen.stdout) == portfolio


def test_out_writes_the_file_and_prints_where(portfolio: list[str], tmp_path: Path) -> None:
    out = tmp_path / "portfolio.md"

    result = run_cli(tmp_path, "export", "--out", str(out))

    assert (result.exit_code, result.stderr) == (0, "")
    assert squash(result.stdout) == f"Wrote {format_path(out)}."
    assert out.read_text(encoding="utf-8") == "\n".join(portfolio) + "\n"


def test_out_overwrites_the_file(portfolio: list[str], tmp_path: Path) -> None:
    out = tmp_path / "portfolio.md"
    out.write_text("old\n" * 1000, encoding="utf-8")

    run_cli(tmp_path, "export", "--out", str(out))

    assert out.read_text(encoding="utf-8") == "\n".join(portfolio) + "\n"


@pytest.mark.usefixtures("stored_maya")
def test_out_in_a_missing_folder_is_an_error(tmp_path: Path) -> None:
    missing = tmp_path / "missing"

    result = run_cli(tmp_path, "export", "--out", str(missing / "portfolio.md"))

    assert result.exit_code == 1
    assert result.stdout == ""
    assert squash(result.stderr) == f"Error: {format_path(missing)} isn't a folder."


def test_out_naming_a_folder_is_a_usage_error(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "export", "--out", str(tmp_path))

    assert result.exit_code == 2


@pytest.mark.usefixtures("blank_maya")
def test_a_profile_with_no_goal_is_an_error(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "export")

    assert result.exit_code == 1
    assert result.stdout == ""
    assert squash(result.stderr) == (
        "Error: maya has no goal yet.\n"
        "Run receipts profile goal set GOAL; receipts goals lists them."
    )


def test_markup_emoji_and_long_links_print_unchanged(
    session: Session, stored_maya: Profile, home: Path, tmp_path: Path
) -> None:
    repo = link_remote(session, stored_maya, home / "p", GITHUB)
    long_hit = dataclasses.replace(make_commit_hit(), path="app/" + "nested/" * 8 + "util.py")
    issue_receipt(session, stored_maya, PYTHON, Proof.EVIDENCED, repo=repo, hits=[long_hit])
    issue_receipt(
        session, stored_maya, TESTING, Proof.CLAIMED, skipped_reason="[bold]ship[/bold] :smile:"
    )
    expected = export_portfolio(session, stored_maya).splitlines()

    result = run_cli(tmp_path, "export", columns=40)

    assert "- Skipped: [bold]ship[/bold] :smile:" in expected
    assert any(len(line) > 120 and line.startswith("- Evidence: [`app/") for line in expected)
    assert plain_lines(result.stdout) == expected


@pytest.mark.usefixtures("stored_maya")
def test_export_prints_no_revision_panel_for_the_revision_it_saves(tmp_path: Path) -> None:
    run_cli(tmp_path, "path")
    run_cli(tmp_path, "profile", "goal", "set", "ai-engineer-python")

    result = run_cli(tmp_path, "export")

    assert (result.exit_code, result.stderr) == (0, "")
    assert "path revision 2" in result.stdout
    assert "Revision 2:" not in result.stdout
