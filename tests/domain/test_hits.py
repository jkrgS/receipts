import dataclasses
from datetime import UTC, datetime

import pytest

from receipts.domain.hits import Hit, StoredHit

HIT = Hit(
    "python.dataclass",
    "a" * 40,
    datetime(2026, 12, 7, tzinfo=UTC),
    "app/models.py",
    3,
    5,
    "Item",
    "@dataclass\nclass Item:\n    name: str",
    (3, 4, 5),
)


def test_a_stored_hit_is_a_hit_with_its_row_and_repository() -> None:
    stored = StoredHit(**dataclasses.asdict(HIT), id=7, repo_id=2)

    assert isinstance(stored, Hit)
    assert (stored.id, stored.repo_id) == (7, 2)
    assert stored.excerpt == HIT.excerpt


def test_a_hit_is_frozen() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        HIT.symbol = "Other"  # type: ignore[misc]  # the assignment is what the test rejects
