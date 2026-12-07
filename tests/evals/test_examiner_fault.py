from pathlib import Path

import pytest

from evals.cases import load_cases
from evals.examiner import CASES_DIR, run_cases
from tests.examiner.fakes import make_settings

CASES = load_cases(CASES_DIR)[:2]


@pytest.mark.parametrize(
    ("fault", "failure"),
    [
        pytest.param("api_error", "provider error (ModelAPIError)", id="api-error"),
        pytest.param("refusal", "the model declined to review this code", id="refusal"),
        pytest.param(
            "ungrounded",
            "the examiner's answers did not match your code after 3 tries",
            id="ungrounded",
        ),
    ],
)
def test_the_default_agent_honours_a_fault(tmp_path: Path, fault: str, failure: str) -> None:
    settings = make_settings(tmp_path, RECEIPTS_LLM_FAULT=fault, RECEIPTS_FALLBACK_MODEL="")

    results = run_cases(CASES, settings)

    assert [result.outcome for result in results] == [f"failed: {failure}"] * len(CASES)
    assert not any(result.right for result in results)


def test_the_default_agent_falls_back_under_a_fault(tmp_path: Path) -> None:
    results = run_cases(CASES[:1], make_settings(tmp_path, RECEIPTS_LLM_FAULT="api_error"))

    assert results[0].outcome == (
        "failed: both models failed: "
        "claude-sonnet-5-5 (simulated): provider error (ModelAPIError); "
        "claude-haiku-5-5 (simulated): provider error (ModelAPIError)"
    )
