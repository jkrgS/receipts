"""Detectors for what a commit's subject shows."""

import re

from receipts.evidence.detectors.framework import commit_detector

_CONVENTIONAL = re.compile(
    r"^(feat|fix|docs|refactor|test|chore|perf|ci|build|style|revert)(\([\w./-]+\))?!?: .{4,}"
)


@commit_detector(
    "git.conventional_commit", description="a commit subject as type(scope): description"
)
def is_conventional_commit(subject: str) -> bool:
    """Test for a subject in the conventional format, `type(scope): description`."""
    return _CONVENTIONAL.match(subject) is not None
