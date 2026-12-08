"""Helpers the limits tests share: a fixed clock and a ledger written into a home."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from receipts.examiner.limits import Ledger

NOW = datetime(2026, 12, 8, 14, 30, tzinfo=timezone(timedelta(hours=2)))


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
