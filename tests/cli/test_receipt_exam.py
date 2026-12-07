from pathlib import Path

import pytest
from rich.text import Text

from receipts.domain.profile import Profile
from receipts.service.session import Session
from tests.cli.runner import run_cli
from tests.examiner.samples import make_verdict
from tests.practice import UTIL
from tests.repos import TempRepo
from tests.service.examining import use_examiner
from tests.service.repos import link_practice

pytestmark = pytest.mark.usefixtures("fixed_today")


@pytest.fixture
def committed(
    session: Session, stored_maya: Profile, git_repo_in_cwd: TempRepo, tmp_path: Path
) -> tuple[Path, str]:
    """A home where Maya linked the working repository and committed `app/util.py`."""
    link_practice(session, stored_maya, git_repo_in_cwd)
    return tmp_path, git_repo_in_cwd.commit({"app/util.py": UTIL}, "Add util")


def read_plain(home: Path, *command: str) -> list[str]:
    result = run_cli(home, *command)
    assert (result.exit_code, result.stderr) == (0, "")
    return Text.from_ansi(result.stdout).plain.splitlines()


def test_receipt_prints_the_verdict_block_right_after_the_exam_line(
    committed: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, sha = committed
    use_examiner(monkeypatch, make_verdict("needs_work"))
    run_cli(home, "verify")

    lines = read_plain(home, "receipt", "1")

    assert lines[:8] == [
        f"Typed functions and modules (Python 1) · evidenced · {sha[:7]}",
        "Exam: done",
        "Verdict: needs work · level 1 · fake-examiner",
        "  Both parameters and the return type are annotated.",
        "  Cited app/util.py:1: def add",
        "  Strengths: Full annotations",
        "  Micro-task: Annotate the next function in app/util.py.",
        "",
    ]
    assert lines[8] == "app/util.py:1-2 · python.typed_functions"


def test_receipt_with_a_pending_exam_shows_the_failure_and_no_verdict(
    committed: tuple[Path, str],
) -> None:
    home, _ = committed
    run_cli(home, "verify")

    lines = read_plain(home, "receipt", "1")

    assert lines[1:3] == [
        "Exam: pending: examiner offline: ANTHROPIC_API_KEY is not set",
        "",
    ]
