"""Reads the packaged data, validates it, and builds the domain's graph and catalog."""

import functools
import tomllib
from collections.abc import Hashable, Iterable, Mapping
from graphlib import CycleError, TopologicalSorter
from importlib.resources import files

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from receipts.domain.skills import Prerequisite, Skill, SkillGraph, slug
from receipts.errors import ReceiptsError


class CatalogError(ReceiptsError):
    """Packaged data that breaks a rule; there is no hint, because the user can't edit it."""


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class _SkillRow(_Model):
    id: int
    name: str = Field(min_length=1)
    parent_id: int | None


class _ExtraEdge(_Model):
    skill: str
    requires: str
    why: str = Field(min_length=1)


class _Edges(_Model):
    builds_on: tuple[str, ...] = ()
    extra: tuple[_ExtraEdge, ...] = ()
    aliases: dict[str, str] = {}


_SKILL_ROWS = TypeAdapter(tuple[_SkillRow, ...])
_EDGES = TypeAdapter(_Edges)


def _read[T](file: str, adapter: TypeAdapter[T], text: str) -> T:
    """Parse JSON or TOML, by the file's suffix, and validate it; failures name the file."""
    try:
        if file.endswith(".json"):
            return adapter.validate_json(text)
        return adapter.validate_python(tomllib.loads(text))
    except tomllib.TOMLDecodeError as error:
        raise CatalogError(f"{file}: {error}") from error
    except ValidationError as error:
        problems = [
            f"{where}: {problem['msg']}"
            if (where := ".".join(map(str, problem["loc"])))
            else problem["msg"]
            for problem in error.errors()
        ]
        raise CatalogError(f"{file}: {'; '.join(problems)}") from error


def _require_unique(file: str, label: str, entries: Iterable[tuple[Hashable, str]]) -> None:
    seen = set[Hashable]()
    for value, name in entries:
        if value in seen:
            raise CatalogError(f"{file}: '{name}' repeats the {label} {value!r}")
        seen.add(value)


def _find(file: str, where: str, by_name: Mapping[str, Skill], name: str) -> Skill:
    if (skill := by_name.get(name)) is None:
        raise CatalogError(f"{file}: {where}: '{name}' is not a skill")
    return skill


def _read_skills(skills_json: str) -> tuple[Skill, ...]:
    skills = tuple(
        Skill(row.id, row.name, slug(row.name), row.parent_id)
        for row in _read("skills.json", _SKILL_ROWS, skills_json)
    )
    _require_unique("skills.json", "id", ((skill.id, skill.name) for skill in skills))
    _require_unique(
        "skills.json", "name", ((skill.name.casefold(), skill.name) for skill in skills)
    )
    _require_unique("skills.json", "slug", ((skill.slug, skill.name) for skill in skills))
    ids = {skill.id for skill in skills}
    for skill in skills:
        if skill.parent_id is not None and skill.parent_id not in ids:
            raise CatalogError(
                f"skills.json: '{skill.name}' has parent_id {skill.parent_id}, which is not a skill"
            )
    return skills


def build_graph(skills_json: str, edges_toml: str) -> SkillGraph:
    """Validate skills.json and edges.toml, and build the prerequisite graph."""
    skills = _read_skills(skills_json)
    edges = _read("edges.toml", _EDGES, edges_toml)
    by_name = {skill.name: skill for skill in skills}

    builds_on = [_find("edges.toml", "builds_on", by_name, name) for name in edges.builds_on]
    for skill in builds_on:
        if skill.parent_id is None:
            raise CatalogError(f"edges.toml: builds_on: '{skill.name}' has no parent")

    extra: dict[int, list[Prerequisite]] = {}
    for edge in edges.extra:
        skill = _find("edges.toml", "extra", by_name, edge.skill)
        required = _find("edges.toml", "extra", by_name, edge.requires)
        extra.setdefault(skill.id, []).append(Prerequisite(required.id, edge.why))

    taken = {skill.slug for skill in skills} | {skill.name.casefold() for skill in skills}
    aliases: dict[str, int] = {}
    for alias, name in edges.aliases.items():
        if alias != alias.strip().casefold():
            raise CatalogError(f"edges.toml: alias '{alias}' must be lowercase and trimmed")
        if alias in taken:
            raise CatalogError(f"edges.toml: alias '{alias}' is already a skill's slug or name")
        aliases[alias] = _find("edges.toml", "aliases", by_name, name).id

    graph = SkillGraph(skills, [skill.id for skill in builds_on], extra, aliases)
    try:
        TopologicalSorter(
            {skill.id: [p.skill_id for p in graph.prerequisites(skill.id)] for skill in graph}
        ).prepare()
    except CycleError as error:
        names = " -> ".join(graph[skill_id].name for skill_id in error.args[1])
        raise CatalogError(f"edges.toml: prerequisites form a cycle: {names}") from error
    return graph


@functools.cache
def load_graph() -> SkillGraph:
    """Build the packaged skill graph once."""
    data = files("receipts") / "data"
    return build_graph(
        (data / "skills.json").read_text("utf-8"),
        (data / "catalog" / "edges.toml").read_text("utf-8"),
    )
