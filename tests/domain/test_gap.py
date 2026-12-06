from dataclasses import replace

import pytest

from receipts.domain.catalog import Analogue, Catalog
from receipts.domain.gap import Gap, GapOverrides, Reason, Transfer, compute_gap
from receipts.domain.profile import Goal, GoalKind, Profile, SkillLevel
from receipts.domain.skills import SkillGraph

NO_OVERRIDES = GapOverrides(added={}, removed=frozenset())

type Row = tuple[str, int, int, str]


def rows(gap: Gap, graph: SkillGraph) -> list[Row]:
    return [(graph[i.skill_id].name, i.current, i.target, i.reason.value) for i in gap.items]


def names(graph: SkillGraph, skill_ids: tuple[int, ...]) -> list[str]:
    return [graph[skill_id].name for skill_id in skill_ids]


def make_goal(graph: SkillGraph, targets: dict[str, int]) -> Goal:
    ids = {graph.resolve(name).id: level for name, level in targets.items()}
    return Goal(GoalKind.PROJECT, "demo", "Demo", ids)


def make_profile(graph: SkillGraph, levels: dict[str, int] | None = None) -> Profile:
    skills = {
        graph.resolve(name).id: SkillLevel(graph.resolve(name).id, level, 1)
        for name, level in (levels or {}).items()
    }
    return Profile(2, "blank", 1, 30, skills, None)


def overrides(
    graph: SkillGraph, added: dict[str, int], removed: tuple[str, ...] = ()
) -> GapOverrides:
    return GapOverrides(
        {graph.resolve(name).id: level for name, level in added.items()},
        frozenset(graph.resolve(name).id for name in removed),
    )


