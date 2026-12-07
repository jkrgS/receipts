from pathlib import Path

import pytest

from tests.cli.runner import read_plain, run_cli
from tests.examiner.samples import make_verdict
from tests.service.examining import use_examiner

pytestmark = pytest.mark.usefixtures("fixed_today")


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
