"""Detectors: patterns in the code a commit added; importing this package registers them all."""

from receipts.evidence.detectors import (
    databases,
    fastapi,
    infra,
    notes,
    python,
    rest,
    services,
    sql,
    testing,
)
from receipts.evidence.detectors.framework import (
    REGISTRY,
    Detector,
    FileContext,
    Finder,
    Match,
    detector,
)
from receipts.evidence.detectors.run import build_context, run_file

__all__ = [
    "REGISTRY",
    "Detector",
    "FileContext",
    "Finder",
    "Match",
    "build_context",
    "databases",
    "detector",
    "fastapi",
    "infra",
    "notes",
    "python",
    "rest",
    "run_file",
    "services",
    "sql",
    "testing",
]
