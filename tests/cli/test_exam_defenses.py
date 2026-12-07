from pathlib import Path

import pytest
from pydantic_ai import Agent

from receipts.examiner.schema import Grade, GradeContext
from tests.cli.runner import read_plain, run_cli, squash
from tests.examiner.fakes import make_grader
from tests.examiner.samples import make_citation, make_grade, make_verdict
from tests.service.defending import use_grader
from tests.service.examining import OFFLINE, is_lock_held, use_examiner

pytestmark = pytest.mark.usefixtures("fixed_today")

TITLE = "Typed functions and modules (Python 1)"
MAIN_CITE = make_citation(3, "app = FastAPI()", "app/main.py")
GRADED = [f"Defense for {TITLE}:", "  Grade: pass · fake-grader", "    You named what it returns."]


@pytest.fixture
def answered(waiting: tuple[Path, str]) -> Path:
    """A home where python:1 was defended with no key: its answer is saved, ungraded."""
    home, _ = waiting
    assert run_cli(home, "defend", "1", stdin="It returns the sum.\n\n").exit_code == 0
    return home


def test_exam_pending_grades_the_waiting_defense_after_the_exams(
    answered: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_examiner(monkeypatch, make_verdict("pass"))
    use_grader(monkeypatch, make_grade("pass"))

    lines = read_plain(answered, "exam", "--pending")

    assert lines[0].startswith("Receipt: Typed functions and modules")
    assert lines[-4:] == ["", *GRADED]
    assert "defended 1" in squash(run_cli(answered, "status").stdout)


def test_exam_pending_with_only_a_defense_waiting_prints_just_the_defense(
    answered: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_examiner(monkeypatch, make_verdict("pass"))
    assert run_cli(answered, "exam", "1").exit_code == 0
    use_grader(monkeypatch, make_grade("pass"))

    assert read_plain(answered, "exam", "--pending") == GRADED


def test_a_defense_that_cannot_be_graded_yet_says_so_under_its_title(answered: Path) -> None:
    assert read_plain(answered, "exam", "--pending")[-3:] == [
        f"Defense for {TITLE}:",
        f"  Grading pending: {OFFLINE}",
        "    Your answer is saved; receipts exam --pending grades it.",
    ]


def test_quiet_prints_nothing_but_still_grades_the_defense(
    answered: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_examiner(monkeypatch, make_verdict("pass"))
    use_grader(monkeypatch, make_grade("pass"))

    result = run_cli(answered, "exam", "--pending", "--quiet")

    assert (result.exit_code, result.stdout, result.stderr) == (0, "", "")
    assert "defended 1" in squash(run_cli(answered, "status").stdout)


def test_exam_of_one_step_leaves_the_waiting_defense_alone(
    answered: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_examiner(monkeypatch, make_verdict("pass"))
    grading = use_grader(monkeypatch, make_grade("pass"))

    run_cli(answered, "exam", "1")

    assert grading.calls == 0


def test_the_defenses_are_graded_while_the_exam_lock_is_held(
    answered: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    held: list[bool] = []
    use_examiner(monkeypatch, make_verdict("pass"))
    script = use_grader(monkeypatch, make_grade("pass"))

    def probe(*_args: object) -> Agent[GradeContext, Grade]:
        held.append(is_lock_held(answered))
        return make_grader(script)

    monkeypatch.setattr("receipts.examiner.service.build_grader", probe)
    run_cli(answered, "exam", "--pending")

    assert held == [True]


def test_two_defenses_graded_with_no_exam_to_print_are_set_apart_by_a_blank_line(
    two_waiting: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_examiner(monkeypatch, make_verdict("pass"), make_verdict("pass", citations=[MAIN_CITE]))
    assert run_cli(two_waiting, "exam", "--pending").exit_code == 0
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    for step in ("python:1", "fastapi:1"):
        assert run_cli(two_waiting, "defend", step, stdin="It returns the sum.\n\n").exit_code == 0
    use_grader(monkeypatch, make_grade("pass"))

    assert read_plain(two_waiting, "exam", "--pending") == [
        *GRADED,
        "",
        "Defense for First endpoints (FastAPI 1):",
        "  Grade: pass · fake-grader",
        "    You named what it returns.",
    ]
