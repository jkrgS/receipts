"""Labelled eval cases: each names a curated step and the code the examiner reads."""

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from receipts.catalog.loader import load_catalog, load_graph
from receipts.domain.catalog import StepTemplate
from receipts.examiner.context import make_context
from receipts.examiner.schema import ExamContext, Excerpt

COMMIT = "eval000"

type Expected = Literal["pass", "needs_work", "not_evidence"]


class _ExcerptFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str = Field(min_length=1)
    line_start: int = Field(ge=1)
    added: list[int] | None = None  # every line when left out
    code: str

    @property
    def lines(self) -> tuple[str, ...]:
        # TOML already drops the newline after the opening quotes; the last one ends the code.
        return tuple(self.code.removesuffix("\n").split("\n"))

    @model_validator(mode="after")
    def _check_code_and_added(self) -> Self:
        if not self.code.strip():
            raise ValueError("code is empty")
        numbers = range(self.line_start, self.line_start + len(self.lines))
        if outside := [line for line in self.added or () if line not in numbers]:
            raise ValueError(f"added lines {outside} are outside the code's lines {numbers}")
        return self

    def to_excerpt(self) -> Excerpt:
        """Return the excerpt the examiner reads."""
        lines = self.lines
        added = (
            frozenset(range(self.line_start, self.line_start + len(lines)))
            if self.added is None
            else frozenset(self.added)
        )
        return Excerpt(self.path, COMMIT, self.line_start, lines, added)


class _CaseFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step: str
    expected: Expected
    note: str = Field(min_length=1)
    excerpt: list[_ExcerptFile] = Field(min_length=1)


@dataclass(frozen=True, slots=True)
class EvalCase:
    """One labelled case: the examiner's deps and the outcome a careful examiner gives."""

    name: str
    context: ExamContext
    expected: Expected


def _index_curated_steps() -> dict[str, tuple[str, StepTemplate]]:
    """Map each curated step's key, as a path shows it, to its skill's name and template."""
    graph = load_graph()
    return {
        f"{graph[skill_id].slug}:{level}:{template.key}": (graph[skill_id].name, template)
        for (skill_id, level), templates in load_catalog().steps.items()
        for template in templates
        if template.curated
    }


def _describe(error: ValidationError) -> str:
    return "; ".join(
        f"{'.'.join(map(str, problem['loc']))}: {problem['msg']}"
        if problem["loc"]
        else problem["msg"]
        for problem in error.errors()
    )


def _read_case(path: Path, steps: dict[str, tuple[str, StepTemplate]]) -> EvalCase:
    try:
        parsed = _CaseFile.model_validate(tomllib.loads(path.read_text(encoding="utf-8")))
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f"{path.name}: not valid TOML: {error}") from error
    except ValidationError as error:
        raise ValueError(f"{path.name}: {_describe(error)}") from error
    if parsed.step not in steps:
        raise ValueError(f"{path.name}: {parsed.step!r} is not a curated step")
    skill, template = steps[parsed.step]
    evidence = [excerpt.to_excerpt() for excerpt in parsed.excerpt]
    return EvalCase(path.stem, make_context(skill, template, evidence), parsed.expected)


def load_cases(folder: Path) -> list[EvalCase]:
    """Read every `*.toml` case of `folder`, in name order; a bad case raises `ValueError`."""
    steps = _index_curated_steps()
    return [_read_case(path, steps) for path in sorted(folder.glob("*.toml"))]