def test_mayas_golden_gap(maya: Profile, graph: SkillGraph, catalog: Catalog) -> None:
    assert maya.goal is not None

    gap = compute_gap(maya, maya.goal, graph, catalog, NO_OVERRIDES)

    assert gap.goal == maya.goal
    assert rows(gap, graph) == [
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
    assert names(graph, gap.covered) == ["Git", "SQL"]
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
    changes = overrides(graph, {"Kubernetes": 1}, ("GitHub Actions",))

    gap = compute_gap(maya, maya.goal, graph, catalog, changes)

    assert rows(gap, graph) == [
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
    assert names(graph, gap.removed) == ["GitHub Actions"]
    assert gap.warnings == ()


def test_an_added_skill_raises_a_goal_target_but_keeps_the_goal_reason(
    graph: SkillGraph, catalog: Catalog
) -> None:
    goal = make_goal(graph, {"Redis": 1, "Docker": 2})

    gap = compute_gap(
        make_profile(graph), goal, graph, catalog, overrides(graph, {"Redis": 3, "Docker": 1})
    )

    assert rows(gap, graph) == [("Redis", 0, 3, "goal"), ("Docker", 0, 2, "goal")]


def test_an_added_skill_that_a_prerequisite_raises_keeps_the_added_reason(
    graph: SkillGraph, catalog: Catalog
) -> None:
    goal = make_goal(graph, {"FastAPI": 3})

    gap = compute_gap(make_profile(graph), goal, graph, catalog, overrides(graph, {"Python": 1}))

    assert rows(gap, graph) == [("FastAPI", 0, 3, "goal"), ("Python", 0, 2, "added")]
    assert gap.items[1].required_by == ()


def test_removing_a_skill_the_goal_never_names_changes_nothing(
    maya: Profile, graph: SkillGraph, catalog: Catalog
) -> None:
    assert maya.goal is not None

    gap = compute_gap(maya, maya.goal, graph, catalog, overrides(graph, {}, ("Kubernetes",)))

    assert gap == compute_gap(maya, maya.goal, graph, catalog, NO_OVERRIDES)


def test_removing_a_prerequisite_warns_and_lists_it_as_removed(
    maya: Profile, graph: SkillGraph, catalog: Catalog
) -> None:
    assert maya.goal is not None
    changes = overrides(graph, {}, ("Python", "Docker"))

    gap = compute_gap(maya, maya.goal, graph, catalog, changes)

    assert "Python" not in [row[0] for row in rows(gap, graph)]
    assert ("FastAPI", 0, 3, "goal") in rows(gap, graph)
    assert names(graph, gap.removed) == ["Docker", "Python"]
    assert gap.warnings == ("You removed Python, which FastAPI builds on.",)


def test_a_removed_prerequisite_that_the_goal_does_not_name_is_still_removed(
    graph: SkillGraph, catalog: Catalog
) -> None:
    goal = make_goal(graph, {"FastAPI": 3})

    gap = compute_gap(make_profile(graph), goal, graph, catalog, overrides(graph, {}, ("Python",)))

    assert rows(gap, graph) == [("FastAPI", 0, 3, "goal")]
    assert names(graph, gap.removed) == ["Python"]
    assert gap.warnings == ("You removed Python, which FastAPI builds on.",)


def test_a_warning_is_not_repeated_when_a_skill_is_processed_twice(
    graph: SkillGraph, catalog: Catalog
) -> None:
    # Express.js raises Node.js to 2, so Node.js is queued again and meets JavaScript twice.
    goal = make_goal(graph, {"Node.js": 1, "Express.js": 3})

    gap = compute_gap(
        make_profile(graph), goal, graph, catalog, overrides(graph, {}, ("JavaScript",))
    )

    assert gap.warnings == ("You removed JavaScript, which Node.js builds on.",)
    assert names(graph, gap.removed) == ["JavaScript"]


def test_a_prerequisite_raises_the_target_to_working_level(
    graph: SkillGraph, catalog: Catalog
) -> None:
    goal = make_goal(graph, {"FastAPI": 3})

    gap = compute_gap(make_profile(graph), goal, graph, catalog, NO_OVERRIDES)

    assert rows(gap, graph) == [("FastAPI", 0, 3, "goal"), ("Python", 0, 2, "prerequisite")]
    assert names(graph, gap.items[1].required_by) == ["FastAPI"]


def test_a_prerequisite_needs_only_the_level_of_a_light_dependent(
    graph: SkillGraph, catalog: Catalog
) -> None:
    goal = make_goal(graph, {"GitHub Actions": 1})

    gap = compute_gap(make_profile(graph), goal, graph, catalog, NO_OVERRIDES)

    assert rows(gap, graph) == [("GitHub Actions", 0, 1, "goal"), ("Git", 0, 1, "prerequisite")]


def test_a_prerequisite_that_is_a_goal_target_keeps_its_reason_and_gets_raised(
    graph: SkillGraph, catalog: Catalog
) -> None:
    goal = make_goal(graph, {"FastAPI": 3, "Python": 1})

    gap = compute_gap(make_profile(graph), goal, graph, catalog, NO_OVERRIDES)

    assert rows(gap, graph) == [("FastAPI", 0, 3, "goal"), ("Python", 0, 2, "goal")]
    assert gap.items[1].required_by == ()


def test_a_covered_prerequisite_stays_a_target_and_is_listed_as_covered(
    graph: SkillGraph, catalog: Catalog
) -> None:
    goal = make_goal(graph, {"FastAPI": 3})

    gap = compute_gap(make_profile(graph, {"Python": 2}), goal, graph, catalog, NO_OVERRIDES)

    assert rows(gap, graph) == [("FastAPI", 0, 3, "goal")]
    assert names(graph, gap.covered) == ["Python"]


def test_required_by_lists_every_dependent_by_name(graph: SkillGraph, catalog: Catalog) -> None:
    goal = make_goal(graph, {"FastAPI": 3, "Django": 3, "Pandas": 2})

    gap = compute_gap(make_profile(graph), goal, graph, catalog, NO_OVERRIDES)

    python = next(item for item in gap.items if graph[item.skill_id].name == "Python")
    assert names(graph, python.required_by) == ["Django", "FastAPI", "Pandas"]


def test_prerequisites_are_followed_transitively(graph: SkillGraph, catalog: Catalog) -> None:
    # Next.js needs Node.js and React.js, which both need JavaScript.
    goal = make_goal(graph, {"Next.js": 3})

    gap = compute_gap(make_profile(graph), goal, graph, catalog, NO_OVERRIDES)

    assert rows(gap, graph) == [
        ("Next.js", 0, 3, "goal"),
        ("JavaScript", 0, 2, "prerequisite"),
        ("Node.js", 0, 2, "prerequisite"),
        ("React.js", 0, 2, "prerequisite"),
    ]
    by_skill = {graph[item.skill_id].name: item for item in gap.items}
    assert names(graph, by_skill["JavaScript"].required_by) == ["Node.js", "React.js"]
    assert names(graph, by_skill["Node.js"].required_by) == ["Next.js"]


def test_a_raised_target_is_queued_again_so_its_prerequisites_see_it(
    graph: SkillGraph, catalog: Catalog
) -> None:
    # Node.js starts at 1 and gives JavaScript 1; Express.js then raises Node.js to 2.
    goal = make_goal(graph, {"Node.js": 1, "Express.js": 3})

    gap = compute_gap(make_profile(graph), goal, graph, catalog, NO_OVERRIDES)

    assert rows(gap, graph) == [
        ("Express.js", 0, 3, "goal"),
        ("Node.js", 0, 2, "goal"),
        ("JavaScript", 0, 2, "prerequisite"),
    ]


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


def test_an_item_remembers_the_profile_level(graph: SkillGraph, catalog: Catalog) -> None:
    gap = compute_gap(
        make_profile(graph, {"Docker": 1}),
        make_goal(graph, {"Docker": 3}),
        graph,
        catalog,
        NO_OVERRIDES,
    )

    assert rows(gap, graph) == [("Docker", 1, 3, "goal")]


def transfer_catalog(
    graph: SkillGraph, catalog: Catalog, *pairs: tuple[str, str, float]
) -> Catalog:
    analogues = tuple(
        Analogue(graph.resolve(a).id, graph.resolve(b).id, discount, f"{a} to {b}")
        for a, b, discount in pairs
    )
    return replace(catalog, analogues=analogues)


def transfer_for(
    graph: SkillGraph, catalog: Catalog, levels: dict[str, int], target: str
) -> Transfer | None:
    goal = make_goal(graph, {target: 3})
    gap = compute_gap(make_profile(graph, levels), goal, graph, catalog, NO_OVERRIDES)
    return gap.items[0].transfer


@pytest.mark.parametrize(
    ("level", "expected"), [(3, 0.35), (4, 0.4025), (5, 0.455)], ids=["L3", "L4", "L5"]
)
def test_the_source_level_scales_the_discount(
    graph: SkillGraph, catalog: Catalog, level: int, expected: float
) -> None:
    scaled = transfer_catalog(graph, catalog, ("Express.js", "FastAPI", 0.35))

    transfer = transfer_for(graph, scaled, {"Express.js": level}, "FastAPI")

    assert transfer is not None
    assert transfer.from_skill == graph.resolve("Express.js").id
    assert transfer.from_level == level
    assert transfer.discount == pytest.approx(expected)
    assert transfer.note == "Express.js to FastAPI"


@pytest.mark.parametrize("level", [1, 2])
def test_a_source_below_level_three_gives_no_transfer(
    graph: SkillGraph, catalog: Catalog, level: int
) -> None:
    scaled = transfer_catalog(graph, catalog, ("Express.js", "FastAPI", 0.35))

    assert transfer_for(graph, scaled, {"Express.js": level}, "FastAPI") is None


def test_the_discount_is_capped_at_sixty_percent(graph: SkillGraph, catalog: Catalog) -> None:
    scaled = transfer_catalog(graph, catalog, ("MySQL", "PostgreSQL", 0.5))

    transfer = transfer_for(graph, scaled, {"MySQL": 5}, "PostgreSQL")

    assert transfer is not None
    assert transfer.discount == 0.6


def test_the_highest_effective_discount_wins(graph: SkillGraph, catalog: Catalog) -> None:
    scaled = transfer_catalog(
        graph, catalog, ("Flask", "FastAPI", 0.40), ("Express.js", "FastAPI", 0.35)
    )

    transfer = transfer_for(graph, scaled, {"Flask": 3, "Express.js": 4}, "FastAPI")

    assert transfer is not None
    assert transfer.from_skill == graph.resolve("Express.js").id


def test_a_tie_goes_to_the_source_whose_name_sorts_first(
    graph: SkillGraph, catalog: Catalog
) -> None:
    scaled = transfer_catalog(
        graph, catalog, ("Flask", "FastAPI", 0.40), ("Django", "FastAPI", 0.40)
    )

    transfer = transfer_for(graph, scaled, {"Flask": 3, "Django": 3}, "FastAPI")

    assert transfer is not None
    assert transfer.from_skill == graph.resolve("Django").id


def test_a_tie_compares_names_without_regard_to_case(graph: SkillGraph, catalog: Catalog) -> None:
    scaled = transfer_catalog(
        graph, catalog, ("Python", "Vue.js", 0.40), ("jQuery", "Vue.js", 0.40)
    )

    transfer = transfer_for(graph, scaled, {"Python": 3, "jQuery": 3}, "Vue.js")

    assert transfer is not None
    assert transfer.from_skill == graph.resolve("jQuery").id


def test_a_gap_item_without_a_matching_analogue_has_no_transfer(
    graph: SkillGraph, catalog: Catalog
) -> None:
    scaled = transfer_catalog(graph, catalog, ("Express.js", "FastAPI", 0.35))

    assert transfer_for(graph, scaled, {"Express.js": 4}, "Docker") is None


def test_reasons_are_the_lowercase_member_names() -> None:
    assert [reason.value for reason in Reason] == ["goal", "prerequisite", "added"]
