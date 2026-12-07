import dataclasses
from pathlib import Path

import pytest
from rich.text import Text

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.service.session import Session
from tests.cli.runner import run_cli, squash
from tests.hits import make_hit
from tests.practice import UTIL
from tests.repos import TempRepo
from tests.service.receipts import save_proof
from tests.service.repos import link_practice, verify_repo

pytestmark = pytest.mark.usefixtures("fixed_today")
GITHUB = "https://github.com/maya/practice.git"


@pytest.fixture
def evidenced(
    session: Session, stored_maya: Profile, git_repo: TempRepo, tmp_path: Path
) -> tuple[Path, str]:
    """A home where `app/util.py` was committed and verified; returns it with the commit's sha."""
    link_practice(session, stored_maya, git_repo, remote=GITHUB)
    sha = git_repo.commit({"app/util.py": UTIL}, "Add util")
    verify_repo(session, stored_maya, git_repo)
    return tmp_path, sha


def test_receipt_shows_the_proof_the_commit_the_exam_and_each_hit_numbered(
    evidenced: tuple[Path, str],
) -> None:
    home, sha = evidenced

    result = run_cli(home, "receipt", "1")

    lines = Text.from_ansi(result.stdout).plain.splitlines()
    assert (result.exit_code, result.stderr) == (0, "")
    assert lines[:3] == [
        f"Typed functions and modules (Python 1) · evidenced · {sha[:7]}",
        "Exam: pending: examiner offline: ANTHROPIC_API_KEY is not set",
        "",
    ]
    assert lines[3:7] == [
        "app/util.py:1-2 · python.typed_functions",
        f"https://github.com/maya/practice/blob/{sha}/app/util.py#L1-L2",
        "   1 + | def add(a: int, b: int) -> int:",
        "   2 + |     return a + b",
    ]
    assert lines[8:10] == [
        "app/util.py:5-6 · python.typed_functions",
        f"https://github.com/maya/practice/blob/{sha}/app/util.py#L5-L6",
    ]
    assert len(lines) == 17


def test_a_hit_with_no_github_remote_has_no_permalink_line(
    session: Session, stored_maya: Profile, git_repo: TempRepo, tmp_path: Path
) -> None:
    link_practice(session, stored_maya, git_repo)
    git_repo.commit({"app/util.py": UTIL}, "Add util")
    verify_repo(session, stored_maya, git_repo)

    lines = squash(run_cli(tmp_path, "receipt", "python:1").stdout).splitlines()

    assert lines[2:4] == [
        "app/util.py:1-2 · python.typed_functions",
        "1 + | def add(a: int, b: int) -> int:",
    ]
    assert not any("github.com" in line for line in lines)


def test_a_one_line_hit_shows_its_single_line_number(
    session: Session, stored_maya: Profile, home: Path, tmp_path: Path
) -> None:
    repo = session.store.repos.link(stored_maya.id, home / "practice", None, None)
    session.store.hits.save(repo.id, [dataclasses.replace(make_hit(), line_end=7, line_start=7)])
    [hit] = session.store.hits.list_for(stored_maya.id, ["python.typed_functions"])
    save_proof(session, stored_maya, Proof.EVIDENCED, hit_ids=(hit.id,))

    lines = squash(run_cli(tmp_path, "receipt", "4").stdout).splitlines()

    assert lines[1] == "app/util.py:7 · python.typed_functions"


def test_a_rejected_receipt_shows_its_exam_note_and_a_skip_shows_its_reason(
    session: Session, stored_maya: Profile, tmp_path: Path
) -> None:
    save_proof(
        session,
        stored_maya,
        Proof.REJECTED,
        skipped_reason="I know it.",
        note="The tests are trivial.",
    )

    result = run_cli(tmp_path, "receipt", "4")

    assert squash(result.stdout) == (
        "Your first pytest tests (Automation Testing 1) · rejected\n"
        "Skipped: I know it.\n"
        "Exam: done: The tests are trivial."
    )


@pytest.mark.usefixtures("stored_maya")
def test_a_claim_prints_no_exam_line_and_no_commit(tmp_path: Path) -> None:
    run_cli(tmp_path, "claim", "4")

    result = run_cli(tmp_path, "receipt", "4")

    assert squash(result.stdout) == "Your first pytest tests (Automation Testing 1) · claimed"


@pytest.mark.usefixtures("stored_maya")
def test_a_step_with_no_receipt_says_to_commit_and_verify(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "receipt", "1")

    assert result.exit_code == 1
    assert squash(result.stderr) == (
        "Error: Typed functions and modules has no receipt yet.\n"
        "Commit the code, then run receipts verify."
    )


@pytest.mark.usefixtures("stored_maya")
def test_receipt_of_a_step_that_is_not_in_the_path_is_an_error(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "receipt", "python:9")

    assert result.exit_code == 1
    assert squash(result.stderr).startswith("Error: No step matches 'python:9'.")


@pytest.mark.usefixtures("stored_maya")
def test_receipt_prints_the_revision_panel_first_when_the_path_changed(tmp_path: Path) -> None:
    run_cli(tmp_path, "claim", "python:1")
    run_cli(tmp_path, "profile", "goal", "set", "ai-engineer-python")

    lines = squash(run_cli(tmp_path, "receipt", "python:1").stdout).splitlines()

    assert lines[0] == "Revision 2: goal changed to AI engineer (Python)"
    assert lines[-1] == "Typed functions and modules (Python 1) · claimed"


@pytest.mark.usefixtures("stored_maya")
def test_receipt_needs_a_step(tmp_path: Path) -> None:
    assert run_cli(tmp_path, "receipt").exit_code == 2
