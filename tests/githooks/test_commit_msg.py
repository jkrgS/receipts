import re
from pathlib import Path

import pytest

from scripts.githooks.commit_msg import SCOPES, TYPES, clean

CONVENTIONS = Path(__file__).parents[2] / "docs" / "conventions.md"


def _read_listed(label: str) -> frozenset[str]:
    """The backticked words of one bullet of docs/conventions.md."""
    bullet = re.search(
        rf"^\s*- {label}:(.*?)(?=^\s*- |\Z)", CONVENTIONS.read_text(encoding="utf-8"), re.M | re.S
    )
    assert bullet
    return frozenset(re.findall(r"`([^`]+)`", bullet.group(1)))


def test_types_and_scopes_match_the_conventions() -> None:
    assert _read_listed("Types") == TYPES
    assert _read_listed("Scopes") == SCOPES
    assert {"feat", "fix"} <= TYPES
    assert {"cli", "githooks"} <= SCOPES


@pytest.mark.parametrize(
    ("raw", "cleaned"),
    [
        pytest.param("feat: x\n", "feat: x", id="trailing-newline"),
        pytest.param("feat: x\n\n# a comment\nbody\n", "feat: x\n\nbody", id="comment-line"),
        pytest.param("# only a comment\n", "", id="only-comment"),
        pytest.param("\n\n", "", id="blank-lines"),
        pytest.param(
            "feat: x\n\n# ------------------------ >8 ------------------------\ndiff --git a b\n",
            "feat: x",
            id="scissors-with-diff",
        ),
        pytest.param(
            "# ------------------------ >8 ------------------------\nfeat: x\n",
            "",
            id="scissors-first",
        ),
        pytest.param("feat: x\n\nFixes #12\n", "feat: x\n\nFixes #12", id="hash-in-text"),
    ],
)
def test_clean_drops_comments_and_everything_after_the_scissors(raw: str, cleaned: str) -> None:
    assert clean(raw) == cleaned
