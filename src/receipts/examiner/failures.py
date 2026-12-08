"""Turning an examiner failure into one plain phrase, and recording it in the log."""

import contextlib
from dataclasses import dataclass

from pydantic_ai.exceptions import (
    ContentFilterError,
    FallbackExceptionGroup,
    ModelAPIError,
    ModelHTTPError,
    ModelRequestTimeout,
    OutputTokenLimitExceeded,
    RunTimedOut,
    UnexpectedModelBehavior,
)

from receipts.errors import mask_home
from receipts.settings import Settings

_REJECTED = "its answer was rejected (refused, empty or cut off)"


@dataclass(frozen=True, slots=True)
class Wording:
    """The words of the failures that name the task: an exam's, or a goal reading's."""

    run: str
    subject: str
    mismatch: str


EXAM_WORDING = Wording("the exam", "this code", "did not match your code")
GOAL_WORDING = Wording("reading the goal", "this goal", "named skills outside the graph")


def _describe_group(group: FallbackExceptionGroup, settings: Settings, wording: Wording) -> str:
    # `ResponseRejected`, which pydantic-ai keeps private, stands for a rejected attempt.
    errors = (e for e in group.exceptions if type(e).__name__ != "ResponseRejected")
    reasons = []
    for attempt in group.attempts:
        if attempt.outcome == "rejected":
            reason = _REJECTED
        else:
            error = next(errors, None)
            reason = (
                describe_failure(error, settings, wording=wording)
                if error is not None
                else "unexpected examiner error"
            )
        reasons.append(f"{attempt.model_name}: {reason}")
    return "both models failed: " + "; ".join(reasons)


def describe_failure(
    error: Exception, settings: Settings, *, wording: Wording = EXAM_WORDING
) -> str:
    """Return one plain phrase for what went wrong."""
    # Order matters: several of these classes inherit from two of the others.
    match error:
        case FallbackExceptionGroup():
            text = _describe_group(error, settings, wording)
        case ModelRequestTimeout():
            text = f"timed out after {error.timeout:g} s"
        case ModelHTTPError(status_code=401 | 403):
            text = "the API key was rejected"
        case ModelHTTPError(status_code=429):
            text = "rate limited by the provider"
        case ModelAPIError():
            code = getattr(error, "status_code", None)
            text = f"provider error ({type(error).__name__ if code is None else code})"
        case RunTimedOut():
            text = f"{wording.run} took longer than {settings.llm_timeout_s * 3:g} s"
        case ContentFilterError():
            text = f"the model declined to review {wording.subject}"
        case OutputTokenLimitExceeded():
            text = "the answer was cut off at the token limit"
        case UnexpectedModelBehavior():
            text = f"the examiner's answers {wording.mismatch} after 3 tries"
        case _:
            text = "unexpected examiner error (details in receipts.log)"
    return text


def describe_offline(variable: str) -> str:
    """Say that the examiner is offline for want of the key variable `variable`."""
    return f"examiner offline: {variable} is not set"


def log_failure(error: Exception, failure: str, settings: Settings) -> None:
    """Append one line for the failure to the log: its class and message, never code or prompts."""
    if isinstance(error, FallbackExceptionGroup):
        text = failure
    else:
        text = getattr(error, "message", None) or str(error)
    line = mask_home(f"{type(error).__name__}: {' '.join(text.split())}")
    with contextlib.suppress(OSError):
        settings.log_path.parent.mkdir(parents=True, exist_ok=True)
        with settings.log_path.open("a", encoding="utf-8") as log:
            log.write(line + "\n")
