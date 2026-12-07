"""What the CLI shows of an exam: views of the examiner's verdict, which the CLI may not import."""

from dataclasses import dataclass
from enum import StrEnum, auto


class VerdictOutcome(StrEnum):
    """How the examiner judged a receipt."""

    PASS = auto()
    NEEDS_WORK = auto()
    NOT_EVIDENCE = auto()


@dataclass(frozen=True, slots=True)
class CitedLine:
    """A line of the evidence that a verdict quotes."""

    path: str
    line: int
    quote: str


@dataclass(frozen=True, slots=True)
class VerdictView:
    """A verdict as the learner reads it, with the model that gave it."""

    outcome: VerdictOutcome
    level: int
    reasoning: str
    citations: tuple[CitedLine, ...]
    strengths: tuple[str, ...]
    gaps: tuple[str, ...]
    micro_task: str
    model: str
    failed_models: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ExamView:
    """An exam's result: exactly one of a verdict or the reason there is none."""

    verdict: VerdictView | None
    failure: str | None
