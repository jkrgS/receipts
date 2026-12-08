"""Settings read from the environment, validated once, with no IO."""

import math
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum, auto
from pathlib import Path
from typing import Self

import platformdirs

from receipts.errors import ReceiptsError

DEFAULT_MODEL = "anthropic:claude-sonnet-5-5"
DEFAULT_FALLBACK_MODEL = "anthropic:claude-haiku-5-5"
DEFAULT_LLM_TIMEOUT_S = 45.0
DEFAULT_LLM_DAILY_TOKENS = 300_000

_MODEL_FORM = re.compile(r"[a-z][a-z0-9-]*:\S+")
_KEY_VARIABLES = {"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY"}


class Fault(StrEnum):
    """A failure the fake LLM injects (examiner spec §6)."""

    TIMEOUT = auto()
    API_ERROR = auto()
    PRIMARY_DOWN = auto()
    UNGROUNDED = auto()
    INVALID = auto()
    REFUSAL = auto()


class ExamMode(StrEnum):
    """When `verify` runs the examiner."""

    INLINE = auto()
    BACKGROUND = auto()
    OFF = auto()


def _make_error(variable: str, requirement: str) -> ReceiptsError:
    return ReceiptsError(f"{variable} {requirement}", "Unset it to use the default.")


def _read(env: Mapping[str, str], variable: str) -> str | None:
    """Return the stripped value, or None when the variable is unset or blank."""
    return env.get(variable, "").strip() or None


def _parse_model(variable: str, value: str) -> str:
    if not _MODEL_FORM.fullmatch(value):
        raise _make_error(
            variable, "must look like provider:model, such as anthropic:claude-sonnet-5-5"
        )
    return value


def _read_fallback_model(env: Mapping[str, str]) -> str | None:
    if (raw := env.get("RECEIPTS_FALLBACK_MODEL")) is None:
        return DEFAULT_FALLBACK_MODEL
    value = raw.strip()
    return _parse_model("RECEIPTS_FALLBACK_MODEL", value) if value else None


def _read_timeout(env: Mapping[str, str]) -> float:
    if (value := _read(env, "RECEIPTS_LLM_TIMEOUT")) is None:
        return DEFAULT_LLM_TIMEOUT_S
    try:
        seconds = float(value)
    except ValueError:
        seconds = math.nan
    if not 0 < seconds < math.inf:
        raise _make_error(
            "RECEIPTS_LLM_TIMEOUT", f"must be a number of seconds above 0, not '{value}'"
        )
    return seconds


def _read_daily_tokens(env: Mapping[str, str]) -> int:
    if (value := _read(env, "RECEIPTS_LLM_DAILY_TOKENS")) is None:
        return DEFAULT_LLM_DAILY_TOKENS
    try:
        tokens = int(value)
    except ValueError:
        tokens = 0
    if tokens <= 0:
        raise _make_error(
            "RECEIPTS_LLM_DAILY_TOKENS", f"must be a whole number above 0, not '{value}'"
        )
    return tokens


def _read_choice[Choice: StrEnum](
    env: Mapping[str, str], variable: str, choices: type[Choice]
) -> Choice | None:
    if (value := _read(env, variable)) is None:
        return None
    try:
        return choices(value.lower())
    except ValueError:
        raise _make_error(variable, f"must be one of {', '.join(choices)}, not '{value}'") from None


@dataclass(frozen=True, slots=True)
class Settings:
    """Everything receipts reads from `RECEIPTS_*` variables."""

    home: Path
    model: str
    fallback_model: str | None
    llm_timeout_s: float
    fault: Fault | None
    exam_mode: ExamMode
    llm_daily_tokens: int = DEFAULT_LLM_DAILY_TOKENS

    @classmethod
    def from_env(cls, env: Mapping[str, str] = os.environ) -> Self:
        """Read and validate the settings; raise `ReceiptsError` naming the bad variable."""
        home = _read(env, "RECEIPTS_HOME")
        model = _read(env, "RECEIPTS_MODEL")
        return cls(
            home=(
                Path(home).expanduser().resolve()
                if home
                else platformdirs.user_data_path("receipts", appauthor=False)
            ),
            model=_parse_model("RECEIPTS_MODEL", model) if model else DEFAULT_MODEL,
            fallback_model=_read_fallback_model(env),
            llm_timeout_s=_read_timeout(env),
            fault=_read_choice(env, "RECEIPTS_LLM_FAULT", Fault),
            exam_mode=_read_choice(env, "RECEIPTS_EXAM_MODE", ExamMode) or ExamMode.INLINE,
            llm_daily_tokens=_read_daily_tokens(env),
        )

    @property
    def db_path(self) -> Path:
        """The SQLite file."""
        return self.home / "receipts.db"

    @property
    def log_path(self) -> Path:
        """The failure log."""
        return self.home / "logs" / "receipts.log"

    def find_missing_key(self, env: Mapping[str, str] = os.environ) -> str | None:
        """Return the key variable an exam needs and finds unset or blank, or None."""
        match self.fault:
            case Fault.PRIMARY_DOWN:
                model = self.fallback_model
            case None:
                model = self.model
            case _:
                model = None
        key_variable = _KEY_VARIABLES.get(model.partition(":")[0]) if model else None
        if key_variable is None or _read(env, key_variable):
            return None
        return key_variable

    def llm_available(self, env: Mapping[str, str] = os.environ) -> bool:
        """Whether an examiner call can be tried: no key an exam needs is missing."""
        return self.find_missing_key(env) is None
