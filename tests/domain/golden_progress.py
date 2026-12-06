"""The golden receipts of the planning spec §6, on Maya's golden path (§5)."""

from receipts.domain.progress import Proof
from tests.domain.progresses import make_receipt

MAYA_RECEIPTS = {
    "python:1:typed-functions": make_receipt(Proof.EVIDENCED),
    "fastapi:1:first-endpoints": make_receipt(Proof.EXAMINED),
    "rest-api:1:resource-routes": make_receipt(
        Proof.REJECTED, note="The routes only use GET and POST."
    ),
    "automation-testing:1:first-tests": make_receipt(
        Proof.CLAIMED, skipped_reason="I write pytest tests at work."
    ),
    "postgresql:1:connect": make_receipt(Proof.CLAIMED),
    "python:2:data-and-errors": make_receipt(Proof.EVIDENCED, exam_pending=True),
}
