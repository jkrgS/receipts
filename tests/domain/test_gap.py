import pytest

from receipts.domain.catalog import Catalog
from receipts.domain.gap import Reason, compute_gap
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


def test_mayas_golden_gap(maya: Profile, graph: SkillGraph, catalog: Catalog) -> None:
    assert maya.goal is not None

    gap = compute_gap(maya, maya.goal, graph, catalog, NO_OVERRIDES)

    assert gap.goal == maya.goal
    assert list_rows(gap, graph) == [
        ("FastAPI", 0, 3, "goal"),
        ("Python", 0, 3, "goal"),
        ("REST API", 0, 3, "goal"),
        ("Automation Testing", 0, 2, "goal"),
        ("Docker", 1, 2, "goal"),
        ("PostgreSQL", 0, 2, "goal"),
        ("GitHub Actions", 0, 1, "goal"),
        ("JWT", 0, 1, "goal"),
        ("Redis", 0, 1, "goal"),
    ]
    transfers = {
        graph[item.skill_id].name: (graph[item.transfer.from_skill].name, item.transfer.from_level)
        for item in gap.items
        if item.transfer
    }
    assert transfers == {
        "FastAPI": ("Express.js", 4),
        "Python": ("TypeScript", 4),
        "Automation Testing": ("Jest", 3),
        "PostgreSQL": ("MySQL", 3),
    }
    assert list_names(graph, gap.covered) == ["Git", "SQL"]
    assert gap.removed == ()
    assert gap.warnings == ()
    assert all(item.required_by == () for item in gap.items)


def test_mayas_effective_discounts(maya: Profile, graph: SkillGraph, catalog: Catalog) -> None:
    assert maya.goal is not None

    gap = compute_gap(maya, maya.goal, graph, catalog, NO_OVERRIDES)

    discounts = {graph[i.skill_id].name: i.transfer.discount for i in gap.items if i.transfer}
    assert discounts == pytest.approx(
        {"FastAPI": 0.4025, "Python": 0.2875, "Automation Testing": 0.40, "PostgreSQL": 0.50}
    )
    python = next(item for item in gap.items if graph[item.skill_id].name == "Python")
    assert python.transfer is not None
    assert python.transfer.note.startswith("Typed code, modules and async/await carry over;")


def test_kubernetes_added_and_github_actions_removed(
    maya: Profile, graph: SkillGraph, catalog: Catalog
) -> None:
    assert maya.goal is not None
    changes = make_overrides(graph, {"Kubernetes": 1}, ("GitHub Actions",))

    gap = compute_gap(maya, maya.goal, graph, catalog, changes)

    assert list_rows(gap, graph) == [
        ("FastAPI", 0, 3, "goal"),
        ("Python", 0, 3, "goal"),
        ("REST API", 0, 3, "goal"),
        ("Automation Testing", 0, 2, "goal"),
        ("Docker", 1, 2, "goal"),
        ("PostgreSQL", 0, 2, "goal"),
        ("JWT", 0, 1, "goal"),
        ("Redis", 0, 1, "goal"),
        ("Kubernetes", 0, 1, "added"),
    ]
    assert gap.items[-1].transfer is None
    assert all(item.required_by == () for item in gap.items)
    assert list_names(graph, gap.removed) == ["GitHub Actions"]
    assert gap.warnings == ()


def test_an_item_remembers_the_profile_level(graph: SkillGraph, catalog: Catalog) -> None:
    gap = compute_gap(
        make_profile(graph, {"Docker": 1}),
        make_goal(graph, {"Docker": 3}),
        graph,
        catalog,
        NO_OVERRIDES,
    )

    assert list_rows(gap, graph) == [("Docker", 1, 3, "goal")]


def test_reasons_are_the_lowercase_member_names() -> None:
    assert [reason.value for reason in Reason] == ["goal", "prerequisite", "added"]
