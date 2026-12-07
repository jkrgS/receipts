"""What the examiner reads and answers: typed, so a verdict is checked before anyone sees it."""

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Citation(BaseModel):
    """A line of the evidence, quoted exactly, that supports a judgement."""

    path: str
    line: int = Field(ge=1)
    quote: str = Field(min_length=3, max_length=160)


class Verdict(BaseModel):
    """The examiner's judgement of one receipt."""

    outcome: Literal["pass", "needs_work", "not_evidence"]
    demonstrated_level: int = Field(ge=0, le=5)
    reasoning: str = Field(max_length=600)
    citations: list[Citation] = Field(min_length=1, max_length=5)
    strengths: list[str] = Field(default_factory=list, max_length=3)
    gaps: list[str] = Field(default_factory=list, max_length=3)
    next_micro_task: str = Field(max_length=240)


@dataclass(frozen=True, slots=True)
class Excerpt:
    """Lines of one commit's file, already cut and redacted, with the ones the commit added."""

    path: str
    commit: str
    line_start: int
    lines: tuple[str, ...]
    added: frozenset[int]


@dataclass(frozen=True, slots=True)
class ExamContext:
    """The step under exam and its evidence: the examiner's deps."""

    skill: str
    level: int
    title: str
    objective: str
    rubric: tuple[str, ...]
    evidence: tuple[Excerpt, ...]
    injection_suspected: bool


@dataclass(frozen=True, slots=True)
class ExamOutcome:
    """What an exam gave: exactly one of a verdict or a failure."""

    verdict: Verdict | None
    model: str | None
    failure: str | None
    failed_models: tuple[str, ...] = ()


class ExamRecord(BaseModel):
    """What a receipt keeps in `verdict_json`."""

    model_config = ConfigDict(frozen=True)

    verdict: Verdict
    model: str
    failed_models: tuple[str, ...] = ()
