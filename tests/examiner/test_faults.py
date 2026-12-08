from pathlib import Path

import pytest
from pydantic_ai import capture_run_messages
from pydantic_ai.exceptions import UnexpectedModelBehavior
from pydantic_ai.messages import ToolReturnPart
from pydantic_ai.models.function import FunctionModel

from receipts.examiner.agents import build_examiner, build_goal_reader, model_settings
from receipts.examiner.faults import build_fault_models
from receipts.examiner.service import examine, read_goal
from tests.examiner.fakes import GOOD, Script, make_settings
from tests.examiner.samples import make_context, make_goal_context

_PRIMARY = "claude-sonnet-5-5 (simulated)"
_SECONDARY = "claude-haiku-5-5 (simulated)"
_NO_FALLBACK = {"RECEIPTS_FALLBACK_MODEL": ""}
_REJECTED = "its answer was rejected (refused, empty or cut off)"
_UNMATCHED = "the examiner's answers did not match your code after 3 tries"


def _name_both_models(reason: str) -> str:
    return f"both models failed: {_PRIMARY}: {reason}; {_SECONDARY}: {reason}"


def _get_failure(home: Path, fault: str, timeout: str = "0.2", **env: str) -> str | None:
    settings = make_settings(home, RECEIPTS_LLM_FAULT=fault, RECEIPTS_LLM_TIMEOUT=timeout, **env)
    return examine(make_context(), settings).failure


@pytest.mark.parametrize(
    ("fault", "timeout", "with_fallback", "without_fallback"),
    [
        ("timeout", "1", _name_both_models("timed out after 1 s"), "timed out after 1 s"),
        (
            "api_error",
            "0.2",
            _name_both_models("provider error (ModelAPIError)"),
            "provider error (ModelAPIError)",
        ),
        ("ungrounded", "0.2", _UNMATCHED, _UNMATCHED),
        ("invalid", "0.2", _UNMATCHED, _UNMATCHED),
        ("refusal", "0.2", _name_both_models(_REJECTED), "the model declined to review this code"),
        ("primary_down", "0.2", None, "provider error (ModelAPIError)"),
    ],
)
def test_each_fault_gives_its_failure_text(
    fault: str,
    timeout: str,
    with_fallback: str | None,
    without_fallback: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    assert _get_failure(tmp_path, fault, timeout, **_NO_FALLBACK) == without_fallback
    if with_fallback is not None:
        assert _get_failure(tmp_path, fault, timeout) == with_fallback


def test_a_timeout_fake_with_no_fallback_times_out_after_the_request_timeout(
    tmp_path: Path,
) -> None:
    assert _get_failure(tmp_path, "timeout", **_NO_FALLBACK) == "timed out after 0.2 s"


def test_primary_down_without_the_fallbacks_key_is_offline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    assert (
        _get_failure(tmp_path, "primary_down") == "examiner offline: ANTHROPIC_API_KEY is not set"
    )


def test_primary_down_is_answered_by_the_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-" + "x" * 24)
    settings = make_settings(tmp_path, RECEIPTS_LLM_FAULT="primary_down")
    primary, _ = build_fault_models(settings)
    agent = build_examiner(
        primary, Script([GOOD], "claude-haiku-5-5").model(), model_settings(settings)
    )

    outcome = examine(make_context(), settings, agent=agent)

    assert outcome.verdict == GOOD
    assert (outcome.model, outcome.failed_models) == ("claude-haiku-5-5", (_PRIMARY,))


def test_primary_down_keeps_the_real_fallback_model(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, RECEIPTS_LLM_FAULT="primary_down")

    assert build_fault_models(settings)[1] == "anthropic:claude-haiku-5-5"


@pytest.mark.parametrize("fault", ["timeout", "api_error", "ungrounded", "invalid", "refusal"])
def test_the_fakes_are_two_instances_named_after_the_models_they_replace(
    fault: str, tmp_path: Path
) -> None:
    primary, fallback = build_fault_models(make_settings(tmp_path, RECEIPTS_LLM_FAULT=fault))

    assert isinstance(primary, FunctionModel)
    assert isinstance(fallback, FunctionModel)
    assert primary is not fallback
    assert (primary.model_name, fallback.model_name) == (_PRIMARY, _SECONDARY)


def test_a_custom_model_gives_its_own_simulated_name(tmp_path: Path) -> None:
    settings = make_settings(
        tmp_path, RECEIPTS_LLM_FAULT="api_error", RECEIPTS_MODEL="openai:gpt-5"
    )

    assert build_fault_models(settings)[0].model_name == "gpt-5 (simulated)"


def test_no_fallback_setting_gives_no_fallback_fake(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, RECEIPTS_LLM_FAULT="api_error", **_NO_FALLBACK)

    assert build_fault_models(settings)[1] is None


def test_without_a_fault_there_are_no_fakes(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no fault"):
        build_fault_models(make_settings(tmp_path))


@pytest.mark.parametrize("env", [{}, _NO_FALLBACK])
def test_under_ungrounded_a_goal_reader_fails_with_the_goal_wording(
    env: dict[str, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    settings = make_settings(tmp_path, RECEIPTS_LLM_FAULT="ungrounded", **env)

    answer = read_goal(make_goal_context(), settings)

    assert (answer.output, answer.failure) == (
        None,
        "the examiner's answers named skills outside the graph after 3 tries",
    )


def test_under_ungrounded_a_goal_readers_fake_answers_a_skill_the_graph_lacks(
    tmp_path: Path,
) -> None:
    settings = make_settings(tmp_path, RECEIPTS_LLM_FAULT="ungrounded")
    primary, _ = build_fault_models(settings)
    reader = build_goal_reader(primary, None, model_settings(settings))

    with capture_run_messages() as messages, pytest.raises(UnexpectedModelBehavior):
        reader.run_sync("p", deps=make_goal_context())

    retries = [
        part
        for message in messages
        for part in message.parts
        if isinstance(part, ToolReturnPart) and part.outcome == "retried"
    ]
    assert len(retries) == 2
    assert all("not in it: Simulated skill." in str(part.content) for part in retries)
