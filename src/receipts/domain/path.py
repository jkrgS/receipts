"""The learning path: a gap turned into ordered steps, each with its dependencies."""

import heapq
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from graphlib import TopologicalSorter

from receipts.domain.catalog import Catalog, StepTemplate
from receipts.domain.gap import Gap, GapItem, Reason, Transfer
from receipts.domain.profile import Goal
from receipts.domain.skills import SkillGraph
from receipts.errors import ReceiptsError

_TRANSFER_LEVELS = (1, 2)
_MIN_MINUTES = 10
_CORE_TARGET = 3


@dataclass(frozen=True, slots=True)
class Step:
    """One template of one skill and level, sized for the learner and tied to its foundations."""

    key: str
    template: StepTemplate
    minutes: int
    transfer: Transfer | None
    depends_on: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class LearningPath:
    """The steps that take a learner to a goal, in the order to do them."""

    goal: Goal
    steps: tuple[Step, ...]

    @property
    def total_minutes(self) -> int:
        """Return the minutes of every step added up."""
        return sum(step.minutes for step in self.steps)


@dataclass(frozen=True, slots=True)
class _Planned:
    """A template picked for a gap item, before its dependencies and its place are known."""

    key: str
    item: GapItem
    template: StepTemplate


type _OrderKey = tuple[int, int, int, int, str]


def plan_path(gap: Gap, graph: SkillGraph, catalog: Catalog) -> LearningPath:
    """Return the steps of a gap, core skills first and every skill after its foundations."""
    planned = _expand(gap, graph, catalog)
    steps = _link(planned, gap, graph)
    order = {plan.key: _make_order_key(plan, graph) for plan in planned}
    return LearningPath(gap.goal, tuple(_sort(steps, order)))


def _expand(gap: Gap, graph: SkillGraph, catalog: Catalog) -> list[_Planned]:
    """Pick every template of every level a gap item still needs, in the gap's order."""
    planned: list[_Planned] = []
    for item in gap.items:
        skill = graph[item.skill_id]
        for level in range(item.current + 1, item.target + 1):
            for template in catalog.templates(skill, level):
                planned.append(_Planned(f"{skill.slug}:{level}:{template.key}", item, template))
    return planned


def _link(planned: Sequence[_Planned], gap: Gap, graph: SkillGraph) -> dict[str, Step]:
    """Build the steps with their sizes and dependencies: the skill's own run, then foundations."""
    last_keys = {(plan.item.skill_id, plan.template.level): plan.key for plan in planned}
    items = {item.skill_id: item for item in gap.items}
    steps: dict[str, Step] = {}
    previous: dict[int, str] = {}
    for plan in planned:
        skill_id, level = plan.item.skill_id, plan.template.level
        depends_on = [previous[skill_id]] if skill_id in previous else []
        for prerequisite in graph.prerequisites(skill_id):
            required = items.get(prerequisite.skill_id)
            if required is not None and (needed := min(level, required.target)) > required.current:
                depends_on.append(last_keys[required.skill_id, needed])
        transfer = plan.item.transfer if level in _TRANSFER_LEVELS else None
        steps[plan.key] = Step(
            plan.key, plan.template, _size(plan.template, transfer), transfer, tuple(depends_on)
        )
        previous[skill_id] = plan.key
    return steps


def _size(template: StepTemplate, transfer: Transfer | None) -> int:
    """Return the template's minutes, cut by the transfer's discount but never below the floor."""
    if transfer is None:
        return template.minutes
    return max(_MIN_MINUTES, round(template.minutes * (1 - transfer.discount)))


def _make_order_key(plan: _Planned, graph: SkillGraph) -> _OrderKey:
    """Return the heap key: wave, level, reason rank, descending target and name."""
    item, level = plan.item, plan.template.level
    wave = level + _CORE_TARGET - min(item.target, _CORE_TARGET)
    reason_rank = 1 if item.reason is Reason.PREREQUISITE else 0
    name = graph[item.skill_id].name.casefold()
    return (wave, level, reason_rank, -item.target, name)


def _sort(steps: Mapping[str, Step], order: Mapping[str, _OrderKey]) -> list[Step]:
    """Order steps by their dependencies, taking the smallest heap key among the ready ones."""
    sorter = TopologicalSorter({key: step.depends_on for key, step in steps.items()})
    sorter.prepare()
    ready: list[tuple[_OrderKey, str]] = []
    ordered: list[Step] = []
    while sorter.is_active():
        for key in sorter.get_ready():
            heapq.heappush(ready, (order[key], key))
        _, key = heapq.heappop(ready)
        ordered.append(steps[key])
        sorter.done(key)
    return ordered


def describe_skill(step: Step, graph: SkillGraph) -> str:
    """Return a step's skill and level, as `Python 1`."""
    return f"{graph[step.template.skill_id].name} {step.template.level}"


def describe_step(step: Step, graph: SkillGraph) -> str:
    """Return a step's title with its skill and level, as `Typed functions (Python 1)`."""
    return f"{step.template.title} ({describe_skill(step, graph)})"


def find_step(path: LearningPath, text: str) -> Step:
    """Return the step that `text` names: its 1-based position, a key, or the start of one."""
    text = text.strip()
    keys = [step.key for step in path.steps]
    if text.isdecimal():
        position = int(text)
        if not 1 <= position <= len(keys):
            raise ReceiptsError(
                f"Step {position} is not in the path.", "Run receipts path to see its steps."
            )
        return path.steps[position - 1]
    folded = text.casefold()
    if folded in keys:
        return path.steps[keys.index(folded)]
    matches = [key for key in keys if key.startswith(folded)] if folded else []
    if not matches:
        raise ReceiptsError(
            f"No step matches '{text}'.",
            "Use a step's number from receipts path, or the start of its key, such as fastapi:1.",
        )
    if len(matches) > 1:
        raise ReceiptsError(
            f"'{text}' matches {len(matches)} steps: {', '.join(matches)}.", "Type more of the key."
        )
    return path.steps[keys.index(matches[0])]
