"""Detectors: patterns in the code a commit added; importing this package registers them all."""

from receipts.evidence.detectors import fastapi, python, rest, testing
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
    "detector",
    "fastapi",
    "python",
    "rest",
    "run_file",
    "testing",
]
