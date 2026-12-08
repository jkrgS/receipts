"""The strategies reach the rare cases that the properties rely on."""

from hypothesis import find

from receipts.domain.gap import Reason
from tests.domain.strategies import GRAPH, Plan, plans


def test_a_removed_prerequisite_gives_a_warning() -> None:
    plan = find(plans(), lambda plan: bool(plan.gap.warnings))

    assert plan.overrides.removed


def test_an_added_skill_gives_an_added_item() -> None:
    find(plans(), lambda plan: any(item.reason is Reason.ADDED for item in plan.gap.items))


def test_a_prerequisite_gives_a_prerequisite_item() -> None:
    find(plans(), lambda plan: any(item.reason is Reason.PREREQUISITE for item in plan.gap.items))


def test_a_profile_can_cover_a_prerequisite() -> None:
    def covers_a_prerequisite(plan: Plan) -> bool:
        return any(
            prerequisite.skill_id in plan.gap.covered
            for item in plan.gap.items
            for prerequisite in GRAPH.prerequisites(item.skill_id)
        )

    find(plans(), covers_a_prerequisite)


def test_a_profile_can_earn_a_transfer() -> None:
    find(plans(), lambda plan: any(item.transfer is not None for item in plan.gap.items))
