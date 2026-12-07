import fcntl
from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.service import profiles
from receipts.service.profiles import load_profile, set_skill
from receipts.service.session import Session
from tests.cli.runner import read_plain, run_cli, squash
from tests.examiner.fakes import make_agent
from tests.examiner.samples import make_citation, make_verdict
from tests.practice import MAIN
from tests.repos import TempRepo
from tests.service.examining import use_agent, use_examiner

pytestmark = pytest.mark.usefixtures("fixed_today")
MAIN_PASS = make_verdict("pass", citations=[make_citation(3, "app = FastAPI()", "app/main.py")])


def is_lock_held(home: Path) -> bool:
    """Say whether someone else holds the exam lock under `home`."""
    with (home / "exam.lock").open("a") as other:
        try:
            fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        return False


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


def test_exam_loads_the_profile_under_the_exam_lock(
    waiting: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = waiting
    held: list[bool] = []
    load = profiles.load_profile

    def probe(session: Session, handle: str | None) -> Profile:
        held.append(is_lock_held(home))
        return load(session, handle)

    monkeypatch.setattr(profiles, "load_profile", probe)
    run_cli(home, "exam", "--pending")

    assert held == [True]
