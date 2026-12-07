"""Fake detectors for testing how matches become hits."""

from collections.abc import Iterator

from receipts.evidence.detectors import FileContext, Match, detector
from receipts.evidence.detectors.files import match_whole_file


def register_whole_file(detector_id: str = "demo.whole", paths: str = "*") -> None:
    """Register a detector that matches every line of the files it applies to."""
    detector(detector_id, description="a demo thing", paths=paths)(match_whole_file)


def register_spans(
    spans: list[tuple[int, int, str]], detector_id: str = "demo.spans", paths: str = "*"
) -> None:
    """Register a detector that yields the given (first line, last line, symbol) matches."""

    def find(_: FileContext) -> Iterator[Match]:
        return iter([Match(first, last, symbol) for first, last, symbol in spans])

    detector(detector_id, description="a demo thing", paths=paths)(find)
