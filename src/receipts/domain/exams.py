"""What the CLI shows of an exam: views of the examiner's verdict, which the CLI may not import."""

from dataclasses import dataclass
from enum import StrEnum, auto


class VerdictOutcome(StrEnum):
    """How the examiner judged a receipt."""

    PASS = auto()
    NEEDS_WORK = auto()
    NOT_EVIDENCE = auto()


def describe_outcome(outcome: VerdictOutcome) -> str:
    """Return an outcome as the learner reads it: `pass`, `needs work` or `not evidence`."""
    return outcome.replace("_", " ")


@dataclass(frozen=True, slots=True)
class CitedLine:
    """A line of the evidence that a verdict quotes."""

    path: str
    line: int
    quote: str
    commit: str = ""


def describe_place(cited: CitedLine) -> str:
    """Return where a citation points: `path:line`, or `commit {sha}` for a commit's subject."""
    return f"{cited.path}:{cited.line}" if cited.path else f"commit {cited.commit}".rstrip()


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


class GradeMark(StrEnum):
    """How the examiner graded a developer's answer."""

    PASS = auto()
    PARTIAL = auto()
    FAIL = auto()


@dataclass(frozen=True, slots=True)
class QuestionView:
    """The question a defense asks, with who asked it, or why the template did."""

    text: str
    focus: CitedLine
    asked_by: str | None
    failure: str | None


@dataclass(frozen=True, slots=True)
class GradeView:
    """A graded answer: exactly one of a mark or the reason there is none."""

    mark: GradeMark | None
    feedback: str
    missed: tuple[str, ...]
    graded_by: str | None
    failure: str | None


@dataclass(frozen=True, slots=True)
class DefenseView:
    """A defense as the learner reads it; no grade yet means grading waits."""

    question: str
    answer: str
    grade: GradeView | None
