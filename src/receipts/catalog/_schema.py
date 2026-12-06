"""The Pydantic models that validate the packaged files; private to the `catalog` package."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, TypeAdapter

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


SKILL_ROWS = TypeAdapter(tuple[SkillRow, ...])
EDGES = TypeAdapter(EdgesFile)
ROLES = TypeAdapter(RolesFile)
TRANSFER = TypeAdapter(TransferFile)
