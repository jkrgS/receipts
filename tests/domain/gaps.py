"""Helpers the gap tests share: goals, profiles and overrides built from skill names."""

from receipts.domain.gap import Gap, GapOverrides
from receipts.domain.profile import Goal, GoalKind, Profile, SkillLevel
from receipts.domain.skills import SkillGraph

NO_OVERRIDES = GapOverrides(added={}, removed=frozenset())

type Row = tuple[str, int, int, str]


def list_rows(gap: Gap, graph: SkillGraph) -> list[Row]:
    """Describe each gap item as (name, current, target, reason)."""
    return [(graph[i.skill_id].name, i.current, i.target, i.reason.value) for i in gap.items]


def list_names(graph: SkillGraph, skill_ids: tuple[int, ...]) -> list[str]:
    """Return the names of the skills, in the order given."""
    return [graph[skill_id].name for skill_id in skill_ids]


def make_goal(graph: SkillGraph, targets: dict[str, int]) -> Goal:
    """Build a goal from target levels keyed by skill name."""
    ids = {graph.resolve(name).id: level for name, level in targets.items()}
    return Goal(GoalKind.PROJECT, "demo", "Demo", ids)


def make_profile(graph: SkillGraph, levels: dict[str, int] | None = None) -> Profile:
    """Build a profile that knows the named skills at the given levels."""
    skills: dict[int, SkillLevel] = {}
    for name, level in (levels or {}).items():
        skill_id = graph.resolve(name).id
        skills[skill_id] = SkillLevel(skill_id, level, 1)
    return Profile(2, "blank", 1, 30, skills, None)


def make_overrides(
    graph: SkillGraph, added: dict[str, int], removed: tuple[str, ...] = ()
) -> GapOverrides:
    """Build gap overrides from skill names."""
    return GapOverrides(
        {graph.resolve(name).id: level for name, level in added.items()},
        frozenset(graph.resolve(name).id for name in removed),
    )
