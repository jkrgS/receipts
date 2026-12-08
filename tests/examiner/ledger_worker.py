"""The body of the processes that the concurrency test starts."""

from multiprocessing.synchronize import Barrier
from pathlib import Path

from receipts.examiner.limits import record_run
from tests.examiner.limits import NOW


def record_many(home: Path, start: Barrier, runs: int, *, failed: bool) -> None:
    """Wait for every process to be ready, then record `runs` runs of 1 token each."""
    start.wait()
    for _ in range(runs):
        record_run(home, NOW, failed=failed, tokens=1)
