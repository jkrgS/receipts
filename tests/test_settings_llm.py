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


@pytest.mark.parametrize(
    ("model", "env", "expected"),
    [
        pytest.param("anthropic:claude-sonnet-5-5", {}, "ANTHROPIC_API_KEY", id="anthropic-unset"),
        pytest.param(
            "anthropic:claude-sonnet-5-5",
            {"ANTHROPIC_API_KEY": "  "},
            "ANTHROPIC_API_KEY",
            id="anthropic-blank",
        ),
        pytest.param(
            "anthropic:claude-sonnet-5-5", {"ANTHROPIC_API_KEY": "key"}, None, id="anthropic-set"
        ),
        pytest.param("openai:gpt-5", {}, "OPENAI_API_KEY", id="openai-unset"),
        pytest.param("openai:gpt-5", {"OPENAI_API_KEY": ""}, "OPENAI_API_KEY", id="openai-blank"),
        pytest.param("openai:gpt-5", {"OPENAI_API_KEY": "key"}, None, id="openai-set"),
        pytest.param("mistral:large", {}, None, id="no-known-variable"),
    ],
)
def test_find_missing_key_names_the_variable_of_the_models_provider(
    model: str, env: dict[str, str], expected: str | None
) -> None:
    settings = Settings.from_env({"RECEIPTS_MODEL": model})

    assert settings.find_missing_key(env) == expected


@pytest.mark.parametrize("fault", ["timeout", "api_error", "ungrounded", "invalid", "refusal"])
def test_find_missing_key_is_none_for_a_fault_whose_fakes_make_no_call(fault: str) -> None:
    settings = Settings.from_env({"RECEIPTS_LLM_FAULT": fault})

    assert settings.find_missing_key({}) is None


@pytest.mark.parametrize(
    ("overrides", "env", "expected"),
    [
        pytest.param({}, {}, "ANTHROPIC_API_KEY", id="anthropic-fallback-unset"),
        pytest.param({}, {"ANTHROPIC_API_KEY": "key"}, None, id="anthropic-fallback-set"),
        pytest.param(
            {"RECEIPTS_FALLBACK_MODEL": "openai:gpt-5"}, {}, "OPENAI_API_KEY", id="openai-fallback"
        ),
        pytest.param(
            {"RECEIPTS_FALLBACK_MODEL": "openai:gpt-5"},
            {"ANTHROPIC_API_KEY": "key"},
            "OPENAI_API_KEY",
            id="the-primarys-key-does-not-count",
        ),
        pytest.param({"RECEIPTS_FALLBACK_MODEL": ""}, {}, None, id="no-fallback"),
    ],
)
def test_find_missing_key_for_primary_down_needs_the_fallbacks_key(
    overrides: dict[str, str], env: dict[str, str], expected: str | None
) -> None:
    settings = Settings.from_env({"RECEIPTS_LLM_FAULT": "primary_down", **overrides})

    assert settings.find_missing_key(env) == expected


def test_llm_available_is_false_for_primary_down_without_the_fallbacks_key() -> None:
    settings = Settings.from_env({"RECEIPTS_LLM_FAULT": "primary_down"})

    assert settings.llm_available({}) is False
