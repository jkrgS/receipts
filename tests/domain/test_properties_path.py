"""Properties of the path (planning spec §5), checked on generated profiles, goals and overrides."""

import dataclasses

from hypothesis import given
from hypothesis import strategies as st

from receipts.domain.path import plan_path
from tests.domain.oracles import expect_dependencies
from tests.domain.strategies import CATALOG, GRAPH, Plan, plans


@given(plans())
def test_step_keys_are_unique(plan: Plan) -> None:
    keys = [step.key for step in plan.path.steps]

    assert len(keys) == len(set(keys))


@given(plans())
def test_each_step_depends_only_on_earlier_steps(plan: Plan) -> None:
    earlier: set[str] = set()
    for step in plan.path.steps:
        assert earlier.issuperset(step.depends_on)
        earlier.add(step.key)


@given(plans())
def test_each_steps_dependencies_are_exactly_the_ones_the_planning_spec_lists(plan: Plan) -> None:
    held = {step.key: step.depends_on for step in plan.path.steps}

    assert held == expect_dependencies(plan.gap)


@given(plans())
def test_each_item_has_steps_at_every_level_it_needs_and_no_other_skill_has_any(plan: Plan) -> None:
    taught = {(step.template.skill_id, step.template.level) for step in plan.path.steps}
    needed = {
        (item.skill_id, level)
        for item in plan.gap.items
        for level in range(item.current + 1, item.target + 1)
    }

    assert taught == needed


@given(plans())
def test_a_transfer_shortens_only_the_first_two_levels(plan: Plan) -> None:
    items = {item.skill_id: item for item in plan.gap.items}
    for step in plan.path.steps:
        item, level = items[step.template.skill_id], step.template.level
        if step.transfer is None:
            assert step.minutes == step.template.minutes
            assert level > 2 or item.transfer is None
        else:
            assert level in (1, 2)
            assert step.transfer is item.transfer
            discounted = round(step.template.minutes * (1 - step.transfer.discount))
            assert step.minutes == max(10, discounted)


@given(plans(), st.data())
def test_the_path_ignores_the_order_of_the_gaps_items(plan: Plan, data: st.DataObject) -> None:
    shuffled = data.draw(st.permutations(plan.gap.items))
    reordered = dataclasses.replace(plan.gap, items=tuple(shuffled))

    assert plan_path(reordered, GRAPH, CATALOG) == plan.path
