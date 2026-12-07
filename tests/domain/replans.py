"""Helper the replan tests share: plan inputs built from skill names."""

from collections.abc import Mapping, Sequence

from receipts.domain.replan import PlanInputs
from receipts.domain.skills import SkillGraph


def make_inputs(
    graph: SkillGraph,
    *,
    goal_key: str = "python-backend",
    goal_title: str = "Python backend engineer",
    targets: Mapping[str, int] | None = None,
    added: Mapping[str, int] | None = None,
    removed: Sequence[str] = (),
    levels: Mapping[str, int] | None = None,
    version: str = "v1",
) -> PlanInputs:
    """Build plan inputs, with skills given by name and every field defaulting to empty."""

    def resolve(by_name: Mapping[str, int] | None) -> dict[int, int]:
        """Turn skill names into ids."""
        return {graph.resolve(name).id: level for name, level in (by_name or {}).items()}

    return PlanInputs(
        goal_key,
        goal_title,
        resolve(targets),
        resolve(added),
        frozenset(graph.resolve(name).id for name in removed),
        resolve(levels),
        version,
    )
