"""Properties of the gap (planning spec §4), checked on generated profiles, goals and overrides."""

from hypothesis import given

from receipts.domain.gap import Reason
from tests.domain.oracles import expect_required_by, expect_targets, expect_transfer
from tests.domain.strategies import GRAPH, Plan, plans

_REASON_ORDER = (Reason.GOAL, Reason.ADDED, Reason.PREREQUISITE)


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
def test_each_goal_target_and_added_level_above_the_profile_is_an_item_that_high(
    plan: Plan,
) -> None:
    items = {item.skill_id: item for item in plan.gap.items}
    wanted = [*plan.gap.goal.targets.items(), *plan.overrides.added.items()]
    for skill_id, level in wanted:
        if skill_id in plan.overrides.removed or level <= plan.profile.level(skill_id):
            continue
        assert items[skill_id].target >= level


@given(plans())
def test_each_items_target_is_exactly_the_one_the_work_queue_gives(plan: Plan) -> None:
    targets = expect_targets(plan.gap.goal, plan.overrides)

    assert {item.skill_id: item.target for item in plan.gap.items} == {
        skill_id: target
        for skill_id, target in targets.items()
        if target > plan.profile.level(skill_id)
    }
    assert set(plan.gap.covered) == {
        skill_id for skill_id, target in targets.items() if target <= plan.profile.level(skill_id)
    }


@given(plans())
def test_only_a_prerequisite_item_lists_the_targets_that_need_it(plan: Plan) -> None:
    targets = expect_targets(plan.gap.goal, plan.overrides)
    for item in plan.gap.items:
        expected = (
            expect_required_by(targets, item.skill_id) if item.reason is Reason.PREREQUISITE else ()
        )
        assert item.required_by == expected


@given(plans())
def test_an_items_reason_is_goal_then_added_then_prerequisite(plan: Plan) -> None:
    for item in plan.gap.items:
        if item.skill_id in plan.gap.goal.targets:
            assert item.reason is Reason.GOAL
        elif item.skill_id in plan.overrides.added:
            assert item.reason is Reason.ADDED
        else:
            assert item.reason is Reason.PREREQUISITE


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
def test_each_prerequisite_of_a_covered_skill_is_an_item_or_covered(plan: Plan) -> None:
    placed = {item.skill_id for item in plan.gap.items} | set(plan.gap.covered)
    for skill_id in plan.gap.covered:
        for prerequisite in GRAPH.prerequisites(skill_id):
            assert (
                prerequisite.skill_id in plan.overrides.removed or prerequisite.skill_id in placed
            )


@given(plans())
def test_the_items_are_in_the_planning_specs_order(plan: Plan) -> None:
    keys = [
        (_REASON_ORDER.index(item.reason), -item.target, GRAPH[item.skill_id].name.casefold())
        for item in plan.gap.items
    ]

    assert keys == sorted(keys)


@given(plans())
def test_an_items_transfer_is_the_best_one_the_profile_earns_or_none(plan: Plan) -> None:
    for item in plan.gap.items:
        assert item.transfer == expect_transfer(plan.profile, item.skill_id)
