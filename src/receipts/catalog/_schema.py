"""The Pydantic models that validate the packaged files; private to the `catalog` package."""

from pathlib import PurePosixPath
from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    TypeAdapter,
    field_validator,
    model_validator,
)

type Level = Annotated[int, Field(ge=1, le=5)]
type Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SkillRow(_Model):
    """One entry of skills.json."""

    id: int
    name: str = Field(min_length=1)
    parent_id: int | None


class ExtraEdge(_Model):
    """A prerequisite that the parent links don't encode."""

    skill: str
    requires: str
    why: Text


class EdgesFile(_Model):
    """edges.toml."""

    builds_on: tuple[str, ...] = ()
    extra: tuple[ExtraEdge, ...] = ()
    aliases: dict[str, str] = {}


class GoalEntry(_Model):
    """One `[[goal]]` of roles.toml."""

    key: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    kind: Literal["role", "project"]
    title: Text
    aliases: tuple[str, ...] = ()
    targets: dict[str, Level] = Field(min_length=1)


class RolesFile(_Model):
    """roles.toml."""

    goal: tuple[GoalEntry, ...] = ()


class AnalogueEntry(_Model):
    """One `[[analogue]]` of transfer.toml."""

    from_: str = Field(alias="from")
    to: str
    discount: float = Field(gt=0, lt=1)
    note: Text


class TransferFile(_Model):
    """transfer.toml."""

    analogue: tuple[AnalogueEntry, ...] = ()


class RequirementEntry(_Model):
    """One detector that a step's proof needs."""

    detector: str = Field(pattern=r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$")
    min_hits: int = Field(default=1, ge=1)
    symbol: Text | None = None


class StepEntry(_Model):
    """One `[[step]]` of a steps file."""

    level: Level
    key: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    title: Text
    objective: Text
    task: Text
    minutes: int = Field(ge=10)
    rubric: tuple[Text, ...] = Field(min_length=3, max_length=3)
    proof: tuple[RequirementEntry, ...] = Field(min_length=1)


class StepsFile(_Model):
    """steps/<skill-slug>.toml."""

    skill: str
    step: tuple[StepEntry, ...] = Field(min_length=1)


class DemoFileEntry(_Model):
    """One `[[step.file]]` of the demo script: a file inside the practice repository."""

    path: str = Field(min_length=1)
    text: str = Field(min_length=1)

    @field_validator("path")
    @classmethod
    def _stay_inside(cls, path: str) -> str:
        posix = PurePosixPath(path)
        if posix.is_absolute() or ".." in posix.parts:
            raise ValueError("a file's path must be relative and stay inside the repository")
        return path


class DemoStepEntry(_Model):
    """One `[[step]]` of the demo script: a receipts command to run, or a commit to make."""

    say: Text | None = None
    env: dict[str, str] = Field(default_factory=dict)
    llm: bool = False
    run: tuple[str, ...] | None = Field(default=None, min_length=1)
    commit: Text | None = None
    file: tuple[DemoFileEntry, ...] = ()

    @model_validator(mode="after")
    def _choose_one_action(self) -> Self:
        if (self.run is None) == (self.commit is None):
            raise ValueError("a step has exactly one of run and commit")
        if (self.commit is None) == bool(self.file):
            raise ValueError("only a commit step has files, and it has at least one")
        return self


class DemoScriptFile(_Model):
    """demo/script.toml."""

    step: tuple[DemoStepEntry, ...] = Field(min_length=1)


SKILL_ROWS = TypeAdapter(tuple[SkillRow, ...])
EDGES = TypeAdapter(EdgesFile)
ROLES = TypeAdapter(RolesFile)
TRANSFER = TypeAdapter(TransferFile)
STEPS = TypeAdapter(StepsFile)
DEMO_SCRIPT = TypeAdapter(DemoScriptFile)
