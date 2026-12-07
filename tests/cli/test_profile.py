from pathlib import Path

import pytest
from rich.text import Text

from receipts.domain.profile import SkillLevel
from receipts.service.profiles import create_profile, load_profile
from receipts.service.session import Session
from tests.cli.runner import run_cli, squash
from tests.repos import TempRepo

SHOW_MAYA = """\
maya · 5 years · 20 min a day · goal: Python backend engineer
Skill Level Years
Docker 1 Basics 1
Express.js 4 Advanced 4
Git 3 Practitioner 5
JavaScript 4 Advanced 5
Jest 3 Practitioner 3
MySQL 3 Practitioner 3
Node.js 4 Advanced 4
React.js 3 Practitioner 3
SQL 2 Working 3
TypeScript 4 Advanced 4"""


@pytest.mark.usefixtures("stored_maya")
def test_show_prints_the_heading_and_the_skills_by_name(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "profile", "show")

    assert result.exit_code == 0
    assert squash(result.stdout) == SHOW_MAYA
    assert result.stderr == ""


@pytest.mark.usefixtures("git_repo")
def test_show_ends_the_heading_without_a_goal_and_lists_each_linked_repository(
    tmp_path: Path, session: Session, home: Path
) -> None:
    practice = TempRepo(home / "practice")
    practice.root.mkdir()
    practice.git("init", "--initial-branch", "main")
    create_profile(session, "sam", years=1.5, daily_minutes=30, goal_text=None, here=practice.root)

    result = run_cli(tmp_path, "profile", "show")

    assert squash(result.stdout) == (
        "sam · 1.5 years · 30 min a day · no goal yet\nSkill Level Years\nLinked: ~/practice"
    )


@pytest.mark.usefixtures("stored_maya")
def test_show_orders_skills_by_casefolded_name(tmp_path: Path) -> None:
    run_cli(tmp_path, "profile", "skill", "set", "jQuery", "2")

    result = run_cli(tmp_path, "profile", "show")

    names = [line.split()[0] for line in squash(result.stdout).splitlines()[2:]]
    assert names == [
        "Docker",
        "Express.js",
        "Git",
        "JavaScript",
        "Jest",
        "jQuery",
        "MySQL",
        "Node.js",
        "React.js",
        "SQL",
        "TypeScript",
    ]


@pytest.mark.usefixtures("stored_maya")
def test_show_with_a_handle_option_shows_that_profile(
    tmp_path: Path, session: Session, plain_folder: Path
) -> None:
    create_profile(session, "sam", years=1, daily_minutes=30, goal_text=None, here=plain_folder)

    result = run_cli(tmp_path, "--profile", "maya", "profile", "show")

    assert squash(result.stdout).splitlines()[0] == SHOW_MAYA.splitlines()[0]


def test_show_before_any_profile_asks_for_init(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "profile", "show")

    assert result.exit_code == 1
    assert result.stdout == ""
    assert squash(result.stderr) == "Error: No profile yet.\nRun receipts init."


@pytest.mark.usefixtures("stored_maya")
def test_list_marks_the_active_profile(
    tmp_path: Path, session: Session, plain_folder: Path
) -> None:
    create_profile(session, "sam", years=1, daily_minutes=30, goal_text=None, here=plain_folder)
    run_cli(tmp_path, "profile", "use", "maya")

    result = run_cli(tmp_path, "profile", "list")

    assert result.exit_code == 0
    assert Text.from_ansi(result.stdout).plain.splitlines()[3:5] == [
        " * maya   Python backend engineer   10     ",
        "   sam    none                      0      ",
    ]


@pytest.mark.usefixtures("stored_maya")
def test_use_switches_the_active_profile(
    tmp_path: Path, session: Session, plain_folder: Path
) -> None:
    create_profile(session, "sam", years=1, daily_minutes=30, goal_text=None, here=plain_folder)

    result = run_cli(tmp_path, "profile", "use", "maya")

    assert squash(result.stdout) == "Active profile: maya."
    assert session.store.profiles.get_active_handle() == "maya"


def test_use_of_an_unknown_profile_prints_the_error_and_the_hint(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "profile", "use", "nobody")

    assert result.exit_code == 1
    assert squash(result.stderr) == "Error: No profile named 'nobody'.\nRun receipts profile list."


@pytest.mark.usefixtures("stored_maya")
def test_skill_set_resolves_the_skill_and_stores_it(tmp_path: Path, session: Session) -> None:
    result = run_cli(tmp_path, "profile", "skill", "set", "k8s", "2", "--years", "1.5")

    assert squash(result.stdout) == "Kubernetes set to level 2 (Working)."
    assert load_profile(session, "maya").skills[88] == SkillLevel(88, 2, 1.5)


@pytest.mark.usefixtures("stored_maya")
def test_skill_set_of_an_unknown_skill_suggests_names(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "profile", "skill", "set", "Pythn", "2")

    assert result.exit_code == 1
    assert squash(result.stderr) == "Error: No skill matches 'Pythn'.\nDid you mean Python?"


@pytest.mark.usefixtures("stored_maya")
def test_skill_set_rejects_a_level_outside_one_to_five_as_a_usage_error(tmp_path: Path) -> None:
    assert run_cli(tmp_path, "profile", "skill", "set", "Python", "6").exit_code == 2
    assert run_cli(tmp_path, "profile", "skill", "set", "Python", "0").exit_code == 2
    assert (
        run_cli(tmp_path, "profile", "skill", "set", "Python", "2", "--years", "-1").exit_code == 2
    )


@pytest.mark.usefixtures("stored_maya")
def test_skill_rm_removes_the_skill(tmp_path: Path, session: Session) -> None:
    result = run_cli(tmp_path, "profile", "skill", "rm", "docker")

    assert squash(result.stdout) == "Removed Docker from maya's skills."
    assert 13 not in load_profile(session, "maya").skills


@pytest.mark.usefixtures("stored_maya")
def test_skill_rm_of_a_skill_the_profile_lacks_prints_the_error(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "profile", "skill", "rm", "Python")

    assert result.exit_code == 1
    assert squash(result.stderr) == "Error: maya has no Python skill."


@pytest.mark.usefixtures("stored_maya")
def test_goal_set_changes_the_goal(tmp_path: Path, session: Session) -> None:
    result = run_cli(tmp_path, "profile", "goal", "set", "ai engineer")

    assert squash(result.stdout) == "Goal set to AI engineer (Python)."
    goal = load_profile(session, "maya").goal
    assert goal is not None
    assert goal.key == "ai-engineer-python"


@pytest.mark.usefixtures("stored_maya")
def test_goal_set_of_an_unknown_goal_prints_the_error(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "profile", "goal", "set", "xyzzy")

    assert result.exit_code == 1
    assert squash(result.stderr).startswith("Error: No goal matches 'xyzzy'.")


@pytest.mark.usefixtures("stored_maya")
def test_daily_sets_the_budget(tmp_path: Path, session: Session) -> None:
    result = run_cli(tmp_path, "profile", "daily", "45")

    assert squash(result.stdout) == "Daily budget set to 45 minutes."
    assert load_profile(session, "maya").daily_minutes == 45


@pytest.mark.usefixtures("stored_maya")
def test_daily_rejects_minutes_outside_the_range_as_a_usage_error(tmp_path: Path) -> None:
    assert run_cli(tmp_path, "profile", "daily", "0").exit_code == 2
    assert run_cli(tmp_path, "profile", "daily", "1441").exit_code == 2
