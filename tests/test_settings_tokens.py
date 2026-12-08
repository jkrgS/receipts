import pytest

from receipts.errors import ReceiptsError
from receipts.settings import DEFAULT_LLM_DAILY_TOKENS, Settings


def test_the_daily_token_budget_defaults_to_300_000() -> None:
    assert DEFAULT_LLM_DAILY_TOKENS == 300_000
    assert Settings.from_env({}).llm_daily_tokens == 300_000


@pytest.mark.parametrize(
    ("value", "expected"),
    [("1", 1), (" 5000 ", 5000), ("1_000", 1000), ("+7", 7), ("٣", 3)],
)
def test_the_daily_token_budget_is_read_as_int_reads_it(value: str, expected: int) -> None:
    settings = Settings.from_env({"RECEIPTS_LLM_DAILY_TOKENS": value})

    assert settings.llm_daily_tokens == expected


@pytest.mark.parametrize("value", ["0", "-5", "1.5", "lots", "1e3", "0x10", "9" * 5000])
def test_an_invalid_daily_token_budget_names_its_variable_and_value(value: str) -> None:
    with pytest.raises(ReceiptsError) as raised:
        Settings.from_env({"RECEIPTS_LLM_DAILY_TOKENS": value})

    assert raised.value.message == (
        f"RECEIPTS_LLM_DAILY_TOKENS must be a whole number above 0, not '{value}'"
    )
    assert raised.value.hint == "Unset it to use the default."


@pytest.mark.parametrize("blank", ["", "   "])
def test_a_blank_daily_token_budget_counts_as_unset(blank: str) -> None:
    settings = Settings.from_env({"RECEIPTS_LLM_DAILY_TOKENS": blank})

    assert settings.llm_daily_tokens == DEFAULT_LLM_DAILY_TOKENS
