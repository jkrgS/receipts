"""Helpers the path tests share: gaps and templates built from skill names, and path summaries."""

from receipts.domain.catalog import Catalog, StepTemplate
from receipts.domain.gap import Gap, GapItem, Reason, Transfer
from receipts.domain.path import LearningPath
from receipts.domain.profile import Goal, GoalKind
from receipts.domain.skills import Skill, SkillGraph

# The discount is a float, or a pytest.approx of one.
type TransferRow = tuple[str, int, object]
type Row = tuple[str, int, TransferRow | None, tuple[int, ...]]

BARE_CATALOG = Catalog("v1", (), ())
DEMO_GOAL = Goal(GoalKind.PROJECT, "demo", "Demo", {})


def make_item(
    graph: SkillGraph,
    name: str,
    current: int,
    target: int,
    reason: Reason = Reason.GOAL,
    transfer: Transfer | None = None,
) -> GapItem:
    """Build a gap item for the named skill, with no dependents."""
    return GapItem(graph.resolve(name).id, current, target, reason, (), transfer)


def make_gap(*items: GapItem) -> Gap:
    """Build a gap of the given items, in the given order."""
    return Gap(DEMO_GOAL, items, (), (), ())


def make_transfer(graph: SkillGraph, name: str, level: int, discount: float) -> Transfer:
    """Build a transfer from the named skill."""
    return Transfer(graph.resolve(name).id, level, discount, "Carries over.")


def make_template(skill: Skill, level: int, key: str, minutes: int = 30) -> StepTemplate:
    """Build a curated template with placeholder text."""
    return StepTemplate(
        skill.id, level, key, key.title(), "Do it.", "Build it.", minutes, ("a", "b", "c"), (), True
    )


def list_keys(path: LearningPath) -> list[str]:
    """Return the step keys of the path, in order."""
    return [step.key for step in path.steps]


def summarize_path(path: LearningPath, graph: SkillGraph) -> list[Row]:
    """Describe each step as (key, minutes, transfer, row numbers of its dependencies)."""
    numbers = {step.key: number for number, step in enumerate(path.steps, 1)}
    return [
        (
            step.key,
            step.minutes,
            (graph[step.transfer.from_skill].name, step.transfer.from_level, step.transfer.discount)
            if step.transfer
            else None,
            tuple(numbers[key] for key in step.depends_on),
        )
        for step in path.steps
    ]
