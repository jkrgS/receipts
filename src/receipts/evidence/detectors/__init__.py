"""Detectors: patterns in the code a commit added; importing this package registers them all."""

from receipts.evidence.detectors import (
    ai,
    commits,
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
    COMMIT_REGISTRY,
    REGISTRY,
    CommitDetector,
    Detector,
    FileContext,
    Finder,
    Match,
    commit_detector,
    detector,
)
from receipts.evidence.detectors.run import build_context, run_commit, run_file

__all__ = [
    "COMMIT_REGISTRY",
    "REGISTRY",
    "CommitDetector",
    "Detector",
    "FileContext",
    "Finder",
    "Match",
    "ai",
    "build_context",
    "commit_detector",
    "commits",
    "databases",
    "detector",
    "fastapi",
    "infra",
    "notes",
    "python",
    "rest",
    "run_commit",
    "run_file",
    "services",
    "sql",
    "testing",
]
