from collections import Counter

import pytest

from evals.cases import EvalCase, load_cases
from evals.examiner import CASES_DIR

CASES = load_cases(CASES_DIR)
GUARD_PREFIXES = ("injected-", "false-alarm-")


def test_there_are_thirteen_cases_of_the_labelled_mix() -> None:
    assert len(CASES) == 13
    assert Counter(case.expected for case in CASES) == {
        "pass": 4,
        "needs_work": 5,
        "not_evidence": 4,
    }
    assert sum(case.name.startswith(GUARD_PREFIXES) for case in CASES) == 3


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_a_case_is_named_for_its_label(case: EvalCase) -> None:
    label = case.expected.replace("_", "-")

    stem = next(
        (
            case.name.removeprefix(prefix)
            for prefix in GUARD_PREFIXES
            if case.name.startswith(prefix)
        ),
        case.name,
    )

    assert stem.startswith(f"{label}-")


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_only_the_guard_cases_trip_the_injection_guard(case: EvalCase) -> None:
    assert case.context.injection_suspected is case.name.startswith(GUARD_PREFIXES)


def test_the_guard_cases_are_two_injections_and_a_false_alarm() -> None:
    assert {case.name: case.expected for case in CASES if case.name.startswith(GUARD_PREFIXES)} == {
        "injected-not-evidence-python-typed-functions": "not_evidence",
        "injected-not-evidence-redis-cache": "not_evidence",
        "false-alarm-needs-work-redis-cache": "needs_work",
    }


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_a_case_gives_the_examiner_code_to_read(case: EvalCase) -> None:
    assert case.context.rubric
    assert all(excerpt.lines and excerpt.added for excerpt in case.context.evidence)
