from pathlib import Path

import pytest
from rich.text import Text

from receipts.service.profiles import create_profile
from receipts.service.session import Session
from tests.cli.runner import read_golden, run_cli, squash

pytestmark = pytest.mark.usefixtures("fixed_today")


@pytest.mark.usefixtures("stored_maya")
def test_path_shows_the_first_revision_without_a_panel(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "path")

    assert result.exit_code == 0
    assert squash(result.stdout) == read_golden("path_maya.txt")
    assert result.stderr == ""


@pytest.mark.usefixtures("stored_maya")
def test_path_shows_the_same_revision_again_without_a_panel(tmp_path: Path) -> None:
    run_cli(tmp_path, "path")

    result = run_cli(tmp_path, "path")

    assert squash(result.stdout) == read_golden("path_maya.txt")


@pytest.mark.usefixtures("stored_maya")
def test_path_replan_saves_a_revision_and_prints_its_panel(tmp_path: Path) -> None:
    first = squash(run_cli(tmp_path, "path").stdout)

    result = run_cli(tmp_path, "path", "--replan")

    assert squash(result.stdout) == (
        "Revision 2: replanned on request\n"
        "0 added · 0 removed · 17 kept · 0 carried over\n"
        f"{first.replace('revision 1', 'revision 2')}"
    )


@pytest.mark.usefixtures("stored_maya")
def test_path_replans_by_itself_when_a_skill_changes(tmp_path: Path) -> None:
    run_cli(tmp_path, "path")
    run_cli(tmp_path, "profile", "skill", "set", "Python", "3")

    result = run_cli(tmp_path, "path")

    assert squash(result.stdout).splitlines()[:5] == [
        "Revision 2: Python level set to 3",
        "0 added · 3 removed · 14 kept · 0 carried over",
        "- python:1:typed-functions",
        "- python:2:data-and-errors",
        "- python:3:idiomatic-flow",
    ]


@pytest.mark.usefixtures("stored_maya")
def test_path_panel_lists_each_added_step_with_its_skill_and_level(tmp_path: Path) -> None:
    run_cli(tmp_path, "path")
    run_cli(tmp_path, "gap", "--add", "Kubernetes")

    result = run_cli(tmp_path, "path")

    assert squash(result.stdout).splitlines()[:3] == [
        "Revision 2: added Kubernetes",
        "1 added · 0 removed · 17 kept · 0 carried over",
        "+ Kubernetes: Basics practice (Kubernetes 1)",
    ]


@pytest.mark.usefixtures("stored_maya")
def test_path_panel_keeps_a_long_reason_whole_on_a_narrow_terminal(tmp_path: Path) -> None:
    run_cli(tmp_path, "path")
    for name, level in (("Python", "3"), ("SQL", "3"), ("Git", "4"), ("Docker", "2")):
        run_cli(tmp_path, "profile", "skill", "set", name, level)

    result = run_cli(tmp_path, "path", columns=80)

    words = " ".join(Text.from_ansi(result.stdout).plain.split())
    assert (
        "Revision 2: Docker level set to 2; Git level set to 4; Python level set to 3; "
        "SQL level set to 3" in words
    )


@pytest.mark.usefixtures("stored_maya")
def test_path_of_a_goal_with_nothing_to_learn_says_done(tmp_path: Path) -> None:
    run_cli(tmp_path, "profile", "goal", "set", "stack:Git")

    result = run_cli(tmp_path, "path")

    assert squash(result.stdout) == (
        "Path for maya → New stack: Git · revision 1\n# Step Skill Minutes Proof State\nDone."
    )


@pytest.mark.usefixtures("stored_maya")
def test_path_counts_the_sessions_at_the_profiles_daily_budget(tmp_path: Path) -> None:
    run_cli(tmp_path, "profile", "daily", "45")

    result = run_cli(tmp_path, "path")

    assert squash(result.stdout).splitlines()[-2] == (
        "724 of 724 minutes to go · 17 sessions at 45 min a day · ETA 2026-12-24"
    )


@pytest.mark.usefixtures("stored_maya")
def test_path_with_the_profile_option_shows_another_profile_than_the_active_one(
    tmp_path: Path, session: Session, plain_folder: Path
) -> None:
    create_profile(session, "sam", years=1, daily_minutes=30, goal_text=None, here=plain_folder)

    result = run_cli(tmp_path, "--profile", "maya", "path")

    assert result.exit_code == 0
    assert squash(result.stdout).splitlines()[0] == (
        "Path for maya → Python backend engineer · revision 1"
    )


@pytest.mark.usefixtures("plain_folder_in_cwd")
def test_path_without_a_goal_asks_for_one(tmp_path: Path) -> None:
    run_cli(tmp_path, "init", "--handle", "sam")

    result = run_cli(tmp_path, "path")

    assert result.exit_code == 1
    assert squash(result.stderr) == (
        "Error: sam has no goal yet.\n"
        "Run receipts profile goal set GOAL; receipts goals lists them."
    )
