from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from receipts.examiner.limits import read_ledger
from receipts.examiner.service import ask, examine, grade, run_agent
from tests.examiner.fakes import (
    GOOD,
    Script,
    make_agent,
    make_grader,
    make_questioner,
    make_settings,
)
from tests.examiner.limits import (
    DOWN,
    FAR_PAUSES,
    budget_text,
    far_pause,
    paused_text,
    write_ledger,
)
from tests.examiner.samples import make_context, make_grade, make_grade_context, make_question

PAUSE_ENDED = timedelta(minutes=1)

pytestmark = pytest.mark.usefixtures("key")


def _now() -> datetime:
    return datetime.now().astimezone()


def test_three_failed_runs_pause_the_examiner_and_the_fourth_reaches_no_model(
    tmp_path: Path,
) -> None:
    settings = make_settings(tmp_path)
    failing = Script([DOWN])
    for _ in range(3):
        examine(make_context(), settings, agent=make_agent(failing))
    calls, log = failing.calls, (tmp_path / "logs" / "receipts.log").read_text(encoding="utf-8")
    until = read_ledger(tmp_path).paused_until
    assert until is not None

    outcome = examine(make_context(), settings, agent=make_agent(failing))

    assert (outcome.verdict, outcome.model, outcome.failure) == (None, None, paused_text(until))
    assert failing.calls == calls
    assert (tmp_path / "logs" / "receipts.log").read_text(encoding="utf-8") == log
    assert read_ledger(tmp_path).failures == 3


def test_two_failures_do_not_pause_and_a_success_in_between_resets_the_count(
    tmp_path: Path,
) -> None:
    settings = make_settings(tmp_path)
    for step in (DOWN, DOWN, GOOD, DOWN, DOWN):
        examine(make_context(), settings, agent=make_agent(Script([step])))
    assert read_ledger(tmp_path).failures == 2

    script = Script([GOOD])
    outcome = examine(make_context(), settings, agent=make_agent(script))

    assert (outcome.verdict, script.calls) == (GOOD, 1)


def test_a_pause_that_has_ended_lets_one_trial_through_that_pauses_again_on_failure(
    tmp_path: Path,
) -> None:
    write_ledger(tmp_path, failures=3, paused_until=_now() - PAUSE_ENDED)
    settings = make_settings(tmp_path)
    failing = Script([DOWN])

    trial = examine(make_context(), settings, agent=make_agent(failing))
    after = examine(make_context(), settings, agent=make_agent(failing))

    assert trial.failure == "provider error (ModelAPIError)"
    assert failing.calls == 1
    assert after.failure is not None
    assert after.failure.startswith("examiner paused until ")
    ledger = read_ledger(tmp_path)
    assert (ledger.failures, ledger.paused_until is not None) == (4, True)


def test_a_trial_that_succeeds_ends_the_pause(tmp_path: Path) -> None:
    write_ledger(tmp_path, failures=3, paused_until=_now() - PAUSE_ENDED)
    settings = make_settings(tmp_path)

    first = examine(make_context(), settings, agent=make_agent(Script([GOOD])))
    second = examine(make_context(), settings, agent=make_agent(Script([GOOD])))

    assert (first.verdict, second.verdict) == (GOOD, GOOD)
    ledger = read_ledger(tmp_path)
    assert (ledger.failures, ledger.paused_until) == (0, None)


def _tokens_of_one_exam(scratch: Path) -> int:
    examine(make_context(), make_settings(scratch), agent=make_agent(Script([GOOD])))
    return read_ledger(scratch).tokens


def test_a_successful_run_adds_its_tokens_to_the_days_total(tmp_path: Path) -> None:
    one = _tokens_of_one_exam(tmp_path / "scratch")
    settings = make_settings(tmp_path)

    for _ in range(2):
        examine(make_context(), settings, agent=make_agent(Script([GOOD])))

    ledger = read_ledger(tmp_path)
    assert one > 0
    assert (ledger.day, ledger.tokens) == (_now().date(), 2 * one)


def test_a_failed_run_has_no_tokens(tmp_path: Path) -> None:
    answer = run_agent(
        lambda: make_agent(Script([DOWN])), "p", make_context(), make_settings(tmp_path)
    )

    assert answer.tokens == 0


def test_the_budget_stops_the_call_after_the_run_that_reaches_it(tmp_path: Path) -> None:
    budget = 2 * _tokens_of_one_exam(tmp_path / "scratch")
    settings = make_settings(tmp_path, RECEIPTS_LLM_DAILY_TOKENS=str(budget))
    script = Script([GOOD])

    outcomes = [examine(make_context(), settings, agent=make_agent(script)) for _ in range(3)]

    assert [outcome.verdict for outcome in outcomes] == [GOOD, GOOD, None]
    assert outcomes[2].failure == budget_text(budget)
    assert script.calls == 2
    assert read_ledger(tmp_path).tokens == budget


def test_a_new_local_date_starts_the_count_again(tmp_path: Path) -> None:
    write_ledger(tmp_path, day=_now().date() - timedelta(days=1), tokens=10_000)
    settings = make_settings(tmp_path, RECEIPTS_LLM_DAILY_TOKENS="5000")
    script = Script([GOOD])

    outcome = examine(make_context(), settings, agent=make_agent(script))

    assert (outcome.verdict, script.calls) == (GOOD, 1)
    assert read_ledger(tmp_path).tokens < 5000


def test_ask_and_grade_are_held_back_too(tmp_path: Path) -> None:
    write_ledger(tmp_path, day=_now().date(), tokens=100)
    settings = make_settings(tmp_path, RECEIPTS_LLM_DAILY_TOKENS="100")
    asker, grader = Script([make_question()]), Script([make_grade()])

    asked = ask(make_context(), settings, agent=make_questioner(asker))
    graded = grade(make_grade_context(), settings, agent=make_grader(grader))

    assert (asked.output, asked.failure) == (None, budget_text(100))
    assert (graded.output, graded.failure) == (None, budget_text(100))
    assert (asker.calls, grader.calls) == (0, 0)


@pytest.mark.parametrize("kind", FAR_PAUSES)
def test_a_pause_too_far_ahead_does_not_hold_an_exam_east_of_utc(
    tmp_path: Path, set_timezone: Callable[[str], None], kind: str
) -> None:
    set_timezone("Asia/Tokyo")
    write_ledger(tmp_path, failures=3, paused_until=far_pause(kind, _now()))
    script = Script([GOOD])

    outcome = examine(make_context(), make_settings(tmp_path), agent=make_agent(script))

    assert (outcome.verdict, script.calls) == (GOOD, 1)
