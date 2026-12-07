from pathlib import Path

import pytest

from receipts.service.profiles import load_profile
from receipts.service.session import Session
from tests.cli.runner import run_cli, squash
from tests.repos import TempRepo

NEXT = "Next: receipts profile skill set SKILL LEVEL for each skill you have, then receipts gap."


def test_init_outside_a_repository_creates_the_profile_and_links_nothing(
    tmp_path: Path, plain_folder: Path, monkeypatch: pytest.MonkeyPatch, session: Session
) -> None:
    monkeypatch.chdir(plain_folder)

    result = run_cli(tmp_path, "init", "--handle", "maya", "--goal", "python-backend")

    assert result.exit_code == 0
    assert squash(result.stdout) == f"Created profile maya and made it active.\n{NEXT}"
    assert result.stderr == ""
    profile = load_profile(session, "maya")
    assert (profile.experience_years, profile.daily_minutes) == (0, 30)
    assert profile.goal is not None
    assert profile.goal.key == "python-backend"


def test_init_stores_the_options(
    tmp_path: Path, plain_folder: Path, monkeypatch: pytest.MonkeyPatch, session: Session
) -> None:
    monkeypatch.chdir(plain_folder)

    run_cli(tmp_path, "init", "--handle", "maya", "--daily-minutes", "20", "--years", "5.5")

    profile = load_profile(session, "maya")
    assert (profile.experience_years, profile.daily_minutes, profile.goal) == (5.5, 20, None)


def test_init_in_a_repository_links_it_from_head(tmp_path: Path, git_repo_in_cwd: TempRepo) -> None:
    sha = git_repo_in_cwd.commit({"app.py": "print('hi')\n"}, "feat: add app")

    result = run_cli(tmp_path, "init", "--handle", "maya")

    root = git_repo_in_cwd.root.resolve()
    assert squash(result.stdout) == (
        f"Created profile maya and made it active.\nLinked {root} from {sha[:7]}.\n{NEXT}"
    )


def test_init_in_a_repository_without_commits_counts_every_commit(
    tmp_path: Path, git_repo_in_cwd: TempRepo
) -> None:
    result = run_cli(tmp_path, "init", "--handle", "maya")

    root = git_repo_in_cwd.root.resolve()
    assert squash(result.stdout) == (
        f"Created profile maya and made it active.\nLinked {root}; every commit counts.\n{NEXT}"
    )


def test_init_asks_for_the_handle_when_it_is_missing(
    tmp_path: Path, plain_folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(plain_folder)

    result = run_cli(tmp_path, "init", input="maya\n")

    assert result.exit_code == 0
    assert squash(result.stdout) == (
        f"Handle: maya\nCreated profile maya and made it active.\n{NEXT}"
    )


def test_init_with_a_bad_handle_prints_the_error_and_exits_1(
    tmp_path: Path, plain_folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(plain_folder)

    result = run_cli(tmp_path, "init", "--handle", "Maya")

    assert result.exit_code == 1
    assert result.stdout == ""
    assert squash(result.stderr) == (
        "Error: A handle is 1 to 32 lowercase letters, digits, - or _, "
        "and starts with a letter or digit."
    )


def test_init_with_a_taken_handle_prints_the_error_and_the_hint(
    tmp_path: Path, plain_folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(plain_folder)
    run_cli(tmp_path, "init", "--handle", "maya")

    result = run_cli(tmp_path, "init", "--handle", "maya")

    assert result.exit_code == 1
    assert squash(result.stderr) == (
        "Error: A profile named 'maya' already exists.\nRun receipts profile use maya."
    )


def test_init_with_an_unknown_goal_names_the_way_out(
    tmp_path: Path, plain_folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(plain_folder)

    result = run_cli(tmp_path, "init", "--handle", "maya", "--goal", "xyzzy")

    assert result.exit_code == 1
    assert squash(result.stderr) == (
        "Error: No goal matches 'xyzzy'.\n"
        "Run receipts goals to see every goal, or use stack:<skill>."
    )


@pytest.mark.parametrize(
    "options",
    [
        pytest.param(["--daily-minutes", "0"], id="no-minutes"),
        pytest.param(["--daily-minutes", "1441"], id="more-than-a-day"),
        pytest.param(["--years", "-1"], id="negative-years"),
        pytest.param(["--years", "many"], id="years-not-a-number"),
    ],
)
def test_init_rejects_a_number_out_of_range_as_a_usage_error(
    tmp_path: Path, options: list[str]
) -> None:
    result = run_cli(tmp_path, "init", "--handle", "maya", *options)

    assert result.exit_code == 2
    assert not (tmp_path / "receipts.db").exists()
