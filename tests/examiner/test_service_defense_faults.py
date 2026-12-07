from pathlib import Path

import pytest

from receipts.examiner.service import ask, grade
from tests.examiner.fakes import make_settings
from tests.examiner.samples import make_context, make_grade_context

_PRIMARY = "claude-sonnet-5-5 (simulated)"
_SECONDARY = "claude-haiku-5-5 (simulated)"
_NO_FALLBACK = {"RECEIPTS_FALLBACK_MODEL": ""}
_UNMATCHED = "the examiner's answers did not match your code after 3 tries"


@pytest.fixture(autouse=True)
def _no_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


# For each fault, the failure text with the fallback model and without it.
_FAULTS = {
    "api_error": (
        f"both models failed: {_PRIMARY}: provider error (ModelAPIError); "
        f"{_SECONDARY}: provider error (ModelAPIError)",
        "provider error (ModelAPIError)",
    ),
    "timeout": (
        f"both models failed: {_PRIMARY}: timed out after 0.2 s; "
        f"{_SECONDARY}: timed out after 0.2 s",
        "timed out after 0.2 s",
    ),
    "ungrounded": (_UNMATCHED, _UNMATCHED),
    "invalid": (_UNMATCHED, _UNMATCHED),
    "refusal": (
        f"both models failed: {_PRIMARY}: its answer was rejected (refused, empty or cut off); "
        f"{_SECONDARY}: its answer was rejected (refused, empty or cut off)",
        "the model declined to review this code",
    ),
}


@pytest.mark.parametrize("fault", _FAULTS)
@pytest.mark.parametrize("fallback", [True, False], ids=["fallback", "no fallback"])
def test_each_fault_gives_the_same_text_for_asking_and_grading(
    fault: str, tmp_path: Path, *, fallback: bool
) -> None:
    with_fallback, without_fallback = _FAULTS[fault]
    settings = make_settings(
        tmp_path,
        RECEIPTS_LLM_FAULT=fault,
        RECEIPTS_LLM_TIMEOUT="0.2",
        **({} if fallback else _NO_FALLBACK),
    )
    expected = with_fallback if fallback else without_fallback

    assert ask(make_context(), settings).failure == expected
    assert grade(make_grade_context(), settings).failure == expected
