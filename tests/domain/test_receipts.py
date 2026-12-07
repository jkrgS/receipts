from receipts.domain.progress import Proof, ReceiptView
from receipts.domain.receipts import ExamStatus, Receipt, view_receipts


def make_receipt(
    step_key: str,
    proof: Proof = Proof.EVIDENCED,
    exam_status: ExamStatus = ExamStatus.NONE,
    *,
    note: str | None = None,
    skipped_reason: str | None = None,
) -> Receipt:
    """Build a receipt of profile 1 with only the fields a view reads."""
    return Receipt(None, 1, step_key, 7, 1, proof, None, None, exam_status, note, skipped_reason)


def test_exam_status_values_are_the_lowercase_member_names() -> None:
    assert [status.value for status in ExamStatus] == ["none", "pending", "done"]


def test_a_receipt_has_no_verdict_defense_or_times_by_default() -> None:
    receipt = make_receipt("python:1:typed-functions")

    assert (receipt.verdict_json, receipt.defense_json) == (None, None)
    assert (receipt.created_at, receipt.updated_at) == (None, None)


def test_view_receipts_keeps_each_key_with_the_fields_progress_reads() -> None:
    receipts = {
        "a:1:x": make_receipt("a:1:x", Proof.CLAIMED, skipped_reason="Done at work."),
        "b:1:y": make_receipt("b:1:y", Proof.REJECTED, ExamStatus.DONE, note="Only GET routes."),
    }

    assert view_receipts(receipts) == {
        "a:1:x": ReceiptView(Proof.CLAIMED, False, "Done at work.", None),
        "b:1:y": ReceiptView(Proof.REJECTED, False, None, "Only GET routes."),
    }


def test_a_receipt_is_exam_pending_only_while_its_exam_status_is_pending() -> None:
    receipts = {
        status.value: make_receipt(status.value, exam_status=status) for status in ExamStatus
    }

    views = view_receipts(receipts)

    assert {key: view.exam_pending for key, view in views.items()} == {
        "none": False,
        "pending": True,
        "done": False,
    }


def test_view_receipts_of_nothing_is_empty() -> None:
    assert view_receipts({}) == {}
