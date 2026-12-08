"""The examiner's circuit breaker and daily token budget, kept in a small JSON ledger."""

import contextlib
import fcntl
import os
from datetime import date, datetime, timedelta
from pathlib import Path

from pydantic import AwareDatetime, BaseModel, NonNegativeInt, ValidationError

from receipts.settings import Settings

FAILURES_TO_PAUSE = 3
PAUSE = timedelta(minutes=5)

_LEDGER = "examiner.json"
_LOCK = "examiner.lock"


class Ledger(BaseModel, frozen=True):
    """What the ledger file holds."""

    failures: NonNegativeInt = 0  # failed runs in a row
    paused_until: AwareDatetime | None = None
    day: date | None = None  # the local date that `tokens` counts
    tokens: NonNegativeInt = 0


def read_ledger(home: Path) -> Ledger:
    """Read the ledger in `home`; one that is missing, unreadable or damaged reads as empty."""
    try:
        return Ledger.model_validate_json((home / _LEDGER).read_bytes())
    except (OSError, ValidationError):
        return Ledger()


def check_limits(ledger: Ledger, budget: int, now: datetime) -> str | None:
    """Say what holds the examiner back at `now`, or return None."""
    if ledger.paused_until is not None and now < ledger.paused_until:
        return (
            f"examiner paused until {ledger.paused_until.astimezone():%H:%M} "
            f"after {FAILURES_TO_PAUSE} failed calls in a row"
        )
    if ledger.day == now.date() and ledger.tokens >= budget:
        return f"today's token budget of {budget:,} is used up; exams wait until tomorrow"
    return None


def _advance(ledger: Ledger, now: datetime, *, failed: bool, tokens: int) -> Ledger:
    if failed:
        failures = ledger.failures + 1
        return ledger.model_copy(
            update={
                "failures": failures,
                "paused_until": now + PAUSE
                if failures >= FAILURES_TO_PAUSE
                else ledger.paused_until,
            }
        )
    today = now.date()
    return Ledger(day=today, tokens=tokens + (ledger.tokens if ledger.day == today else 0))


def record_run(home: Path, now: datetime, *, failed: bool, tokens: int) -> None:
    """Add one run to the ledger in `home`, under a lock; a failed write is skipped."""
    with contextlib.suppress(OSError):
        home.mkdir(parents=True, exist_ok=True)
        with (home / _LOCK).open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            ledger = _advance(read_ledger(home), now, failed=failed, tokens=tokens)
            path, scratch = home / _LEDGER, home / f"{_LEDGER}.{os.getpid()}.tmp"
            try:
                scratch.write_text(ledger.model_dump_json(), encoding="utf-8")
                scratch.replace(path)
            finally:
                scratch.unlink(missing_ok=True)


def describe_limits(settings: Settings) -> str | None:
    """Say what holds the examiner back now, or return None."""
    return check_limits(
        read_ledger(settings.home), settings.llm_daily_tokens, datetime.now().astimezone()
    )
