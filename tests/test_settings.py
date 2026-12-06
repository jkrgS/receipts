from collections.abc import Iterator, Mapping
from pathlib import Path

import platformdirs
import pytest

from receipts.errors import ReceiptsError
from receipts.settings import ExamMode, Fault, Settings

HINT = "Unset it to use the default."
MODEL_ERROR = "{} must look like provider:model, such as anthropic:claude-sonnet-5-5"
FAULTS = "timeout, api_error, primary_down, ungrounded, invalid, refusal"


def test_defaults() -> None:
    settings = Settings.from_env({})

    assert settings.home == platformdirs.user_data_path("receipts", appauthor=False)
    assert settings.model == "anthropic:claude-sonnet-5-5"
    assert settings.fallback_model == "anthropic:claude-haiku-5-5"
    assert settings.llm_timeout_s == 45.0
    assert settings.fault is None
    assert settings.exam_mode is ExamMode.INLINE


def test_every_variable_is_read() -> None:
    settings = Settings.from_env(
        {
            "RECEIPTS_HOME": "/srv/receipts",
            "RECEIPTS_MODEL": "openai:gpt-5",
            "RECEIPTS_FALLBACK_MODEL": "openai:gpt-5-mini",
            "RECEIPTS_LLM_TIMEOUT": "7.5",
            "RECEIPTS_LLM_FAULT": "api_error",
            "RECEIPTS_EXAM_MODE": "background",
        }
    )

    assert settings.home == Path("/srv/receipts").resolve()
    assert settings.model == "openai:gpt-5"
    assert settings.fallback_model == "openai:gpt-5-mini"
    assert settings.llm_timeout_s == 7.5
    assert settings.fault is Fault.API_ERROR
    assert settings.exam_mode is ExamMode.BACKGROUND


def test_home_expands_the_user_directory_and_resolves() -> None:
    home = Settings.from_env({"RECEIPTS_HOME": "~/notes/../receipts"}).home

    assert home == (Path.home() / "receipts").resolve()


@pytest.mark.parametrize("value", ["timeout", "TIMEOUT", " Api_Error "])
def test_fault_is_matched_in_any_case(value: str) -> None:
    fault = Settings.from_env({"RECEIPTS_LLM_FAULT": value}).fault

    assert fault is Fault(value.strip().lower())


@pytest.mark.parametrize("value", ["OFF", "Background", " inline "])
def test_exam_mode_is_matched_in_any_case(value: str) -> None:
    mode = Settings.from_env({"RECEIPTS_EXAM_MODE": value}).exam_mode

    assert mode is ExamMode(value.strip().lower())


@pytest.mark.parametrize(
    "variable",
    [
        "RECEIPTS_HOME",
        "RECEIPTS_MODEL",
        "RECEIPTS_LLM_TIMEOUT",
        "RECEIPTS_LLM_FAULT",
        "RECEIPTS_EXAM_MODE",
    ],
)
@pytest.mark.parametrize("blank", ["", "   "])
def test_blank_values_count_as_unset(variable: str, blank: str) -> None:
    assert Settings.from_env({variable: blank}) == Settings.from_env({})


@pytest.mark.parametrize("blank", ["", "  "])
def test_blank_fallback_model_disables_the_fallback(blank: str) -> None:
    assert Settings.from_env({"RECEIPTS_FALLBACK_MODEL": blank}).fallback_model is None


def test_values_are_stripped() -> None:
    settings = Settings.from_env(
        {"RECEIPTS_MODEL": "  openai:gpt-5\n", "RECEIPTS_LLM_TIMEOUT": " 3 "}
    )

    assert settings.model == "openai:gpt-5"
    assert settings.llm_timeout_s == 3.0


