import pytest
from pydantic import ValidationError

from receipts.examiner.schema import Citation, ExamRecord, Verdict
from tests.examiner.samples import make_citation, make_verdict


def test_an_exam_record_survives_a_round_trip_through_json() -> None:
    record = ExamRecord(
        verdict=make_verdict("needs_work", level=2),
        model="claude-sonnet-5-5",
        failed_models=("claude-haiku-5-5",),
    )

    assert ExamRecord.model_validate_json(record.model_dump_json()) == record


def test_an_exam_record_without_failed_models_reads_back_with_none() -> None:
    record = ExamRecord(verdict=make_verdict(), model="m")

    assert ExamRecord.model_validate_json(record.model_dump_json()).failed_models == ()


def test_an_exam_record_is_frozen() -> None:
    record = ExamRecord(verdict=make_verdict(), model="m")

    with pytest.raises(ValidationError):
        record.model = "other"  # type: ignore[misc]  # frozen: the assignment is what is tested


@pytest.mark.parametrize(
    "update",
    [
        {"outcome": "great"},
        {"demonstrated_level": 6},
        {"demonstrated_level": -1},
        {"reasoning": "x" * 601},
        {"citations": []},
        {"citations": [make_citation().model_dump()] * 6},
        {"gaps": ["a", "b", "c", "d"]},
        {"strengths": ["a", "b", "c", "d"]},
        {"next_micro_task": "x" * 241},
    ],
)
def test_a_verdict_outside_its_bounds_is_rejected(update: dict[str, object]) -> None:
    data = {**make_verdict().model_dump(), **update}

    with pytest.raises(ValidationError):
        Verdict.model_validate(data)


@pytest.mark.parametrize("update", [{"line": 0}, {"quote": "ab"}, {"quote": "x" * 161}])
def test_a_citation_outside_its_bounds_is_rejected(update: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        Citation.model_validate({**make_citation().model_dump(), **update})
