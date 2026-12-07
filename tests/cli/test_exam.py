import fcntl
from pathlib import Path

import pytest
from pydantic_ai.exceptions import ModelAPIError
from rich.text import Text

from receipts.domain.profile import Profile
from receipts.service.profiles import load_profile, set_skill
from receipts.service.session import Session
from tests.cli.runner import run_cli, squash
from tests.examiner.fakes import make_agent
from tests.examiner.samples import make_citation, make_verdict
from tests.practice import MAIN, UTIL
from tests.repos import TempRepo
from tests.service.examining import use_agent, use_examiner
from tests.service.repos import link_practice

pytestmark = pytest.mark.usefixtures("fixed_today")
MAIN_PASS = make_verdict("pass", citations=[make_citation(3, "app = FastAPI()", "app/main.py")])


@pytest.fixture
def waiting(
    session: Session, stored_maya: Profile, git_repo_in_cwd: TempRepo, tmp_path: Path
) -> tuple[Path, str]:
    """A home where `app/util.py` was verified with no key: python:1 is evidenced and pending."""
    link_practice(session, stored_maya, git_repo_in_cwd)
    sha = git_repo_in_cwd.commit({"app/util.py": UTIL}, "Add util")
    assert run_cli(tmp_path, "verify").exit_code == 0
    return tmp_path, sha


def read_plain(home: Path, *command: str) -> list[str]:
    result = run_cli(home, *command)
    assert (result.exit_code, result.stderr) == (0, "")
    return Text.from_ansi(result.stdout).plain.splitlines()


@pytest.mark.usefixtures("stored_maya")
def test_exam_with_neither_a_step_nor_pending_says_what_to_name(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "exam")

    assert result.exit_code == 1
    assert squash(result.stderr) == (
        "Error: Name a step, or pass --pending.\nreceipts exam 3, or receipts exam --pending."
    )
    assert result.stdout == ""


@pytest.mark.usefixtures("stored_maya")
def test_exam_with_both_a_step_and_pending_refuses(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "exam", "1", "--pending")

    assert result.exit_code == 1
    assert squash(result.stderr) == "Error: Give a step or --pending, not both."


@pytest.mark.usefixtures("stored_maya")
def test_exam_of_a_step_with_no_receipt_says_to_commit_and_verify(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "exam", "4")

    assert result.exit_code == 1
    assert squash(result.stderr) == (
        "Error: Your first pytest tests has no receipt yet.\n"
        "Commit the code, then run receipts verify."
    )


@pytest.mark.usefixtures("stored_maya")
def test_exam_pending_with_nothing_pending_says_so(tmp_path: Path) -> None:
    assert read_plain(tmp_path, "exam", "--pending") == ["No exams pending."]


def test_exam_of_a_step_prints_its_receipt_hits_and_verdict_indented(
    waiting: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, sha = waiting
    use_examiner(monkeypatch, make_verdict("pass"))

    lines = read_plain(home, "exam", "1")

    assert lines == [
        f"Receipt: Typed functions and modules (Python 1) · examined · {sha[:7]}",
        "  app/util.py:1-2 · python.typed_functions",
        "  app/util.py:5-6 · python.typed_functions",
        "  app/util.py:9-10 · python.typed_functions",
        "  Verdict: pass · level 1 · fake-examiner",
        "    Both parameters and the return type are annotated.",
        "    Cited app/util.py:1: def add",
        "    Strengths: Full annotations",
        "    Micro-task: Annotate the next function in app/util.py.",
    ]
    assert "Pending exams" not in squash(run_cli(home, "status").stdout)


def test_exam_pending_examines_each_receipt_with_a_blank_line_between(
    waiting: tuple[Path, str], git_repo_in_cwd: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = waiting
    git_repo_in_cwd.commit({"app/main.py": MAIN}, "Add app")
    run_cli(home, "verify")
    use_examiner(monkeypatch, make_verdict("pass"), MAIN_PASS)

    lines = read_plain(home, "exam", "--pending")

    receipts = [i for i, line in enumerate(lines) if line.startswith("Receipt: ")]
    assert [lines[i].split(" (")[0] for i in receipts] == [
        "Receipt: Typed functions and modules",
        "Receipt: First endpoints",
    ]
    assert lines[receipts[1] - 1] == ""
    assert lines.count("") == 1


def test_exam_quiet_prints_nothing_but_still_examines(
    waiting: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = waiting
    use_examiner(monkeypatch, make_verdict("pass"))

    result = run_cli(home, "exam", "--pending", "--quiet")

    assert (result.exit_code, result.stdout, result.stderr) == (0, "", "")
    assert "examined 1" in squash(run_cli(home, "status").stdout)


def test_exam_quiet_still_reports_errors_on_stderr(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "exam", "--quiet")

    assert (result.exit_code, result.stdout) == (1, "")
    assert result.stderr.startswith("Error: ")


def test_a_failed_exam_prints_why_and_stays_pending(
    waiting: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = waiting
    monkeypatch.setenv("RECEIPTS_LLM_FAULT", "api_error")
    monkeypatch.setenv("RECEIPTS_FALLBACK_MODEL", "")

    lines = read_plain(home, "exam", "--pending")

    assert lines[4:6] == [
        "  Exam pending: provider error (ModelAPIError)",
        "    Your receipt counts as evidenced; run receipts exam --pending to try again.",
    ]
    assert "Pending exams: 1" in squash(run_cli(home, "status").stdout)


def test_a_retry_that_fails_leaves_the_earlier_verdict_beside_the_failure(
    waiting: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = waiting
    use_examiner(monkeypatch, make_verdict("needs_work"))
    run_cli(home, "exam", "1")
    use_examiner(monkeypatch, ModelAPIError("fake-examiner", "down"))
    run_cli(home, "exam", "1")

    lines = read_plain(home, "receipt", "1")

    assert lines[1:3] == [
        "Exam: pending: provider error (ModelAPIError)",
        "Verdict: needs work · level 1 · fake-examiner",
    ]


def test_exam_prints_the_revision_panel_first_when_the_path_changed(
    waiting: tuple[Path, str], session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = waiting
    set_skill(session, load_profile(session, "maya"), "Java", 2, 1)
    use_examiner(monkeypatch, make_verdict("pass"))

    lines = squash(run_cli(home, "exam", "--pending").stdout).splitlines()

    assert lines[:2] == [
        "Revision 2: Java level set to 2",
        "0 added · 0 removed · 17 kept · 1 carried over",
    ]


def test_exam_holds_the_exam_lock_while_it_examines(
    waiting: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = waiting
    held: list[bool] = []
    script = use_examiner(monkeypatch, make_verdict("pass"))

    def probe() -> object:
        with (home / "exam.lock").open("a") as other:
            try:
                fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                held.append(True)
            else:
                held.append(False)
        return make_agent(script)

    use_agent(monkeypatch, probe)  # type: ignore[arg-type]  # the probe returns the agent
    run_cli(home, "exam", "1")

    assert held == [True]
