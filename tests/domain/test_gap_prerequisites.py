from receipts.domain.catalog import Catalog
from receipts.domain.gap import compute_gap
from receipts.domain.skills import SkillGraph
from tests.domain.gaps import NO_OVERRIDES, list_names, list_rows, make_goal, make_profile


def test_a_prerequisite_raises_the_target_to_working_level(
    graph: SkillGraph, catalog: Catalog
) -> None:
    goal = make_goal(graph, {"FastAPI": 3})

    gap = compute_gap(make_profile(graph), goal, graph, catalog, NO_OVERRIDES)

    assert list_rows(gap, graph) == [("FastAPI", 0, 3, "goal"), ("Python", 0, 2, "prerequisite")]
    assert list_names(graph, gap.items[1].required_by) == ["FastAPI"]


def test_a_prerequisite_needs_only_the_level_of_a_light_dependent(
    graph: SkillGraph, catalog: Catalog
) -> None:
    goal = make_goal(graph, {"GitHub Actions": 1})

    gap = compute_gap(make_profile(graph), goal, graph, catalog, NO_OVERRIDES)

    assert list_rows(gap, graph) == [
        ("GitHub Actions", 0, 1, "goal"),
        ("Git", 0, 1, "prerequisite"),
    ]


def test_a_prerequisite_that_is_a_goal_target_keeps_its_reason_and_gets_raised(
    graph: SkillGraph, catalog: Catalog
) -> None:
    goal = make_goal(graph, {"FastAPI": 3, "Python": 1})

    gap = compute_gap(make_profile(graph), goal, graph, catalog, NO_OVERRIDES)

    assert list_rows(gap, graph) == [("FastAPI", 0, 3, "goal"), ("Python", 0, 2, "goal")]
    assert gap.items[1].required_by == ()


def test_a_covered_prerequisite_stays_a_target_and_is_listed_as_covered(
    graph: SkillGraph, catalog: Catalog
) -> None:
    goal = make_goal(graph, {"FastAPI": 3})

    gap = compute_gap(make_profile(graph, {"Python": 2}), goal, graph, catalog, NO_OVERRIDES)

    assert list_rows(gap, graph) == [("FastAPI", 0, 3, "goal")]
    assert list_names(graph, gap.covered) == ["Python"]


def test_required_by_lists_every_dependent_by_name(graph: SkillGraph, catalog: Catalog) -> None:
    goal = make_goal(graph, {"FastAPI": 3, "Django": 3, "Pandas": 2})

    gap = compute_gap(make_profile(graph), goal, graph, catalog, NO_OVERRIDES)

    python = next(item for item in gap.items if graph[item.skill_id].name == "Python")
    assert list_names(graph, python.required_by) == ["Django", "FastAPI", "Pandas"]


def test_prerequisites_are_followed_transitively(graph: SkillGraph, catalog: Catalog) -> None:
    # Next.js needs Node.js and React.js, which both need JavaScript.
    goal = make_goal(graph, {"Next.js": 3})

    gap = compute_gap(make_profile(graph), goal, graph, catalog, NO_OVERRIDES)

    assert list_rows(gap, graph) == [
        ("Next.js", 0, 3, "goal"),
        ("JavaScript", 0, 2, "prerequisite"),
        ("Node.js", 0, 2, "prerequisite"),
        ("React.js", 0, 2, "prerequisite"),
    ]
    by_skill = {graph[item.skill_id].name: item for item in gap.items}
    assert list_names(graph, by_skill["JavaScript"].required_by) == ["Node.js", "React.js"]
    assert list_names(graph, by_skill["Node.js"].required_by) == ["Next.js"]


def test_a_raised_target_is_queued_again_so_its_prerequisites_see_it(
    graph: SkillGraph, catalog: Catalog
) -> None:
    # Node.js starts at 1 and gives JavaScript 1; Express.js then raises Node.js to 2.
    goal = make_goal(graph, {"Node.js": 1, "Express.js": 3})

    gap = compute_gap(make_profile(graph), goal, graph, catalog, NO_OVERRIDES)

    assert list_rows(gap, graph) == [
        ("Express.js", 0, 3, "goal"),
        ("Node.js", 0, 2, "goal"),
        ("JavaScript", 0, 2, "prerequisite"),
    ]
