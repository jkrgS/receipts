from pathlib import Path

import pytest
from pydantic_ai.exceptions import ModelAPIError

from tests.cli.runner import read_plain, run_cli, squash
from tests.examiner.samples import make_verdict
from tests.service.examining import use_examiner

pytestmark = pytest.mark.usefixtures("fixed_today")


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
