from collections.abc import Callable
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest

from receipts.examiner.limits import (
    FAILURES_TO_PAUSE,
    PAUSE,
    Ledger,
    check_limits,
    describe_limits,
    read_ledger,
)
from tests.examiner.fakes import make_settings
from tests.examiner.limits import (
    FAR_PAUSES,
    NOW,
    budget_text,
    far_pause,
    paused_text,
    write_ledger,
)

BUDGET = 1000


def test_the_breaker_pauses_after_three_failures_for_five_minutes() -> None:
    assert (3, timedelta(minutes=5)) == (FAILURES_TO_PAUSE, PAUSE)


def test_an_empty_ledger_holds_nothing_back() -> None:
    assert check_limits(Ledger(), BUDGET, NOW) is None


def test_a_pause_holds_until_the_second_it_ends() -> None:
    ledger = Ledger(failures=3, paused_until=NOW + timedelta(seconds=1))

    assert check_limits(ledger, BUDGET, NOW) == paused_text(NOW + timedelta(seconds=1))
    assert check_limits(Ledger(failures=3, paused_until=NOW), BUDGET, NOW) is None


@pytest.mark.parametrize(
    ("until", "shown"),
    [
        pytest.param(datetime(2026, 12, 8, 12, 35, tzinfo=UTC), "12:35", id="in-utc"),
        pytest.param(
            datetime(2026, 12, 8, 14, 35, tzinfo=timezone(timedelta(hours=2))),
            "12:35",
            id="in-another-zone",
        ),
    ],
)
def test_the_paused_text_shows_the_local_time(
    set_timezone: Callable[[str], None], until: datetime, shown: str
) -> None:
    set_timezone("UTC")
    now = datetime(2026, 12, 8, 12, 30, tzinfo=UTC)

    text = check_limits(Ledger(failures=3, paused_until=until), BUDGET, now)

    assert text == f"examiner paused until {shown} after 3 failed calls in a row"


def test_a_pause_holds_for_at_most_the_pause_after_now() -> None:
    limit = NOW + PAUSE

    assert check_limits(Ledger(failures=3, paused_until=limit), BUDGET, NOW) is not None
    assert (
        check_limits(Ledger(failures=3, paused_until=limit + timedelta(seconds=1)), BUDGET, NOW)
        is None
    )


@pytest.mark.parametrize("kind", FAR_PAUSES)
def test_a_pause_too_far_ahead_reads_as_no_pause_east_of_utc(
    set_timezone: Callable[[str], None], kind: str
) -> None:
    set_timezone("Asia/Tokyo")
    ledger = Ledger(failures=3, paused_until=far_pause(kind, NOW))

    assert check_limits(ledger, BUDGET, NOW) is None


def test_a_pause_too_far_ahead_does_not_hide_a_used_up_budget() -> None:
    ledger = Ledger(
        failures=3, paused_until=far_pause("a-year-ahead", NOW), day=NOW.date(), tokens=BUDGET
    )

    assert check_limits(ledger, BUDGET, NOW) == budget_text(BUDGET)


def test_a_budget_holds_from_the_token_it_is_reached_at() -> None:
    today = NOW.date()

    assert check_limits(Ledger(day=today, tokens=BUDGET - 1), BUDGET, NOW) is None
    assert check_limits(Ledger(day=today, tokens=BUDGET), BUDGET, NOW) == budget_text(BUDGET)
    assert check_limits(Ledger(day=today, tokens=BUDGET + 1), BUDGET, NOW) == budget_text(BUDGET)


def test_yesterdays_tokens_do_not_count() -> None:
    ledger = Ledger(day=NOW.date() - timedelta(days=1), tokens=BUDGET * 2)

    assert check_limits(ledger, BUDGET, NOW) is None


def test_the_budget_text_groups_thousands() -> None:
    assert check_limits(Ledger(day=NOW.date(), tokens=300_000), 300_000, NOW) == (
        "today's token budget of 300,000 is used up; exams wait until tomorrow"
    )


def test_a_pause_is_named_before_a_used_up_budget() -> None:
    until = NOW + timedelta(minutes=1)
    ledger = Ledger(failures=3, paused_until=until, day=NOW.date(), tokens=BUDGET)

    assert check_limits(ledger, BUDGET, NOW) == paused_text(until)


def test_a_missing_ledger_reads_as_empty(tmp_path: Path) -> None:
    assert read_ledger(tmp_path) == Ledger()
    assert read_ledger(tmp_path / "nowhere") == Ledger()


@pytest.mark.parametrize(
    "content",
    [
        "",
        "not json",
        "[]",
        '{"failures": -1}',
        '{"failures": "many"}',
        '{"tokens": -5}',
        '{"paused_until": "2026-12-08T14:30:00"}',
        '{"day": "yesterday"}',
    ],
)
def test_a_malformed_ledger_reads_as_empty(tmp_path: Path, content: str) -> None:
    (tmp_path / "examiner.json").write_text(content, encoding="utf-8")

    assert read_ledger(tmp_path) == Ledger()


def test_a_ledger_of_bytes_that_are_not_text_reads_as_empty(tmp_path: Path) -> None:
    (tmp_path / "examiner.json").write_bytes(b"\xff\xfe\x00{")

    assert read_ledger(tmp_path) == Ledger()


def test_an_unreadable_ledger_reads_as_empty(tmp_path: Path) -> None:
    (tmp_path / "examiner.json").mkdir()

    assert read_ledger(tmp_path) == Ledger()


def test_a_ledger_round_trips_through_its_file(tmp_path: Path) -> None:
    write_ledger(tmp_path, failures=2, paused_until=NOW, day=NOW.date(), tokens=7)

    assert read_ledger(tmp_path) == Ledger(failures=2, paused_until=NOW, day=NOW.date(), tokens=7)


def test_describe_limits_gives_the_pause_the_budget_or_none(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, RECEIPTS_LLM_DAILY_TOKENS="500")
    now = datetime.now().astimezone()
    assert describe_limits(settings) is None

    write_ledger(tmp_path, day=now.date(), tokens=499)
    assert describe_limits(settings) is None

    write_ledger(tmp_path, day=now.date(), tokens=500)
    assert describe_limits(settings) == budget_text(500)

    until = now + timedelta(minutes=5)
    write_ledger(tmp_path, failures=3, paused_until=until, day=now.date(), tokens=500)
    assert describe_limits(settings) == paused_text(until)
