"""Reads the packaged data, validates it, and builds the domain's graph and catalog."""

import functools
import hashlib
import tomllib
from collections.abc import Hashable, Iterable, Iterator, Mapping
from graphlib import CycleError, TopologicalSorter
from importlib.resources import files
from importlib.resources.abc import Traversable

from pydantic import TypeAdapter, ValidationError

from receipts.catalog._schema import EDGES, ROLES, SKILL_ROWS, TRANSFER
from receipts.domain.catalog import Analogue, Catalog, GoalTemplate
from receipts.domain.profile import GoalKind
from receipts.domain.skills import Prerequisite, Skill, SkillGraph, UnknownSkillError, slug
from receipts.errors import ReceiptsError


class CatalogError(ReceiptsError):
    """Packaged data that breaks a rule; there is no hint, because the user can't edit it."""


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
        for row in _read("skills.json", SKILL_ROWS, skills_json)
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
    edges = _read("edges.toml", EDGES, edges_toml)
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


def _names_a_skill(graph: SkillGraph, text: str) -> bool:
    try:
        graph.resolve(text)
    except UnknownSkillError:
        return False
    return True


def _build_goals(
    graph: SkillGraph, by_name: Mapping[str, Skill], roles_toml: str
) -> tuple[GoalTemplate, ...]:
    templates: list[GoalTemplate] = []
    seen = set[str]()
    for entry in _read("roles.toml", ROLES, roles_toml).goal:
        where = f"goal '{entry.key}'"
        for alias in entry.aliases:
            if alias != alias.strip().casefold():
                raise CatalogError(
                    f"roles.toml: {where}: alias '{alias}' must be lowercase and trimmed"
                )
        targets = {
            _find("roles.toml", where, by_name, name).id: level
            for name, level in entry.targets.items()
        }
        template = GoalTemplate(
            entry.key, GoalKind(entry.kind), entry.title, entry.aliases, targets
        )
        for name in template.names():
            if name in seen:
                raise CatalogError(
                    f"roles.toml: {where}: '{name}' repeats a goal key, title or alias"
                )
            if _names_a_skill(graph, name):
                raise CatalogError(f"roles.toml: {where}: '{name}' also names a skill")
            seen.add(name)
        templates.append(template)
    return tuple(templates)


def _build_analogues(by_name: Mapping[str, Skill], transfer_toml: str) -> tuple[Analogue, ...]:
    analogues: list[Analogue] = []
    for entry in _read("transfer.toml", TRANSFER, transfer_toml).analogue:
        where = f"analogue {entry.from_} -> {entry.to}"
        source = _find("transfer.toml", where, by_name, entry.from_)
        target = _find("transfer.toml", where, by_name, entry.to)
        if source == target:
            raise CatalogError(f"transfer.toml: {where}: both ends are the same skill")
        if any((a.from_skill, a.to_skill) == (source.id, target.id) for a in analogues):
            raise CatalogError(f"transfer.toml: {where}: the pair is listed twice")
        analogues.append(Analogue(source.id, target.id, entry.discount, entry.note))
    return tuple(analogues)


def build_catalog(graph: SkillGraph, roles_toml: str, transfer_toml: str, version: str) -> Catalog:
    """Validate roles.toml and transfer.toml against the graph, and build the catalog."""
    by_name = {skill.name: skill for skill in graph}
    return Catalog(
        version, _build_goals(graph, by_name, roles_toml), _build_analogues(by_name, transfer_toml)
    )


def _toml_files(directory: Traversable, prefix: str = "") -> Iterator[tuple[str, Traversable]]:
    for entry in directory.iterdir():
        if entry.is_dir():
            yield from _toml_files(entry, f"{prefix}{entry.name}/")
        elif entry.name.endswith(".toml"):
            yield f"{prefix}{entry.name}", entry


def _hash_toml_files(directory: Traversable) -> str:
    digest = hashlib.sha256()
    for path, entry in sorted(_toml_files(directory), key=lambda item: item[0]):
        digest.update(path.encode() + b"\0" + entry.read_bytes() + b"\0")
    return digest.hexdigest()


@functools.cache
def load_graph() -> SkillGraph:
    """Build the packaged skill graph once."""
    data = files("receipts") / "data"
    return build_graph(
        (data / "skills.json").read_text("utf-8"),
        (data / "catalog" / "edges.toml").read_text("utf-8"),
    )


@functools.cache
def load_catalog() -> Catalog:
    """Build the packaged catalog once, versioned by a hash of every TOML file."""
    directory = files("receipts") / "data" / "catalog"
    return build_catalog(
        load_graph(),
        (directory / "roles.toml").read_text("utf-8"),
        (directory / "transfer.toml").read_text("utf-8"),
        _hash_toml_files(directory),
    )
