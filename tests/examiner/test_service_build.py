from collections.abc import Callable
from pathlib import Path

from pydantic_ai import Agent
from pydantic_ai.models import Model
from pydantic_ai.settings import ModelSettings

from receipts.examiner.agents import model_settings
from receipts.examiner.schema import ExamContext, Verdict
from receipts.examiner.service import build_configured_agent
from tests.examiner.fakes import GOOD, Script, make_agent, make_settings

type Built = list[tuple[Model | str, Model | str | None, ModelSettings]]


def _make_recorder(
    built: Built,
) -> Callable[[Model | str, Model | str | None, ModelSettings], Agent[ExamContext, Verdict]]:
    def build(
        primary: Model | str, fallback: Model | str | None, ms: ModelSettings
    ) -> Agent[ExamContext, Verdict]:
        built.append((primary, fallback, ms))
        return make_agent(Script([GOOD]))

    return build


def test_the_configured_models_build_the_agent(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, RECEIPTS_MODEL="openai:some-model")
    built: Built = []

    build_configured_agent(settings, _make_recorder(built))

    assert built == [("openai:some-model", "anthropic:claude-haiku-5-5", model_settings(settings))]


def test_a_fault_swaps_in_the_simulated_models(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, RECEIPTS_LLM_FAULT="api_error")
    built: Built = []

    build_configured_agent(settings, _make_recorder(built))

    ((primary, fallback, _),) = built
    assert isinstance(primary, Model)
    assert isinstance(fallback, Model)
    assert (primary.model_name, fallback.model_name) == (
        "claude-sonnet-5-5 (simulated)",
        "claude-haiku-5-5 (simulated)",
    )
