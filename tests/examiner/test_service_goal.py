from datetime import datetime
from pathlib import Path

import pytest
from pydantic_ai.exceptions import ContentFilterError

from receipts.examiner.limits import read_ledger
from receipts.examiner.service import read_goal
from tests.examiner.fakes import Script, make_goal_reader, make_settings
from tests.examiner.limits import DOWN, write_ledger
from tests.examiner.samples import make_goal_context, make_goal_reading

_GOOD = make_goal_reading()
_MISMATCH = "the examiner's answers named skills outside the graph after 3 tries"
_OFFLINE = "examiner offline: ANTHROPIC_API_KEY is not set"


@pytest.mark.usefixtures("key")
def test_a_reading_comes_back_with_the_model_that_gave_it(tmp_path: Path) -> None:
    agent = make_goal_reader(Script([_GOOD]))

    answer = read_goal(make_goal_context(), make_settings(tmp_path), agent=agent)

    assert (answer.output, answer.model, answer.failure) == (_GOOD, "fake-examiner", None)
    assert answer.failed_models == ()


@pytest.mark.usefixtures("key")
def test_an_unknown_name_answered_every_try_fails_with_the_goal_wording(tmp_path: Path) -> None:
    primary = Script([make_goal_reading("Cobol")])

    answer = read_goal(
        make_goal_context(), make_settings(tmp_path), agent=make_goal_reader(primary)
    )

    assert (answer.output, answer.failure) == (None, _MISMATCH)
    assert primary.calls == 3


@pytest.mark.usefixtures("key")
def test_a_content_filter_reads_with_the_goal_wording(tmp_path: Path) -> None:
    agent = make_goal_reader(Script([ContentFilterError("x")]))

    answer = read_goal(make_goal_context(), make_settings(tmp_path), agent=agent)

    assert answer.failure == "the model declined to review this goal"


def test_no_key_gives_the_offline_failure_and_no_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    script = Script([_GOOD])

    answer = read_goal(make_goal_context(), make_settings(tmp_path), agent=make_goal_reader(script))

    assert (answer.output, answer.failure, script.calls) == (None, _OFFLINE, 0)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.usefixtures("key")
def test_a_held_breaker_gives_its_message_and_no_call(tmp_path: Path) -> None:
    write_ledger(tmp_path, day=datetime.now().astimezone().date(), tokens=100)
    script = Script([_GOOD])

    answer = read_goal(
        make_goal_context(),
        make_settings(tmp_path, RECEIPTS_LLM_DAILY_TOKENS="100"),
        agent=make_goal_reader(script),
    )

    assert answer.failure == "today's token budget of 100 is used up; exams wait until tomorrow"
    assert (answer.output, script.calls) == (None, 0)


@pytest.mark.usefixtures("key")
def test_each_run_goes_into_the_ledger(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)

    read_goal(make_goal_context(), settings, agent=make_goal_reader(Script([_GOOD])))
    ok = read_ledger(tmp_path)
    for _ in range(3):
        read_goal(make_goal_context(), settings, agent=make_goal_reader(Script([DOWN])))
    failed = read_ledger(tmp_path)

    assert (ok.failures, ok.tokens > 0) == (0, True)
    assert failed.failures == 3
    assert failed.paused_until is not None


@pytest.mark.usefixtures("key")
def test_the_configured_models_build_the_reader(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    built: list[object] = []

    def fake_build(model: object, fallback: object, ms: object) -> object:
        built.append((model, fallback, ms))
        return make_goal_reader(Script([_GOOD]))

    monkeypatch.setattr("receipts.examiner.service.build_goal_reader", fake_build)

    answer = read_goal(make_goal_context(), make_settings(tmp_path, RECEIPTS_LLM_TIMEOUT="9"))

    assert answer.output == _GOOD
    assert built == [
        (
            "anthropic:claude-sonnet-5-5",
            "anthropic:claude-haiku-5-5",
            {"request_timeout": 9.0, "max_tokens": 1200},
        )
    ]
