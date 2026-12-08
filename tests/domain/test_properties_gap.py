"""Properties of the gap (planning spec §4), checked on generated profiles, goals and overrides."""

from hypothesis import given

from receipts.domain.gap import Reason
from tests.domain.strategies import CATALOG, GRAPH, Plan, plans

_REASON_ORDER = (Reason.GOAL, Reason.ADDED, Reason.PREREQUISITE)
_MAX_DISCOUNT = 0.6


@given(plans())
def test_each_item_goes_from_the_profiles_level_to_a_higher_target(plan: Plan) -> None:
    for item in plan.gap.items:
        assert item.current == plan.profile.level(item.skill_id)
        assert item.target > item.current


@given(plans())
def test_no_skill_is_in_two_places(plan: Plan) -> None:
    gap = plan.gap
    placed = [item.skill_id for item in gap.items] + list(gap.covered)

    assert len(placed) == len(set(placed))


@given(plans())
def test_a_removed_skill_is_neither_an_item_nor_covered(plan: Plan) -> None:
    gap = plan.gap
    placed = {item.skill_id for item in gap.items} | set(gap.covered)

    assert not placed & plan.overrides.removed


@given(plans())
def test_each_goal_target_above_the_profile_is_an_item_at_least_that_high(plan: Plan) -> None:
    items = {item.skill_id: item for item in plan.gap.items}
    for skill_id, target in plan.gap.goal.targets.items():
        if skill_id in plan.overrides.removed or target <= plan.profile.level(skill_id):
            continue
        assert items[skill_id].target >= target


@given(plans())
def test_each_prerequisite_is_taught_or_already_known_to_level_two(plan: Plan) -> None:
    items = {item.skill_id: item for item in plan.gap.items}
    for item in plan.gap.items:
        needed = min(2, item.target)
        for prerequisite in GRAPH.prerequisites(item.skill_id):
            if prerequisite.skill_id in plan.overrides.removed:
                continue
            taught = items.get(prerequisite.skill_id)
            if taught is not None:
                assert taught.target >= needed
            else:
                assert prerequisite.skill_id in plan.gap.covered
                assert plan.profile.level(prerequisite.skill_id) >= needed


@given(plans())
def test_the_items_are_in_the_planning_specs_order(plan: Plan) -> None:
    keys = [
        (_REASON_ORDER.index(item.reason), -item.target, GRAPH[item.skill_id].name.casefold())
        for item in plan.gap.items
    ]

    assert keys == sorted(keys)


@given(plans())
def test_a_transfer_comes_from_a_skill_held_at_level_three_or_more(plan: Plan) -> None:
    pairs = {(analogue.from_skill, analogue.to_skill) for analogue in CATALOG.analogues}
    for item in plan.gap.items:
        if (transfer := item.transfer) is None:
            continue
        assert 0 < transfer.discount <= _MAX_DISCOUNT
        assert (transfer.from_skill, item.skill_id) in pairs
        assert transfer.from_level == plan.profile.level(transfer.from_skill) >= 3
