from receipts.domain.catalog import Catalog
from receipts.domain.gap import compute_gap
from receipts.domain.skills import SkillGraph
from tests.domain.gaps import make_goal, make_profile, overrides, rows


def test_items_sort_by_reason_before_target(graph: SkillGraph, catalog: Catalog) -> None:
    goal = make_goal(graph, {"Next.js": 3})

    gap = compute_gap(
        make_profile(graph), goal, graph, catalog, overrides(graph, {"Kubernetes": 1})
    )

    assert [(row[0], row[3]) for row in rows(gap, graph)] == [
        ("Next.js", "goal"),
        ("Kubernetes", "added"),
        ("JavaScript", "prerequisite"),
        ("Node.js", "prerequisite"),
        ("React.js", "prerequisite"),
        ("Docker", "prerequisite"),
    ]
