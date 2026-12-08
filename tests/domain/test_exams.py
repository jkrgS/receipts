import dataclasses

import pytest

from receipts.domain.exams import (
    CitedLine,
    DefenseView,
    GradeMark,
    GradeView,
    QuestionView,
    VerdictOutcome,
    VerdictView,
    describe_outcome,
)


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


def test_mark_values_are_the_lowercase_member_names() -> None:
    assert [mark.value for mark in GradeMark] == ["pass", "partial", "fail"]


def test_the_defense_views_are_frozen() -> None:
    focus = CitedLine("app/util.py", 2, "return a + b")
    grade = GradeView(GradeMark.PASS, "Right.", (), "fake-grader", None)
    views: list[QuestionView | GradeView | DefenseView] = [
        QuestionView("What does it do?", focus, "fake-examiner", None),
        grade,
        DefenseView("What does it do?", "It adds.", grade),
    ]

    for view in views:
        with pytest.raises(dataclasses.FrozenInstanceError):
            setattr(view, dataclasses.fields(view)[0].name, None)


@pytest.mark.parametrize(
    ("outcome", "text"),
    [
        (VerdictOutcome.PASS, "pass"),
        (VerdictOutcome.NEEDS_WORK, "needs work"),
        (VerdictOutcome.NOT_EVIDENCE, "not evidence"),
    ],
)
def test_an_outcome_reads_with_spaces_instead_of_underscores(
    outcome: VerdictOutcome, text: str
) -> None:
    assert describe_outcome(outcome) == text
