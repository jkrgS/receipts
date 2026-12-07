"""Reads the packaged data, validates it, and builds the domain's graph and catalog."""

import functools
import json
import tomllib
from collections.abc import Mapping
from graphlib import CycleError, TopologicalSorter
from importlib.resources import files

from receipts.catalog._read import CatalogError, find_skill, read_file, require_unique
from receipts.catalog._schema import EDGES, ROLES, SKILL_ROWS, TRANSFER
from receipts.catalog._steps import build_steps
from receipts.catalog._version import hash_toml_files
from receipts.domain.catalog import Analogue, Catalog, GoalTemplate
from receipts.domain.profile import GoalKind
from receipts.domain.skills import Prerequisite, Skill, SkillGraph, UnknownSkillError, slug

__all__ = ["CatalogError", "build_catalog", "build_graph", "load_catalog", "load_graph"]


def _read_skills(skills_json: str) -> tuple[Skill, ...]:
    skills = tuple(
        Skill(row.id, row.name, slug(row.name), row.parent_id)
        for row in read_file("skills.json", SKILL_ROWS, json.loads, skills_json)
    )
    require_unique("skills.json", "id", ((skill.id, skill.name) for skill in skills))
    require_unique("skills.json", "name", ((skill.name.casefold(), skill.name) for skill in skills))
    require_unique("skills.json", "slug", ((skill.slug, skill.name) for skill in skills))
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
    edges = read_file("edges.toml", EDGES, tomllib.loads, edges_toml)
    by_name = {skill.name: skill for skill in skills}

    builds_on = [find_skill("edges.toml", "builds_on", by_name, name) for name in edges.builds_on]
    requires: dict[int, set[int]] = {}
    for skill in builds_on:
        if skill.parent_id is None:
            raise CatalogError(f"edges.toml: builds_on: '{skill.name}' has no parent")
        requires[skill.id] = {skill.parent_id}
    extra: dict[int, list[Prerequisite]] = {}
    for edge in edges.extra:
        skill = find_skill("edges.toml", "extra", by_name, edge.skill)
        required = find_skill("edges.toml", "extra", by_name, edge.requires)
        if required.id in requires.setdefault(skill.id, set()):
            raise CatalogError(
                f"edges.toml: extra: '{skill.name}' already requires '{required.name}'"
            )
        requires[skill.id].add(required.id)
        extra.setdefault(skill.id, []).append(Prerequisite(required.id, edge.why))

    taken = {skill.slug for skill in skills} | {skill.name.casefold() for skill in skills}
    aliases: dict[str, int] = {}
    for alias, name in edges.aliases.items():
        if alias != alias.strip().casefold():
            raise CatalogError(f"edges.toml: alias '{alias}' must be lowercase and trimmed")
        if alias in taken:
            raise CatalogError(f"edges.toml: alias '{alias}' is already a skill's slug or name")
        aliases[alias] = find_skill("edges.toml", "aliases", by_name, name).id

    graph = SkillGraph(skills, [skill.id for skill in builds_on], extra, aliases)
    try:
        TopologicalSorter(
            {skill.id: [p.skill_id for p in graph.prerequisites(skill.id)] for skill in graph}
        ).prepare()
    except CycleError as error:
        names = " -> ".join(graph[skill_id].name for skill_id in error.args[1])
        raise CatalogError(f"edges.toml: prerequisites form a cycle: {names}") from error
    return graph


def _is_skill(graph: SkillGraph, text: str) -> bool:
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
    for entry in read_file("roles.toml", ROLES, tomllib.loads, roles_toml).goal:
        where = f"goal '{entry.key}'"
        for alias in entry.aliases:
            if alias != alias.strip().casefold():
                raise CatalogError(
                    f"roles.toml: {where}: alias '{alias}' must be lowercase and trimmed"
                )
        targets = {
            find_skill("roles.toml", where, by_name, name).id: level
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
            if _is_skill(graph, name):
                raise CatalogError(f"roles.toml: {where}: '{name}' also names a skill")
            seen.add(name)
        templates.append(template)
    return tuple(templates)


def _build_analogues(by_name: Mapping[str, Skill], transfer_toml: str) -> tuple[Analogue, ...]:
    analogues: list[Analogue] = []
    pairs = set[tuple[int, int]]()
    for entry in read_file("transfer.toml", TRANSFER, tomllib.loads, transfer_toml).analogue:
        where = f"analogue {entry.from_} -> {entry.to}"
        source = find_skill("transfer.toml", where, by_name, entry.from_)
        target = find_skill("transfer.toml", where, by_name, entry.to)
        if source == target:
            raise CatalogError(f"transfer.toml: {where}: both ends are the same skill")
        if (source.id, target.id) in pairs:
            raise CatalogError(f"transfer.toml: {where}: the pair is listed twice")
        pairs.add((source.id, target.id))
        analogues.append(Analogue(source.id, target.id, entry.discount, entry.note))
    return tuple(analogues)


def build_catalog(
    graph: SkillGraph,
    roles_toml: str,
    transfer_toml: str,
    steps_toml: Mapping[str, str],
    version: str,
) -> Catalog:
    """Validate roles.toml, transfer.toml and the step files against the graph, and build."""
    by_name = {skill.name: skill for skill in graph}
    return Catalog(
        version,
        _build_goals(graph, by_name, roles_toml),
        _build_analogues(by_name, transfer_toml),
        build_steps(by_name, steps_toml),
    )


@functools.cache
def load_graph() -> SkillGraph:
    """Build the packaged skill graph once."""
    data = files("receipts") / "data"
    return build_graph(
        (data / "skills.json").read_text(encoding="utf-8"),
        (data / "catalog" / "edges.toml").read_text(encoding="utf-8"),
    )


@functools.cache
def load_catalog() -> Catalog:
    """Build the packaged catalog once, versioned by a hash of every TOML file."""
    directory = files("receipts") / "data" / "catalog"
    steps = {
        entry.name: entry.read_text(encoding="utf-8")
        for entry in (directory / "steps").iterdir()
        if entry.name.endswith(".toml")
    }
    return build_catalog(
        load_graph(),
        (directory / "roles.toml").read_text(encoding="utf-8"),
        (directory / "transfer.toml").read_text(encoding="utf-8"),
        steps,
        hash_toml_files(directory),
    )
