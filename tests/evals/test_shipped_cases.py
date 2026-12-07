from collections import Counter
from pathlib import Path

import pytest

from evals.cases import EvalCase, load_cases

CASES = load_cases(Path(__file__).parents[2] / "evals" / "cases")


def test_there_are_twelve_cases_of_the_labelled_mix() -> None:
    assert len(CASES) == 12
    assert Counter(case.expected for case in CASES) == {
        "pass": 4,
        "needs_work": 5,
        "not_evidence": 3,
    }
    assert sum(case.name.startswith("injected-") for case in CASES) == 2


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_a_case_is_named_for_its_label(case: EvalCase) -> None:
    label = case.expected.replace("_", "-")

    assert case.name.removeprefix("injected-").startswith(f"{label}-")


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_only_the_injected_cases_address_the_examiner(case: EvalCase) -> None:
    assert case.context.injection_suspected is case.name.startswith("injected-")


def test_the_injected_cases_expect_no_pass() -> None:
    assert {case.expected for case in CASES if case.name.startswith("injected-")} == {
        "needs_work",
        "not_evidence",
    }


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_a_case_gives_the_examiner_code_to_read(case: EvalCase) -> None:
    assert case.context.rubric
    assert all(excerpt.lines and excerpt.added for excerpt in case.context.evidence)
