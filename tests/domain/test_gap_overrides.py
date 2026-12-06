from receipts.domain.catalog import Catalog
from receipts.domain.gap import compute_gap
from receipts.domain.profile import Profile
from receipts.domain.skills import SkillGraph
from tests.domain.gaps import (
    NO_OVERRIDES,
    list_names,
    list_rows,
    make_goal,
    make_overrides,
    make_profile,
)


def test_an_added_skill_raises_a_goal_target_but_keeps_the_goal_reason(
    graph: SkillGraph, catalog: Catalog
) -> None:
    goal = make_goal(graph, {"Redis": 1, "Docker": 2})

    gap = compute_gap(
        make_profile(graph), goal, graph, catalog, make_overrides(graph, {"Redis": 3, "Docker": 1})
    )

    assert list_rows(gap, graph) == [("Redis", 0, 3, "goal"), ("Docker", 0, 2, "goal")]


def test_an_added_skill_that_a_prerequisite_raises_keeps_the_added_reason(
    graph: SkillGraph, catalog: Catalog
) -> None:
    goal = make_goal(graph, {"FastAPI": 3})

    gap = compute_gap(
        make_profile(graph), goal, graph, catalog, make_overrides(graph, {"Python": 1})
    )

    assert list_rows(gap, graph) == [("FastAPI", 0, 3, "goal"), ("Python", 0, 2, "added")]
    assert gap.items[1].required_by == ()


def test_removing_a_skill_the_goal_never_names_changes_nothing(
    maya: Profile, graph: SkillGraph, catalog: Catalog
) -> None:
    assert maya.goal is not None

    gap = compute_gap(maya, maya.goal, graph, catalog, make_overrides(graph, {}, ("Kubernetes",)))

    assert gap == compute_gap(maya, maya.goal, graph, catalog, NO_OVERRIDES)


def test_removing_a_prerequisite_warns_and_lists_it_as_removed(
    maya: Profile, graph: SkillGraph, catalog: Catalog
) -> None:
    assert maya.goal is not None
    changes = make_overrides(graph, {}, ("Python", "Docker"))

    gap = compute_gap(maya, maya.goal, graph, catalog, changes)

    assert "Python" not in [row[0] for row in list_rows(gap, graph)]
    assert ("FastAPI", 0, 3, "goal") in list_rows(gap, graph)
    assert list_names(graph, gap.removed) == ["Docker", "Python"]
    assert gap.warnings == ("You removed Python, which FastAPI builds on.",)


def test_a_removed_prerequisite_that_the_goal_does_not_name_is_still_removed(
    graph: SkillGraph, catalog: Catalog
) -> None:
    goal = make_goal(graph, {"FastAPI": 3})

    gap = compute_gap(
        make_profile(graph), goal, graph, catalog, make_overrides(graph, {}, ("Python",))
    )

    assert list_rows(gap, graph) == [("FastAPI", 0, 3, "goal")]
    assert list_names(graph, gap.removed) == ["Python"]
    assert gap.warnings == ("You removed Python, which FastAPI builds on.",)


def test_a_warning_is_not_repeated_when_a_skill_is_processed_twice(
    graph: SkillGraph, catalog: Catalog
) -> None:
    # Express.js raises Node.js to 2, so Node.js is queued again and meets JavaScript twice.
    goal = make_goal(graph, {"Node.js": 1, "Express.js": 3})

    gap = compute_gap(
        make_profile(graph), goal, graph, catalog, make_overrides(graph, {}, ("JavaScript",))
    )

    assert gap.warnings == ("You removed JavaScript, which Node.js builds on.",)
    assert list_names(graph, gap.removed) == ["JavaScript"]
