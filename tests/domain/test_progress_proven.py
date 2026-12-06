import pytest

from receipts.domain.catalog import Catalog
from receipts.domain.path import plan_path
from receipts.domain.progress import Proof, ReceiptView, progress
from receipts.domain.skills import SkillGraph
from tests.domain.paths import BARE_CATALOG, make_gap, make_item, make_template
from tests.domain.progresses import TODAY, make_receipt

DOCKER = ("docker:1:practice-l1", "docker:2:practice-l2", "docker:3:practice-l3")


@pytest.mark.parametrize(
    "proof",
    [
        pytest.param(Proof.EVIDENCED, id="evidenced"),
        pytest.param(Proof.EXAMINED, id="examined"),
        pytest.param(Proof.DEFENDED, id="defended"),
    ],
)
def test_an_evidenced_examined_or_defended_receipt_proves_its_level(
    graph: SkillGraph, proof: Proof
) -> None:
    path = plan_path(make_gap(make_item(graph, "Docker", 0, 1)), graph, BARE_CATALOG)

    result = progress(path, {DOCKER[0]: make_receipt(proof)}, 30, TODAY)

    assert result.proven_levels == {graph.resolve("Docker").id: 1}


@pytest.mark.parametrize(
    "receipt",
    [
        pytest.param(make_receipt(Proof.CLAIMED), id="claimed"),
        pytest.param(make_receipt(Proof.REJECTED), id="rejected"),
        pytest.param(make_receipt(Proof.EVIDENCED, skipped_reason="Known."), id="skipped"),
    ],
)
def test_a_claimed_rejected_or_skipped_receipt_proves_nothing(
    graph: SkillGraph, receipt: ReceiptView
) -> None:
    path = plan_path(make_gap(make_item(graph, "Docker", 0, 1)), graph, BARE_CATALOG)

    result = progress(path, {DOCKER[0]: receipt}, 30, TODAY)

    assert result.proven_levels == {}


@pytest.mark.parametrize(
    ("proven", "level"),
    [
        pytest.param((0, 1), 2, id="two-of-three"),
        pytest.param((0, 1, 2), 3, id="all-three"),
        pytest.param((1, 2), 0, id="level-1-missing"),
        pytest.param((0, 2), 1, id="level-2-missing"),
    ],
)
def test_a_level_is_proven_only_when_every_step_at_or_below_it_is(
    graph: SkillGraph, proven: tuple[int, ...], level: int
) -> None:
    path = plan_path(make_gap(make_item(graph, "Docker", 0, 3)), graph, BARE_CATALOG)
    receipts = {DOCKER[index]: make_receipt() for index in proven}

    result = progress(path, receipts, 30, TODAY)

    assert result.proven_levels.get(graph.resolve("Docker").id, 0) == level


def test_a_level_with_several_steps_needs_a_receipt_for_each(graph: SkillGraph) -> None:
    docker = graph.resolve("Docker")
    templates = (make_template(docker, 1, "a"), make_template(docker, 1, "b"))
    catalog = Catalog("v1", (), (), {(docker.id, 1): templates})
    path = plan_path(make_gap(make_item(graph, "Docker", 0, 1)), graph, catalog)

    first = progress(path, {"docker:1:a": make_receipt()}, 30, TODAY)
    second = progress(path, {"docker:1:b": make_receipt()}, 30, TODAY)
    both = progress(path, {"docker:1:a": make_receipt(), "docker:1:b": make_receipt()}, 30, TODAY)

    assert (first.proven_levels, second.proven_levels) == ({}, {})
    assert both.proven_levels == {docker.id: 1}


def test_proven_levels_follow_each_skills_first_step_and_leave_out_unproven_skills(
    graph: SkillGraph,
) -> None:
    gap = make_gap(
        make_item(graph, "Kubernetes", 0, 1),
        make_item(graph, "JWT", 0, 1),
        make_item(graph, "Redis", 0, 1),
    )
    path = plan_path(gap, graph, BARE_CATALOG)
    receipts = {
        "jwt:1:practice-l1": make_receipt(),
        "kubernetes:1:practice-l1": make_receipt(Proof.DEFENDED),
    }

    result = progress(path, receipts, 30, TODAY)

    assert list(result.proven_levels.items()) == [
        (graph.resolve("JWT").id, 1),
        (graph.resolve("Kubernetes").id, 1),
    ]
