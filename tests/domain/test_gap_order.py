from receipts.domain.catalog import Catalog
from receipts.domain.gap import compute_gap
from receipts.domain.skills import Skill, SkillGraph
from tests.domain.gaps import (
    NO_OVERRIDES,
    list_names,
    list_rows,
    make_goal,
    make_overrides,
    make_profile,
)


def test_items_sort_by_reason_before_target(graph: SkillGraph, catalog: Catalog) -> None:
    goal = make_goal(graph, {"Next.js": 3})

    gap = compute_gap(
        make_profile(graph), goal, graph, catalog, make_overrides(graph, {"Kubernetes": 1})
    )

    assert [(row[0], row[3]) for row in list_rows(gap, graph)] == [
        ("Next.js", "goal"),
        ("Kubernetes", "added"),
        ("JavaScript", "prerequisite"),
        ("Node.js", "prerequisite"),
        ("React.js", "prerequisite"),
        ("Docker", "prerequisite"),
    ]


def test_items_with_equal_targets_sort_by_casefolded_name(
    graph: SkillGraph, catalog: Catalog
) -> None:
    goal = make_goal(graph, {"JWT": 1, "Java": 1})

    gap = compute_gap(make_profile(graph), goal, graph, catalog, NO_OVERRIDES)

    assert [row[0] for row in list_rows(gap, graph)] == ["Java", "JWT"]


def test_covered_skills_sort_by_casefolded_name(graph: SkillGraph, catalog: Catalog) -> None:
    goal = make_goal(graph, {"JWT": 1, "Java": 1})

    gap = compute_gap(
        make_profile(graph, {"JWT": 1, "Java": 1}), goal, graph, catalog, NO_OVERRIDES
    )

    assert list_names(graph, gap.covered) == ["Java", "JWT"]


def test_removed_skills_sort_by_casefolded_name(graph: SkillGraph, catalog: Catalog) -> None:
    goal = make_goal(graph, {"JWT": 1, "Java": 1})

    gap = compute_gap(
        make_profile(graph), goal, graph, catalog, make_overrides(graph, {}, ("JWT", "Java"))
    )

    assert list_names(graph, gap.removed) == ["Java", "JWT"]


def test_required_by_sorts_by_casefolded_name() -> None:
    skills = (
        Skill(id=1, name="Base", slug="base", parent_id=None),
        Skill(id=2, name="Zeta", slug="zeta", parent_id=1),
        Skill(id=3, name="alpha", slug="alpha", parent_id=1),
    )
    small = SkillGraph(skills, builds_on={2, 3}, extra={}, aliases={})

    goal = make_goal(small, {"Zeta": 1, "alpha": 1})

    gap = compute_gap(make_profile(small), goal, small, Catalog("test", (), ()), NO_OVERRIDES)

    base = next(item for item in gap.items if small[item.skill_id].name == "Base")
    assert list_names(small, base.required_by) == ["alpha", "Zeta"]
