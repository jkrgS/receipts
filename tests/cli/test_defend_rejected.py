import dataclasses
from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import Receipt
from receipts.service.session import Session
from tests.cli.runner import plain_lines, run_cli
from tests.examiner.samples import Mark, make_question
from tests.service.defending import change_during_grading, use_questioner

pytestmark = pytest.mark.usefixtures("fixed_today")


def reject(receipt: Receipt) -> Receipt:
    """Return the receipt as an exam that found no evidence leaves it."""
    return dataclasses.replace(receipt, proof=Proof.REJECTED, exam_note="Not evidence.")


@pytest.mark.parametrize("outcome", ["pass", "partial"])
def test_an_answer_graded_after_an_exam_rejected_the_receipt_says_it_is_still_rejected(
    waiting: tuple[Path, str],
    session: Session,
    stored_maya: Profile,
    monkeypatch: pytest.MonkeyPatch,
    outcome: Mark,
) -> None:
    home, _ = waiting
    use_questioner(monkeypatch, make_question())
    change_during_grading(monkeypatch, session, stored_maya, reject, outcome)

    result = run_cli(home, "defend", "1", stdin="It returns the sum.\n\n")

    assert (result.exit_code, result.stderr) == (0, "")
    assert plain_lines(result.stdout)[-3:] == [
        f"Grade: {outcome} · fake-grader",
        "  You named what it returns.",
        "Still rejected: an exam rejected Typed functions and modules meanwhile. "
        "Commit code that shows the skill, then run receipts verify.",
    ]
