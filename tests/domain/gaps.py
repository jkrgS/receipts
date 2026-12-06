"""Helpers the gap tests share: goals, profiles and overrides built from skill names."""

from receipts.domain.gap import Gap, GapOverrides
from receipts.domain.profile import Goal, GoalKind, Profile, SkillLevel
from receipts.domain.skills import SkillGraph

NO_OVERRIDES = GapOverrides(added={}, removed=frozenset())

type Row = tuple[str, int, int, str]


def rows(gap: Gap, graph: SkillGraph) -> list[Row]:
    return [(graph[i.skill_id].name, i.current, i.target, i.reason.value) for i in gap.items]


def names(graph: SkillGraph, skill_ids: tuple[int, ...]) -> list[str]:
    return [graph[skill_id].name for skill_id in skill_ids]


def make_goal(graph: SkillGraph, targets: dict[str, int]) -> Goal:
    ids = {graph.resolve(name).id: level for name, level in targets.items()}
    return Goal(GoalKind.PROJECT, "demo", "Demo", ids)


def make_profile(graph: SkillGraph, levels: dict[str, int] | None = None) -> Profile:
    skills = {
        graph.resolve(name).id: SkillLevel(graph.resolve(name).id, level, 1)
        for name, level in (levels or {}).items()
    }
    return Profile(2, "blank", 1, 30, skills, None)


def overrides(
    graph: SkillGraph, added: dict[str, int], removed: tuple[str, ...] = ()
) -> GapOverrides:
    return GapOverrides(
        {graph.resolve(name).id: level for name, level in added.items()},
        frozenset(graph.resolve(name).id for name in removed),
    )
