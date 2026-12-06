import pytest

from receipts.settings import Settings


@pytest.mark.parametrize(
    ("model", "env", "expected"),
    [
        pytest.param(
            "anthropic:claude-sonnet-5-5",
            {"ANTHROPIC_API_KEY": "key"},
            True,
            id="anthropic-key-set",
        ),
        pytest.param("anthropic:claude-sonnet-5-5", {}, False, id="anthropic-no-env"),
        pytest.param(
            "anthropic:claude-sonnet-5-5",
            {"ANTHROPIC_API_KEY": ""},
            False,
            id="anthropic-empty-key",
        ),
        pytest.param(
            "anthropic:claude-sonnet-5-5",
            {"ANTHROPIC_API_KEY": "  "},
            False,
            id="anthropic-blank-key",
        ),
        pytest.param(
            "anthropic:claude-sonnet-5-5",
            {"OPENAI_API_KEY": "key"},
            False,
            id="anthropic-other-providers-key",
        ),
        pytest.param("openai:gpt-5", {"OPENAI_API_KEY": "key"}, True, id="openai-key-set"),
        pytest.param("openai:gpt-5", {"ANTHROPIC_API_KEY": "key"}, False, id="openai-wrong-key"),
        pytest.param("mistral:large", {}, True, id="unknown-provider"),
    ],
)
def test_llm_available_checks_the_key_of_the_models_provider(
    model: str, env: dict[str, str], expected: bool
) -> None:
    assert Settings.from_env({"RECEIPTS_MODEL": model}).llm_available(env) is expected


def test_llm_available_when_a_fault_is_set_even_without_a_key() -> None:
    settings = Settings.from_env({"RECEIPTS_LLM_FAULT": "timeout"})

    assert settings.llm_available({}) is True
