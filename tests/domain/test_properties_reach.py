"""The strategies reach, within the properties' own 100 examples, the rare cases they rely on."""

from collections.abc import Callable

from hypothesis import find, settings

from receipts.domain.gap import Reason
from tests.domain.strategies import GRAPH, Plan, plans

_BUDGET = settings(max_examples=100)


def _reach(condition: Callable[[Plan], bool]) -> Plan:
    return find(plans(), condition, settings=_BUDGET)


def test_a_removed_prerequisite_gives_a_warning() -> None:
    plan = _reach(lambda plan: bool(plan.gap.warnings))

    assert plan.overrides.removed


def test_an_added_skill_gives_an_added_item() -> None:
    _reach(lambda plan: any(item.reason is Reason.ADDED for item in plan.gap.items))


def test_a_prerequisite_gives_a_prerequisite_item() -> None:
    _reach(lambda plan: any(item.reason is Reason.PREREQUISITE for item in plan.gap.items))


def test_a_profile_can_cover_a_prerequisite() -> None:
    _reach(
        lambda plan: any(
            prerequisite.skill_id in plan.gap.covered
            for item in plan.gap.items
            for prerequisite in GRAPH.prerequisites(item.skill_id)
        )
    )


def test_a_covered_skill_can_have_a_prerequisite() -> None:
    _reach(lambda plan: any(GRAPH.prerequisites(skill_id) for skill_id in plan.gap.covered))


def test_a_profile_can_earn_a_transfer() -> None:
    _reach(lambda plan: any(item.transfer is not None for item in plan.gap.items))
