from receipts.domain.catalog import Catalog
from receipts.domain.path import plan_path
from receipts.domain.skills import SkillGraph
from tests.domain.paths import BARE_CATALOG, make_gap, make_item, make_template


def test_the_first_step_of_a_skill_depends_on_nothing(graph: SkillGraph) -> None:
    path = plan_path(make_gap(make_item(graph, "Docker", 0, 1)), graph, BARE_CATALOG)

    assert path.steps[0].depends_on == ()


def test_a_step_depends_on_the_step_before_it_in_its_skill(graph: SkillGraph) -> None:
    docker = graph.resolve("Docker")
    templates = {
        (docker.id, 1): (make_template(docker, 1, "a"), make_template(docker, 1, "b")),
        (docker.id, 2): (make_template(docker, 2, "c"),),
    }

    path = plan_path(
        make_gap(make_item(graph, "Docker", 0, 2)), graph, Catalog("v1", (), (), templates)
    )

    assert {step.key: step.depends_on for step in path.steps} == {
        "docker:1:a": (),
        "docker:1:b": ("docker:1:a",),
        "docker:2:c": ("docker:1:b",),
    }


def test_a_skill_starting_above_level_1_has_no_step_to_follow(graph: SkillGraph) -> None:
    path = plan_path(make_gap(make_item(graph, "Docker", 1, 2)), graph, BARE_CATALOG)

    assert path.steps[0].depends_on == ()


def test_a_step_depends_on_its_skill_then_on_each_prerequisite_in_the_gap(
    graph: SkillGraph,
) -> None:
    gap = make_gap(make_item(graph, "FastAPI", 0, 3), make_item(graph, "Python", 0, 2))

    path = plan_path(gap, graph, BARE_CATALOG)

    assert {step.key: step.depends_on for step in path.steps if "fastapi" in step.key} == {
        "fastapi:1:practice-l1": ("python:1:practice-l1",),
        "fastapi:2:practice-l2": ("fastapi:1:practice-l1", "python:2:practice-l2"),
        "fastapi:3:practice-l3": ("fastapi:2:practice-l2", "python:2:practice-l2"),
    }


def test_a_prerequisite_the_profile_already_covers_adds_no_dependency(
    graph: SkillGraph,
) -> None:
    gap = make_gap(make_item(graph, "FastAPI", 0, 2), make_item(graph, "Python", 1, 3))

    path = plan_path(gap, graph, BARE_CATALOG)

    assert {step.key: step.depends_on for step in path.steps if "fastapi" in step.key} == {
        "fastapi:1:practice-l1": (),
        "fastapi:2:practice-l2": ("fastapi:1:practice-l1", "python:2:practice-l2"),
    }


def test_a_prerequisite_outside_the_gap_adds_no_dependency(graph: SkillGraph) -> None:
    path = plan_path(make_gap(make_item(graph, "FastAPI", 0, 1)), graph, BARE_CATALOG)

    assert path.steps[0].depends_on == ()


def test_prerequisite_dependencies_follow_the_order_of_the_graph_not_the_gap(
    graph: SkillGraph,
) -> None:
    gap = make_gap(
        make_item(graph, "Next.js", 0, 1),
        make_item(graph, "React.js", 0, 1),
        make_item(graph, "Node.js", 0, 1),
    )

    path = plan_path(gap, graph, BARE_CATALOG)

    assert {step.key: step.depends_on for step in path.steps}["nextjs:1:practice-l1"] == (
        "nodejs:1:practice-l1",
        "reactjs:1:practice-l1",
    )


def test_a_dependency_on_a_prerequisite_is_its_last_step_at_that_level(
    graph: SkillGraph,
) -> None:
    python = graph.resolve("Python")
    templates = {(python.id, 1): (make_template(python, 1, "a"), make_template(python, 1, "b"))}
    gap = make_gap(make_item(graph, "FastAPI", 0, 1), make_item(graph, "Python", 0, 1))

    path = plan_path(gap, graph, Catalog("v1", (), (), templates))

    assert {step.key: step.depends_on for step in path.steps}["fastapi:1:practice-l1"] == (
        "python:1:b",
    )
