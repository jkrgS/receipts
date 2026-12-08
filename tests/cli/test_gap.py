from pathlib import Path

import pytest

from receipts.domain.gap import GapOverrides
from receipts.domain.profile import Profile
from receipts.service.session import Session
from tests.cli.runner import read_golden, run_cli, squash


def test_goals_lists_every_template_with_its_targets_in_order(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "goals")

    assert result.exit_code == 0
    assert squash(result.stdout) == read_golden("goals.txt")


def test_goals_ends_with_the_line_that_points_at_describe(tmp_path: Path) -> None:
    lines = squash(run_cli(tmp_path, "goals").stdout).splitlines()

    assert lines[-1] == (
        'Or describe your own: receipts profile goal describe "a FastAPI service with Redis".'
    )


@pytest.mark.usefixtures("stored_maya")
def test_gap_shows_the_table_the_transfer_notes_and_the_covered_skills(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "gap")

    assert result.exit_code == 0
    assert squash(result.stdout) == read_golden("gap_maya.txt")
    assert result.stderr == ""


def test_gap_flags_are_saved_and_shown(
    tmp_path: Path, session: Session, stored_maya: Profile
) -> None:
    result = run_cli(tmp_path, "gap", "--add", "Kubernetes", "--remove", "GitHub Actions")

    assert squash(result.stdout) == read_golden("gap_flow.txt")
    assert session.store.overrides.get(stored_maya.id) == GapOverrides({88: 1}, frozenset({1183}))
    assert squash(run_cli(tmp_path, "gap").stdout) == read_golden("gap_flow.txt")


@pytest.mark.usefixtures("stored_maya")
def test_gap_reset_forgets_the_saved_flags(tmp_path: Path) -> None:
    run_cli(tmp_path, "gap", "--add", "Kubernetes", "--remove", "GitHub Actions")

    result = run_cli(tmp_path, "gap", "--reset")

    assert squash(result.stdout) == read_golden("gap_maya.txt")


@pytest.mark.usefixtures("stored_maya")
def test_gap_without_anything_to_learn_says_so(tmp_path: Path) -> None:
    run_cli(tmp_path, "profile", "goal", "set", "stack:Git")

    result = run_cli(tmp_path, "gap")

    assert squash(result.stdout) == (
        "Gap for maya → New stack: Git\n"
        "Nothing to learn: maya already covers New stack: Git.\n"
        "Covered: Git"
    )


@pytest.mark.usefixtures("stored_maya")
def test_gap_prints_the_warning_for_a_removed_prerequisite(tmp_path: Path) -> None:
    run_cli(tmp_path, "profile", "goal", "set", "stack:Kubernetes")

    result = run_cli(tmp_path, "gap", "--remove", "Docker")

    assert result.exit_code == 0
    assert squash(result.stdout).splitlines()[-2:] == [
        "Removed: Docker",
        "You removed Docker, which Kubernetes builds on.",
    ]


@pytest.mark.usefixtures("stored_maya")
def test_gap_shows_a_prerequisite_with_the_skills_that_need_it(tmp_path: Path) -> None:
    run_cli(tmp_path, "profile", "goal", "set", "stack:Kubernetes")
    run_cli(tmp_path, "profile", "skill", "rm", "Docker")

    result = run_cli(tmp_path, "gap")

    assert squash(result.stdout) == (
        "Gap for maya → New stack: Kubernetes\n"
        "Skill Now Target Why Transfer\n"
        "Kubernetes 0 3 goal\n"
        "Docker 0 2 needed by Kubernetes"
    )


@pytest.mark.usefixtures("stored_maya")
@pytest.mark.parametrize(
    ("flags", "message"),
    [
        pytest.param(["--add", "Pythn"], "No skill matches 'Pythn'.", id="unknown-skill"),
        pytest.param(["--add", "Redis:9"], "A level is 1 to 5, not 9.", id="bad-level"),
        pytest.param(
            ["--add", "Redis", "--remove", "redis"],
            "Redis can't be both added and removed.",
            id="both-added-and-removed",
        ),
    ],
)
def test_gap_prints_the_error_and_saves_nothing(
    tmp_path: Path, flags: list[str], message: str
) -> None:
    result = run_cli(tmp_path, "gap", *flags)

    assert result.exit_code == 1
    assert result.stdout == ""
    assert squash(result.stderr).startswith(f"Error: {message}")
    assert squash(run_cli(tmp_path, "gap").stdout) == read_golden("gap_maya.txt")


@pytest.mark.usefixtures("plain_folder_in_cwd")
def test_gap_without_a_goal_asks_for_one(tmp_path: Path) -> None:
    run_cli(tmp_path, "init", "--handle", "sam")

    result = run_cli(tmp_path, "gap")

    assert result.exit_code == 1
    assert squash(result.stderr) == (
        "Error: sam has no goal yet.\n"
        "Run receipts profile goal set GOAL; receipts goals lists them."
    )
