"""The gap between a profile and a goal: what to learn, to which level, and what transfers."""

from collections import deque
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from enum import StrEnum, auto
from functools import partial

from receipts.domain.catalog import Catalog
from receipts.domain.profile import Goal, Profile
from receipts.domain.skills import SkillGraph

_MAX_DISCOUNT = 0.6
_LEVEL_BOOST = {3: 1.0, 4: 1.15, 5: 1.3}
_PREREQUISITE_LEVEL = 2


class Reason(StrEnum):
    """Why a skill is in the gap."""

    GOAL = auto()
    PREREQUISITE = auto()
    ADDED = auto()


_REASON_ORDER = (Reason.GOAL, Reason.ADDED, Reason.PREREQUISITE)


@dataclass(frozen=True, slots=True)
class GapOverrides:
    """Skills the learner added to the goal, with a target level, and skills they removed."""

    added: Mapping[int, int]
    removed: frozenset[int]


@dataclass(frozen=True, slots=True)
class Transfer:
    """The skill that shortens learning another, and by how much."""

    from_skill: int
    from_level: int
    discount: float
    note: str


@dataclass(frozen=True, slots=True)
class GapItem:
    """One skill to learn, from its current level to its target."""

    skill_id: int
    current: int
    target: int
    reason: Reason
    required_by: tuple[int, ...]
    transfer: Transfer | None


@dataclass(frozen=True, slots=True)
class Gap:
    """What stands between a profile and a goal."""

    goal: Goal
    items: tuple[GapItem, ...]
    covered: tuple[int, ...]
    removed: tuple[int, ...]
    warnings: tuple[str, ...]


def _casefold_name(graph: SkillGraph, skill_id: int) -> str:
    """Return the casefolded name that the gap sorts skills by."""
    return graph[skill_id].name.casefold()


def compute_gap(
    profile: Profile, goal: Goal, graph: SkillGraph, catalog: Catalog, overrides: GapOverrides
) -> Gap:
    """Return the skills to learn for a goal, with prerequisites, overrides and transfers."""

    name_key = partial(_casefold_name, graph)
    targets = dict(goal.targets)
    reasons = dict.fromkeys(targets, Reason.GOAL)
    for skill_id, level in overrides.added.items():
        targets[skill_id] = max(targets.get(skill_id, 0), level)
        reasons.setdefault(skill_id, Reason.ADDED)
    removed = {skill_id for skill_id in overrides.removed if skill_id in targets}
    for skill_id in overrides.removed:
        targets.pop(skill_id, None)
        reasons.pop(skill_id, None)
    required_by, warnings, removed_prerequisites = _add_prerequisites(
        targets, reasons, graph, overrides.removed
    )

    items: list[GapItem] = []
    covered: list[int] = []
    for skill_id, target in targets.items():
        current = profile.level(skill_id)
        if target <= current:
            covered.append(skill_id)
            continue
        reason = reasons[skill_id]
        dependents = required_by.get(skill_id, set()) if reason is Reason.PREREQUISITE else set()
        items.append(
            GapItem(
                skill_id,
                current,
                target,
                reason,
                tuple(sorted(dependents, key=name_key)),
                _best_transfer(profile, skill_id, graph, catalog),
            )
        )
    items.sort(
        key=lambda item: (_REASON_ORDER.index(item.reason), -item.target, name_key(item.skill_id))
    )
    return Gap(
        goal,
        tuple(items),
        tuple(sorted(covered, key=name_key)),
        tuple(sorted(removed | removed_prerequisites, key=name_key)),
        tuple(warnings),
    )


def _add_prerequisites(
    targets: dict[int, int],
    reasons: dict[int, Reason],
    graph: SkillGraph,
    removed: Collection[int],
) -> tuple[dict[int, set[int]], list[str], set[int]]:
    """Raise `targets` and `reasons` to include prerequisites, and report who needs whom."""
    required_by: dict[int, set[int]] = {}
    warnings: list[str] = []
    removed_prerequisites: set[int] = set()
    queue = deque(targets)
    while queue:
        skill_id = queue.popleft()
        for prerequisite in graph.prerequisites(skill_id):
            prerequisite_id = prerequisite.skill_id
            if prerequisite_id in removed:
                removed_prerequisites.add(prerequisite_id)
                warning = (
                    f"You removed {graph[prerequisite_id].name}, "
                    f"which {graph[skill_id].name} builds on."
                )
                if warning not in warnings:
                    warnings.append(warning)
                continue
            required_by.setdefault(prerequisite_id, set()).add(skill_id)
            need = min(_PREREQUISITE_LEVEL, targets[skill_id])
            if need > targets.get(prerequisite_id, 0):
                targets[prerequisite_id] = need
                reasons.setdefault(prerequisite_id, Reason.PREREQUISITE)
                queue.append(prerequisite_id)
    return required_by, warnings, removed_prerequisites


def _best_transfer(
    profile: Profile, skill_id: int, graph: SkillGraph, catalog: Catalog
) -> Transfer | None:
    """Return the analogue from a skill the profile knows at level 3 or more, if any."""
    options = [
        Transfer(
            analogue.from_skill,
            level,
            min(_MAX_DISCOUNT, analogue.discount * _LEVEL_BOOST[level]),
            analogue.note,
        )
        for analogue in catalog.analogues
        if analogue.to_skill == skill_id
        and (level := profile.level(analogue.from_skill)) in _LEVEL_BOOST
    ]
    return min(
        options,
        key=lambda option: (-option.discount, _casefold_name(graph, option.from_skill)),
        default=None,
    )
