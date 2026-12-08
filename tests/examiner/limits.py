"""Helpers the limits tests share: a fixed clock, a ledger written into a home, a fake key."""

import time
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest
from pydantic_ai.exceptions import ModelAPIError

from receipts.examiner.limits import Ledger

NOW = datetime(2026, 12, 8, 14, 30, tzinfo=timezone(timedelta(hours=2)))
FAKE_KEY = "sk-ant-" + "x" * 24
DOWN = ModelAPIError("m", "down")
FAR_PAUSES = ("a-year-ahead", "the-year-9999")


@pytest.fixture
def key(monkeypatch: pytest.MonkeyPatch) -> None:
    """Set a fake key, so the examiner is online and the fakes can answer."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)


@pytest.fixture
def set_timezone() -> Iterator[Callable[[str], None]]:
    """Return a function that moves the process's time zone, and put it back afterwards."""
    with pytest.MonkeyPatch.context() as patch:

        def apply(name: str) -> None:
            patch.setenv("TZ", name)
            time.tzset()

        yield apply
    time.tzset()


def far_pause(kind: str, now: datetime) -> datetime:
    """Return a time too far ahead for a pause: a year after `now`, or near the year 9999."""
    return (
        datetime(9999, 12, 31, 23, 59, tzinfo=UTC)
        if kind == "the-year-9999"
        else now + timedelta(days=365)
    )


def write_ledger(home: Path, **fields: object) -> None:
    """Write a ledger with `fields` as the examiner's ledger file in `home`."""
    home.mkdir(parents=True, exist_ok=True)
    (home / "examiner.json").write_text(
        Ledger.model_validate(fields).model_dump_json(), encoding="utf-8"
    )


def paused_text(until: datetime) -> str:
    """The text a pause until `until` shows, with `until` in the machine's time zone."""
    return f"examiner paused until {until.astimezone():%H:%M} after 3 failed calls in a row"


def budget_text(budget: int) -> str:
    """The text a used-up budget of `budget` tokens shows."""
    return f"today's token budget of {budget:,} is used up; exams wait until tomorrow"