@pytest.mark.parametrize("variable", ["RECEIPTS_MODEL", "RECEIPTS_FALLBACK_MODEL"])
@pytest.mark.parametrize("value", ["gpt-5", "Anthropic:claude", "openai:", ":gpt-5", "a b:c d"])
def test_invalid_model_names_its_variable_without_echoing_the_value(
    variable: str, value: str
) -> None:
    with pytest.raises(ReceiptsError) as raised:
        Settings.from_env({variable: value})

    assert raised.value.message == MODEL_ERROR.format(variable)
    assert raised.value.hint == HINT
    assert value not in raised.value.message


@pytest.mark.parametrize("value", ["fast", "0", "-3", "nan", "inf", "-inf", "1e999"])
def test_invalid_timeout_names_its_variable_and_value(value: str) -> None:
    with pytest.raises(ReceiptsError) as raised:
        Settings.from_env({"RECEIPTS_LLM_TIMEOUT": value})

    assert raised.value.message == (
        f"RECEIPTS_LLM_TIMEOUT must be a number of seconds above 0, not '{value}'"
    )
    assert raised.value.hint == HINT


def test_invalid_fault_lists_the_choices() -> None:
    with pytest.raises(ReceiptsError) as raised:
        Settings.from_env({"RECEIPTS_LLM_FAULT": "boom"})

    assert raised.value.message == f"RECEIPTS_LLM_FAULT must be one of {FAULTS}, not 'boom'"
    assert raised.value.hint == HINT


def test_invalid_exam_mode_lists_the_choices() -> None:
    with pytest.raises(ReceiptsError) as raised:
        Settings.from_env({"RECEIPTS_EXAM_MODE": "later"})

    assert raised.value.message == (
        "RECEIPTS_EXAM_MODE must be one of inline, background, off, not 'later'"
    )
    assert raised.value.hint == HINT


def test_from_env_does_no_io(tmp_path: Path) -> None:
    home = tmp_path / "receipts-home"

    Settings.from_env({"RECEIPTS_HOME": str(home)})

    assert not home.exists()


class RecordingEnv(Mapping[str, str]):
    """An environment that remembers which variables were looked up."""

    def __init__(self, values: Mapping[str, str]) -> None:
        self._values = values
        self.reads: set[str] = set()

    def __getitem__(self, key: str) -> str:
        self.reads.add(key)
        return self._values[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)


def test_from_env_reads_only_receipts_variables() -> None:
    env = RecordingEnv({"ANTHROPIC_API_KEY": "key", "HOME": "/home/maya", "PATH": "/bin"})

    Settings.from_env(env)

    assert env.reads
    assert all(name.startswith("RECEIPTS_") for name in env.reads)


def test_paths_live_under_home(tmp_path: Path) -> None:
    settings = Settings.from_env({"RECEIPTS_HOME": str(tmp_path)})

    assert settings.db_path == tmp_path.resolve() / "receipts.db"
    assert settings.log_path == tmp_path.resolve() / "logs" / "receipts.log"


@pytest.mark.parametrize(
    ("model", "env", "expected"),
    [
        ("anthropic:claude-sonnet-5-5", {"ANTHROPIC_API_KEY": "key"}, True),
        ("anthropic:claude-sonnet-5-5", {}, False),
        ("anthropic:claude-sonnet-5-5", {"ANTHROPIC_API_KEY": ""}, False),
        ("anthropic:claude-sonnet-5-5", {"ANTHROPIC_API_KEY": "  "}, False),
        ("anthropic:claude-sonnet-5-5", {"OPENAI_API_KEY": "key"}, False),
        ("openai:gpt-5", {"OPENAI_API_KEY": "key"}, True),
        ("openai:gpt-5", {"ANTHROPIC_API_KEY": "key"}, False),
        ("mistral:large", {}, True),
    ],
)
def test_llm_available_checks_the_key_of_the_models_provider(
    model: str, env: dict[str, str], expected: bool
) -> None:
    assert Settings.from_env({"RECEIPTS_MODEL": model}).llm_available(env) is expected


def test_llm_available_when_a_fault_is_set_even_without_a_key() -> None:
    settings = Settings.from_env({"RECEIPTS_LLM_FAULT": "timeout"})

    assert settings.llm_available({}) is True
