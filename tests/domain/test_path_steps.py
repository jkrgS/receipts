import pytest

from receipts.domain.catalog import Catalog
from receipts.domain.path import plan_path
from receipts.domain.skills import SkillGraph
from tests.domain.paths import (
    BARE_CATALOG,
    DEMO_GOAL,
    list_keys,
    make_gap,
    make_item,
    make_template,
    make_transfer,
)


def test_a_step_key_joins_the_skill_slug_the_level_and_the_template_key(
    graph: SkillGraph,
) -> None:
    node = graph.resolve("Node.js")
    catalog = Catalog("v1", (), (), {(node.id, 2): (make_template(node, 2, "routes"),)})
    gap = make_gap(make_item(graph, "Node.js", 1, 2), make_item(graph, "REST API", 0, 1))

    path = plan_path(gap, graph, catalog)

    assert sorted(list_keys(path)) == ["nodejs:2:routes", "rest-api:1:practice-l1"]


def test_a_gap_item_gives_one_step_per_level_above_the_current_one(graph: SkillGraph) -> None:
    path = plan_path(make_gap(make_item(graph, "Docker", 1, 3)), graph, BARE_CATALOG)

    assert list_keys(path) == ["docker:2:practice-l2", "docker:3:practice-l3"]


def test_a_level_with_several_templates_gives_a_step_for_each_in_file_order(
    graph: SkillGraph,
) -> None:
    docker = graph.resolve("Docker")
    templates = (make_template(docker, 1, "second"), make_template(docker, 1, "first"))
    catalog = Catalog("v1", (), (), {(docker.id, 1): templates})

    path = plan_path(make_gap(make_item(graph, "Docker", 0, 1)), graph, catalog)

    assert list_keys(path) == ["docker:1:second", "docker:1:first"]
    assert [step.template for step in path.steps] == list(templates)


def test_the_goal_and_total_minutes_come_from_the_gap_and_its_steps(graph: SkillGraph) -> None:
    gap = make_gap(make_item(graph, "Docker", 0, 2))

    path = plan_path(gap, graph, BARE_CATALOG)

    assert path.goal == DEMO_GOAL
    assert path.total_minutes == 60 + 90


def test_an_empty_gap_gives_a_path_without_steps(graph: SkillGraph) -> None:
    path = plan_path(make_gap(), graph, BARE_CATALOG)

    assert (path.goal, path.steps, path.total_minutes) == (DEMO_GOAL, (), 0)


@pytest.mark.parametrize(
    ("template_minutes", "discount", "expected"),
    [
        pytest.param(60, 0.25, 45, id="plain-product"),
        pytest.param(45, 0.5, 22, id="half-rounds-down-to-even"),
        pytest.param(55, 0.5, 28, id="half-rounds-up-to-even"),
        pytest.param(12, 0.5, 10, id="never-below-10"),
        pytest.param(10, 0.5, 10, id="the-floor-is-10"),
    ],
)
def test_transfer_shortens_a_step_by_the_discount_with_a_floor_of_10_minutes(
    graph: SkillGraph, template_minutes: int, discount: float, expected: int
) -> None:
    python = graph.resolve("Python")
    template = make_template(python, 1, "first", template_minutes)
    catalog = Catalog("v1", (), (), {(python.id, 1): (template,)})
    transfer = make_transfer(graph, "TypeScript", 4, discount)
    gap = make_gap(make_item(graph, "Python", 0, 1, transfer=transfer))

    (step,) = plan_path(gap, graph, catalog).steps

    assert (step.minutes, step.transfer) == (expected, transfer)


def test_a_step_without_a_transfer_keeps_the_template_minutes(graph: SkillGraph) -> None:
    gap = make_gap(make_item(graph, "Docker", 0, 2))

    path = plan_path(gap, graph, BARE_CATALOG)

    assert [(step.minutes, step.transfer) for step in path.steps] == [(60, None), (90, None)]


def test_transfer_applies_on_levels_1_and_2_only(graph: SkillGraph) -> None:
    transfer = make_transfer(graph, "TypeScript", 4, 0.5)
    gap = make_gap(make_item(graph, "Python", 0, 3, transfer=transfer))

    path = plan_path(gap, graph, BARE_CATALOG)

    assert [(step.minutes, step.transfer) for step in path.steps] == [
        (30, transfer),
        (45, transfer),
        (120, None),
    ]
