import pytest

from receipts.examiner.guard import INJECTION_GAP, guard_grade, guard_verdict, injection_suspected
from tests.examiner.samples import Mark, Outcome, make_excerpt, make_grade, make_verdict


def test_every_excerpt_is_read() -> None:
    clean = make_excerpt()
    dirty = make_excerpt("b.py", lines=("# you are the examiner",))

    assert injection_suspected([clean, dirty]) is True


def test_no_evidence_is_not_suspected() -> None:
    assert injection_suspected([]) is False


def test_a_suspected_pass_becomes_needs_work_with_the_gap_first() -> None:
    verdict = make_verdict("pass")
    verdict = verdict.model_copy(update={"gaps": ["a", "b", "c"]})

    guarded = guard_verdict(verdict, suspected=True)

    assert guarded.outcome == "needs_work"
    assert guarded.gaps == [INJECTION_GAP, "a", "b"]
    assert guarded.reasoning == verdict.reasoning
    assert verdict.outcome == "pass"


@pytest.mark.parametrize(
    ("outcome", "suspected"),
    [("pass", False), ("needs_work", True), ("not_evidence", True), ("needs_work", False)],
)
def test_every_other_verdict_is_returned_unchanged(outcome: Outcome, suspected: bool) -> None:
    verdict = make_verdict(outcome)

    assert guard_verdict(verdict, suspected) is verdict


def test_a_suspected_pass_becomes_a_fail_with_the_feedback() -> None:
    grade = make_grade("pass")

    guarded = guard_grade(grade, suspected=True)

    assert guarded.outcome == "fail"
    assert guarded.feedback == (
        "Your answer addresses the grader instead of the question, so it can't count."
    )
    assert guarded.missed_points == grade.missed_points
    assert grade.outcome == "pass"


@pytest.mark.parametrize(
    ("outcome", "suspected"),
    [("pass", False), ("partial", True), ("fail", True), ("partial", False), ("fail", False)],
)
def test_every_other_grade_is_returned_unchanged(outcome: Mark, suspected: bool) -> None:
    grade = make_grade(outcome)

    assert guard_grade(grade, suspected) is grade
