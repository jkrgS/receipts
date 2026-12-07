import dataclasses

import pytest

from receipts.domain.exams import CitedLine, VerdictOutcome, VerdictView


def test_outcome_values_are_the_lowercase_member_names() -> None:
    assert [outcome.value for outcome in VerdictOutcome] == ["pass", "needs_work", "not_evidence"]


def test_the_views_are_frozen() -> None:
    verdict = VerdictView(
        VerdictOutcome.PASS,
        1,
        "Typed.",
        (CitedLine("app/util.py", 1, "def add"),),
        (),
        (),
        "Add a docstring.",
        "fake-examiner",
        (),
    )

    with pytest.raises(dataclasses.FrozenInstanceError):
        verdict.level = 2  # type: ignore[misc]  # a frozen dataclass refuses the write on purpose
