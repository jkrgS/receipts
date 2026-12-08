import multiprocessing
from pathlib import Path

import pytest

from receipts.examiner.limits import Ledger, read_ledger
from tests.examiner.ledger_worker import record_many
from tests.examiner.limits import NOW

PROCESSES = 2
RUNS = 40


@pytest.mark.parametrize(
    ("failed", "expected"),
    [
        pytest.param(True, Ledger(failures=PROCESSES * RUNS), id="failures"),
        pytest.param(False, Ledger(day=NOW.date(), tokens=PROCESSES * RUNS), id="tokens"),
    ],
)
def test_processes_recording_at_once_lose_no_run(
    tmp_path: Path, failed: bool, expected: Ledger
) -> None:
    context = multiprocessing.get_context("spawn")
    start = context.Barrier(PROCESSES)
    workers = [
        context.Process(target=record_many, args=(tmp_path, start, RUNS), kwargs={"failed": failed})
        for _ in range(PROCESSES)
    ]

    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join(timeout=60)

    assert [worker.exitcode for worker in workers] == [0] * PROCESSES
    ledger = read_ledger(tmp_path)
    assert (ledger.failures, ledger.tokens, ledger.day) == (
        expected.failures,
        expected.tokens,
        expected.day,
    )
