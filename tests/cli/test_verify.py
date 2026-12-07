from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.errors import format_path
from receipts.service.profiles import load_profile, set_skill
from receipts.service.session import Session
from tests.cli.runner import run_cli, squash
from tests.practice import UTIL
from tests.repos import TempRepo
from tests.service.repos import link_practice

pytestmark = pytest.mark.usefixtures("fixed_today")


@pytest.fixture
def root(session: Session, stored_maya: Profile, git_repo_in_cwd: TempRepo) -> str:
    """The shown root of a repository that Maya linked, which is also the working directory."""
    link_practice(session, stored_maya, git_repo_in_cwd)
    return format_path(git_repo_in_cwd.root.resolve())


def test_verify_prints_the_scan_line_each_receipt_with_its_hits_and_the_progress(
    tmp_path: Path, root: str, git_repo_in_cwd: TempRepo
) -> None:
    sha = git_repo_in_cwd.commit({"app/util.py": UTIL}, "Add util")

    result = run_cli(tmp_path, "verify")

    lines = squash(result.stdout).splitlines()
    assert (result.exit_code, result.stderr) == (0, "")
    assert lines[:-1] == [
        f"Scanned 1 commit in {root}: 3 new hits.",
        f"Receipt: Typed functions and modules (Python 1) · evidenced · {sha[:7]}",
        "app/util.py:1-2 · python.typed_functions",
        "app/util.py:5-6 · python.typed_functions",
        "app/util.py:9-10 · python.typed_functions",
        "Exam pending: examiner offline: ANTHROPIC_API_KEY is not set",
        "Your receipt counts as evidenced; run receipts exam --pending to try again.",
        "692 of 724 minutes to go · 35 sessions at 20 min a day · ETA 2027-01-11",
    ]
    assert lines[-1].startswith("Next: First endpoints. Create a FastAPI app")


@pytest.mark.usefixtures("root")
def test_verify_indents_each_hit_by_two_spaces(tmp_path: Path, git_repo_in_cwd: TempRepo) -> None:
    git_repo_in_cwd.commit({"app/util.py": UTIL}, "Add util")

    lines = run_cli(tmp_path, "verify").stdout.splitlines()

    assert lines[2] == "  app/util.py:1-2 · python.typed_functions"


def test_verify_with_nothing_new_scans_no_commits_and_issues_nothing(
    tmp_path: Path, root: str, git_repo_in_cwd: TempRepo
) -> None:
    git_repo_in_cwd.commit({"app/util.py": UTIL}, "Add util")
    run_cli(tmp_path, "verify")

    result = run_cli(tmp_path, "verify")

    assert squash(result.stdout).splitlines()[:2] == [
        f"Scanned 0 commits in {root}: 0 new hits.",
        "692 of 724 minutes to go · 35 sessions at 20 min a day · ETA 2027-01-11",
    ]


def test_verify_counts_one_commit_and_one_hit_in_the_singular(
    tmp_path: Path, root: str, git_repo_in_cwd: TempRepo
) -> None:
    git_repo_in_cwd.commit({"app/one.py": "def one(a: int) -> int:\n    return a\n"}, "Add one")

    result = run_cli(tmp_path, "verify")

    assert squash(result.stdout).splitlines()[0] == f"Scanned 1 commit in {root}: 1 new hit."


def test_verify_of_a_repository_with_no_commits_says_so(tmp_path: Path, root: str) -> None:
    result = run_cli(tmp_path, "verify")

    assert (result.exit_code, result.stderr) == (0, "")
    assert squash(result.stdout) == f"No commits yet in {root}."


def test_verify_prints_a_warning_after_the_scan_line(
    tmp_path: Path, session: Session, stored_maya: Profile, root: str, git_repo_in_cwd: TempRepo
) -> None:
    git_repo_in_cwd.commit({"a.txt": "a\n"}, "Add a")
    [link] = session.store.repos.list_for(stored_maya.id)
    session.store.repos.set_cursor(link.id, "f" * 40)

    result = run_cli(tmp_path, "verify")

    assert squash(result.stdout).splitlines()[:2] == [
        f"Scanned 1 commit in {root}: 0 new hits.",
        "History changed since the last scan; scanning again.",
    ]


