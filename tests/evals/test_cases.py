"""The evals as tests: each case against the real model; opt in with `pytest -m eval`."""

import os
from pathlib import Path

import pytest

from evals.cases import EvalCase, load_cases
from evals.examiner import CASES_DIR, run_cases
from receipts.settings import Settings

pytestmark = pytest.mark.eval


@pytest.mark.usefixtures("eval_keys")
@pytest.mark.parametrize("case", load_cases(CASES_DIR), ids=lambda case: case.name)
def test_the_examiner_gives_the_outcome_a_careful_one_would(case: EvalCase, tmp_path: Path) -> None:
    settings = Settings.from_env({**os.environ, "RECEIPTS_HOME": str(tmp_path)})

    (result,) = run_cases([case], settings)

    assert result.outcome == case.expected
