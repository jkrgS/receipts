from receipts.domain.gap import Reason
from receipts.domain.path import plan_path
from receipts.domain.skills import SkillGraph
from tests.domain.paths import BARE_CATALOG, list_keys, make_gap, make_item


def test_a_core_skill_goes_ahead_of_an_extra_even_at_a_higher_level(graph: SkillGraph) -> None:
    gap = make_gap(make_item(graph, "Docker", 0, 1), make_item(graph, "Redis", 0, 3))

    path = plan_path(gap, graph, BARE_CATALOG)

    assert list_keys(path) == [
        "redis:1:practice-l1",
        "redis:2:practice-l2",
        "docker:1:practice-l1",
        "redis:3:practice-l3",
    ]


def test_within_a_wave_the_lower_level_goes_first(graph: SkillGraph) -> None:
    gap = make_gap(make_item(graph, "Redis", 0, 3), make_item(graph, "Docker", 0, 2))

    path = plan_path(gap, graph, BARE_CATALOG)

    assert list_keys(path) == [
        "redis:1:practice-l1",
        "docker:1:practice-l1",
        "redis:2:practice-l2",
        "docker:2:practice-l2",
        "redis:3:practice-l3",
    ]


def test_a_goal_skill_goes_ahead_of_a_prerequisite_with_the_same_wave_and_level(
    graph: SkillGraph,
) -> None:
    gap = make_gap(
        make_item(graph, "Docker", 0, 2, Reason.PREREQUISITE), make_item(graph, "Redis", 0, 2)
    )

    path = plan_path(gap, graph, BARE_CATALOG)

    assert list_keys(path)[:2] == ["redis:1:practice-l1", "docker:1:practice-l1"]


def test_an_added_skill_ranks_with_the_goal_skills(graph: SkillGraph) -> None:
    gap = make_gap(make_item(graph, "Redis", 0, 2), make_item(graph, "Docker", 0, 2, Reason.ADDED))

    path = plan_path(gap, graph, BARE_CATALOG)

    assert list_keys(path)[:2] == ["docker:1:practice-l1", "redis:1:practice-l1"]


def test_a_higher_target_goes_first_when_the_wave_is_the_same(graph: SkillGraph) -> None:
    gap = make_gap(make_item(graph, "Docker", 0, 3), make_item(graph, "Redis", 0, 4))

    path = plan_path(gap, graph, BARE_CATALOG)

    assert list_keys(path)[:2] == ["redis:1:practice-l1", "docker:1:practice-l1"]


def test_names_break_the_last_tie_not_step_keys(graph: SkillGraph) -> None:
    gap = make_gap(make_item(graph, "C++", 0, 1), make_item(graph, "C#", 0, 1))

    path = plan_path(gap, graph, BARE_CATALOG)

    assert list_keys(path) == ["csharp:1:practice-l1", "cpp:1:practice-l1"]


def test_names_are_compared_casefolded(graph: SkillGraph) -> None:
    gap = make_gap(make_item(graph, "Kubernetes", 0, 1), make_item(graph, "jQuery", 0, 1))

    path = plan_path(gap, graph, BARE_CATALOG)

    assert list_keys(path) == ["jquery:1:practice-l1", "kubernetes:1:practice-l1"]


def test_the_order_never_puts_a_step_ahead_of_its_dependencies(graph: SkillGraph) -> None:
    gap = make_gap(make_item(graph, "Python", 0, 3), make_item(graph, "FastAPI", 0, 3))

    path = plan_path(gap, graph, BARE_CATALOG)

    seen = set[str]()
    for step in path.steps:
        assert seen.issuperset(step.depends_on), step.key
        seen.add(step.key)
