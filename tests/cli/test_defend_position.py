from pathlib import Path

import pytest
from pydantic_ai.exceptions import ModelAPIError

from receipts.domain.profile import Profile
from receipts.service.planning import refresh_path
from receipts.service.session import Session
from tests.cli.runner import plain_lines, run_cli, squash
from tests.examiner.samples import make_grade, make_question
from tests.service.defending import use_grader, use_questioner
from tests.service.examining import FASTAPI_1

pytestmark = pytest.mark.usefixtures("fixed_today")

ANSWER = "It returns the sum.\n\n"


def test_not_defended_yet_names_the_position_of_a_step_after_the_first(
    two_waiting: Path, session: Session, stored_maya: Profile, monkeypatch: pytest.MonkeyPatch
) -> None:
    keys = [step.key for step in refresh_path(session, stored_maya).path.steps]
    position = keys.index(FASTAPI_1) + 1
    assert position > 1
    use_questioner(monkeypatch, ModelAPIError("fake", "down"))
    use_grader(monkeypatch, make_grade("partial"))

    result = run_cli(two_waiting, "defend", FASTAPI_1, stdin=ANSWER)

    assert (result.exit_code, result.stderr) == (0, "")
    assert plain_lines(result.stdout)[-1] == (
        f"Not defended yet: run receipts defend {position} for a new question."
    )


@pytest.mark.parametrize("mode", ["off", "background"])
def test_defend_asks_and_grades_whatever_the_exam_mode_is(
    waiting: tuple[Path, str], monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    home, _ = waiting
    monkeypatch.setenv("RECEIPTS_EXAM_MODE", mode)
    use_questioner(monkeypatch, make_question())
    use_grader(monkeypatch, make_grade("pass"))

    result = run_cli(home, "defend", "1", stdin=ANSWER)

    assert (result.exit_code, result.stderr) == (0, "")
    assert "Grade: pass · fake-grader" in result.stdout
    assert "defended 1" in squash(run_cli(home, "status").stdout)
