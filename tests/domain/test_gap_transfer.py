from dataclasses import replace

import pytest

from receipts.domain.catalog import Analogue, Catalog
from receipts.domain.gap import Transfer, compute_gap
from receipts.domain.skills import SkillGraph
from tests.domain.gaps import NO_OVERRIDES, make_goal, make_profile


def make_transfer_catalog(
    graph: SkillGraph, catalog: Catalog, *pairs: tuple[str, str, float]
) -> Catalog:
    """Replace the catalog's analogues with the pairs given as (from, to, discount)."""
    analogues = tuple(
        Analogue(graph.resolve(a).id, graph.resolve(b).id, discount, f"{a} to {b}")
        for a, b, discount in pairs
    )
    return replace(catalog, analogues=analogues)


def find_transfer(
    graph: SkillGraph, catalog: Catalog, levels: dict[str, int], target: str
) -> Transfer | None:
    """Return the transfer for a gap item aimed at `target`, given the profile's levels."""
    goal = make_goal(graph, {target: 3})
    gap = compute_gap(make_profile(graph, levels), goal, graph, catalog, NO_OVERRIDES)
    return gap.items[0].transfer


@pytest.mark.parametrize(
    ("level", "expected"), [(3, 0.35), (4, 0.4025), (5, 0.455)], ids=["L3", "L4", "L5"]
)
def test_the_source_level_scales_the_discount(
    graph: SkillGraph, catalog: Catalog, level: int, expected: float
) -> None:
    scaled = make_transfer_catalog(graph, catalog, ("Express.js", "FastAPI", 0.35))

    transfer = find_transfer(graph, scaled, {"Express.js": level}, "FastAPI")

    assert transfer is not None
    assert transfer.from_skill == graph.resolve("Express.js").id
    assert transfer.from_level == level
    assert transfer.discount == pytest.approx(expected)
    assert transfer.note == "Express.js to FastAPI"


@pytest.mark.parametrize("level", [1, 2])
def test_a_source_below_level_three_gives_no_transfer(
    graph: SkillGraph, catalog: Catalog, level: int
) -> None:
    scaled = make_transfer_catalog(graph, catalog, ("Express.js", "FastAPI", 0.35))

    assert find_transfer(graph, scaled, {"Express.js": level}, "FastAPI") is None


def test_the_discount_is_capped_at_sixty_percent(graph: SkillGraph, catalog: Catalog) -> None:
    scaled = make_transfer_catalog(graph, catalog, ("MySQL", "PostgreSQL", 0.5))

    transfer = find_transfer(graph, scaled, {"MySQL": 5}, "PostgreSQL")

    assert transfer is not None
    assert transfer.discount == 0.6


def test_the_highest_effective_discount_wins(graph: SkillGraph, catalog: Catalog) -> None:
    scaled = make_transfer_catalog(
        graph, catalog, ("Flask", "FastAPI", 0.40), ("Express.js", "FastAPI", 0.35)
    )

    transfer = find_transfer(graph, scaled, {"Flask": 3, "Express.js": 4}, "FastAPI")

    assert transfer is not None
    assert transfer.from_skill == graph.resolve("Express.js").id


def test_a_tie_goes_to_the_source_whose_name_sorts_first(
    graph: SkillGraph, catalog: Catalog
) -> None:
    scaled = make_transfer_catalog(
        graph, catalog, ("Flask", "FastAPI", 0.40), ("Django", "FastAPI", 0.40)
    )

    transfer = find_transfer(graph, scaled, {"Flask": 3, "Django": 3}, "FastAPI")

    assert transfer is not None
    assert transfer.from_skill == graph.resolve("Django").id


def test_a_tie_compares_names_without_regard_to_case(graph: SkillGraph, catalog: Catalog) -> None:
    scaled = make_transfer_catalog(
        graph, catalog, ("Python", "Vue.js", 0.40), ("jQuery", "Vue.js", 0.40)
    )

    transfer = find_transfer(graph, scaled, {"Python": 3, "jQuery": 3}, "Vue.js")

    assert transfer is not None
    assert transfer.from_skill == graph.resolve("jQuery").id


def test_a_gap_item_without_a_matching_analogue_has_no_transfer(
    graph: SkillGraph, catalog: Catalog
) -> None:
    scaled = make_transfer_catalog(graph, catalog, ("Express.js", "FastAPI", 0.35))

    assert find_transfer(graph, scaled, {"Express.js": 4}, "Docker") is None