def test_verify_prints_the_revision_panel_after_the_scan_line_and_warnings(
    tmp_path: Path, session: Session, root: str, git_repo_in_cwd: TempRepo
) -> None:
    run_cli(tmp_path, "path")
    set_skill(session, load_profile(session, "maya"), "Java", 2, 1)
    git_repo_in_cwd.commit({"app/util.py": UTIL}, "Add util")

    result = run_cli(tmp_path, "verify")

    assert squash(result.stdout).splitlines()[:4] == [
        f"Scanned 1 commit in {root}: 3 new hits.",
        "Revision 2: Java level set to 2",
        "0 added · 0 removed · 17 kept · 0 carried over",
        "Receipt: Typed functions and modules (Python 1) · evidenced · "
        + git_repo_in_cwd.git("rev-parse", "--short=7", "HEAD").stdout.strip(),
    ]


def test_verify_prints_warnings_before_the_revision_panel(
    tmp_path: Path, session: Session, stored_maya: Profile, root: str, git_repo_in_cwd: TempRepo
) -> None:
    run_cli(tmp_path, "path")
    set_skill(session, load_profile(session, "maya"), "Java", 2, 1)
    git_repo_in_cwd.commit({"a.txt": "a\n"}, "Add a")
    [link] = session.store.repos.list_for(stored_maya.id)
    session.store.repos.set_cursor(link.id, "f" * 40)

    result = run_cli(tmp_path, "verify")

    assert squash(result.stdout).splitlines()[:3] == [
        f"Scanned 1 commit in {root}: 0 new hits.",
        "History changed since the last scan; scanning again.",
        "Revision 2: Java level set to 2",
    ]


def test_verify_with_repo_selects_the_repository_around_that_folder(
    tmp_path: Path,
    root: str,
    git_repo_in_cwd: TempRepo,
    monkeypatch: pytest.MonkeyPatch,
    plain_folder: Path,
) -> None:
    git_repo_in_cwd.commit({"app/util.py": UTIL}, "Add util")
    monkeypatch.chdir(plain_folder)

    result = run_cli(tmp_path, "verify", "--repo", str(git_repo_in_cwd.root / "app"))

    assert squash(result.stdout).splitlines()[0] == f"Scanned 1 commit in {root}: 3 new hits."


@pytest.mark.usefixtures("stored_maya")
def test_verify_in_a_repository_that_is_not_linked_asks_to_link_it(
    tmp_path: Path, git_repo_in_cwd: TempRepo
) -> None:
    root = format_path(git_repo_in_cwd.root.resolve())

    result = run_cli(tmp_path, "verify")

    assert result.exit_code == 1
    assert squash(result.stderr) == (
        f"Error: {root} is not linked to maya.\nRun receipts link {root} first."
    )
    assert result.stdout == ""


@pytest.mark.usefixtures("stored_maya", "plain_folder_in_cwd")
def test_verify_outside_a_repository_says_so(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "verify")

    assert result.exit_code == 1
    assert squash(result.stderr).startswith("Error: ")
    assert "is not inside a git repository." in squash(result.stderr)


def test_verify_with_a_folder_that_does_not_exist_is_a_usage_error(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "verify", "--repo", str(tmp_path / "missing"))

    assert result.exit_code == 2


def test_verify_without_a_goal_asks_for_one(
    tmp_path: Path, session: Session, blank_maya: Profile, git_repo_in_cwd: TempRepo
) -> None:
    link_practice(session, blank_maya, git_repo_in_cwd)

    result = run_cli(tmp_path, "verify")

    assert result.exit_code == 1
    assert squash(result.stderr) == (
        "Error: maya has no goal yet.\n"
        "Run receipts profile goal set GOAL; receipts goals lists them."
    )
