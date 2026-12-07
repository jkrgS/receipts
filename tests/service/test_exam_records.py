import dataclasses
from itertools import count

import pytest

from receipts.domain.exams import CitedLine, ExamView, VerdictOutcome
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus, Receipt
from receipts.examiner.schema import ExamOutcome, ExamRecord
from receipts.service.exam_records import (
    find_last_micro_task,
    read_record,
    view_outcome,
    view_record,
)
from receipts.service.planning import refresh_path
from receipts.service.session import Session
from tests.examiner.samples import make_verdict

PYTHON_1 = "python:1:typed-functions"
FASTAPI_1 = "fastapi:1:first-endpoints"


def make_record(task: str = "Annotate the next function.") -> ExamRecord:
    verdict = make_verdict("needs_work", level=1).model_copy(update={"next_micro_task": task})
    return ExamRecord(verdict=verdict, model="fake-examiner", failed_models=("primary",))


def save_judged(
    session: Session, profile: Profile, key: str, task: str, *, skipped: str | None = None
) -> Receipt:
    """Save an evidenced receipt of `key` that holds a verdict with the given micro-task."""
    step = next(step for step in refresh_path(session, profile).path.steps if step.key == key)
    receipt = Receipt(
        None,
        profile.id,
        key,
        step.template.skill_id,
        step.template.level,
        Proof.EVIDENCED,
        None,
        None,
        ExamStatus.DONE,
        None,
        skipped,
        verdict_json=make_record(task).model_dump_json(),
    )
    return session.store.receipts.save(receipt, ())


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Replace the store's clock with a list of stamps to use, each used once, in order."""
    stamps: list[str] = []
    ticks = count()
    monkeypatch.setattr(
        "receipts.store.receipts.now", lambda: stamps[min(next(ticks), len(stamps) - 1)]
    )
    return stamps


def test_a_receipt_with_no_verdict_has_no_record() -> None:
    receipt = Receipt(
        None, 1, "a:1:x", 7, 1, Proof.EVIDENCED, None, None, ExamStatus.NONE, None, None
    )

    assert read_record(receipt) is None


def test_a_record_survives_the_round_trip_through_verdict_json() -> None:
    record = make_record()
    receipt = Receipt(
        None,
        1,
        "a:1:x",
        7,
        1,
        Proof.EVIDENCED,
        None,
        None,
        ExamStatus.DONE,
        None,
        None,
        verdict_json=record.model_dump_json(),
    )

    assert read_record(receipt) == record


def test_view_record_copies_every_field_of_the_verdict() -> None:
    record = make_record("Add a docstring.")

    view = view_record(record)

    assert view.outcome is VerdictOutcome.NEEDS_WORK
    assert (view.level, view.reasoning) == (1, record.verdict.reasoning)
    assert view.citations == (CitedLine("app/util.py", 1, "def add"),)
    assert (view.strengths, view.gaps) == (("Full annotations",), ())
    assert (view.micro_task, view.model, view.failed_models) == (
        "Add a docstring.",
        "fake-examiner",
        ("primary",),
    )


def test_view_outcome_of_a_verdict_holds_the_model_and_the_models_that_failed() -> None:
    outcome = ExamOutcome(make_verdict("pass"), "fallback-model", None, ("primary",))

    view = view_outcome(outcome)

    assert view.failure is None
    assert view.verdict is not None
    assert view.verdict.outcome is VerdictOutcome.PASS
    assert (view.verdict.model, view.verdict.failed_models) == ("fallback-model", ("primary",))


def test_view_outcome_of_a_failure_holds_its_text() -> None:
    view = view_outcome(ExamOutcome(None, None, "timed out after 3 s"))

    assert view == ExamView(None, "timed out after 3 s")


@pytest.mark.usefixtures("clock")
def test_no_step_with_a_verdict_means_no_micro_task(session: Session, stored_maya: Profile) -> None:
    view = refresh_path(session, stored_maya)

    assert find_last_micro_task(session, stored_maya, view) is None


def test_the_micro_task_comes_from_the_verdict_saved_last(
    session: Session, stored_maya: Profile, clock: list[str]
) -> None:
    clock.extend(["2026-12-07T09:00:05+00:00", "2026-12-07T09:00:00+00:00"])
    save_judged(session, stored_maya, PYTHON_1, "First.")
    save_judged(session, stored_maya, FASTAPI_1, "Second.")
    view = refresh_path(session, stored_maya)

    step, task = find_last_micro_task(session, stored_maya, view) or (None, None)

    assert (step.key if step else None, task) == (PYTHON_1, "First.")


def test_two_verdicts_saved_in_the_same_second_go_by_the_larger_id(
    session: Session, stored_maya: Profile, clock: list[str]
) -> None:
    clock.append("2026-12-07T09:00:00+00:00")
    save_judged(session, stored_maya, FASTAPI_1, "Second.")
    save_judged(session, stored_maya, PYTHON_1, "First.")
    view = refresh_path(session, stored_maya)

    step, task = find_last_micro_task(session, stored_maya, view) or (None, None)

    assert (step.key if step else None, task) == (PYTHON_1, "First.")


def test_a_skipped_step_gives_no_micro_task(
    session: Session, stored_maya: Profile, clock: list[str]
) -> None:
    clock.extend(["2026-12-07T09:00:00+00:00", "2026-12-07T09:00:09+00:00"])
    save_judged(session, stored_maya, PYTHON_1, "Kept.")
    save_judged(session, stored_maya, FASTAPI_1, "Skipped.", skipped="I know it.")
    view = refresh_path(session, stored_maya)

    step, task = find_last_micro_task(session, stored_maya, view) or (None, None)

    assert (step.key if step else None, task) == (PYTHON_1, "Kept.")


def test_a_receipt_of_a_step_outside_the_path_is_not_read(
    session: Session, stored_maya: Profile, clock: list[str]
) -> None:
    clock.append("2026-12-07T09:00:00+00:00")
    save_judged(session, stored_maya, PYTHON_1, "Kept.")
    view = refresh_path(session, stored_maya)
    narrow = dataclasses.replace(
        view, path=dataclasses.replace(view.path, steps=view.path.steps[1:])
    )

    assert find_last_micro_task(session, stored_maya, narrow) is None
