import json

import pytest

from receipts.catalog.loader import CatalogError, build_graph
from receipts.domain.skills import Prerequisite
from tests.catalog.graphs import EDGES, SKILLS


def test_build_graph_keeps_json_order_edges_and_aliases() -> None:
    graph = build_graph(SKILLS, EDGES)

    assert [skill.slug for skill in graph] == [
        "python",
        "fastapi",
        "docker",
        "kubernetes",
        "rest-api",
    ]
    assert graph.prerequisites(2) == (Prerequisite(1, "Python is the foundation of FastAPI."),)
    assert graph.prerequisites(4) == (
        Prerequisite(3, "Kubernetes runs containers."),
        Prerequisite(1, "Operators are written in Python."),
    )
    assert graph.resolve("K8S").name == "Kubernetes"


def test_empty_edges_file_adds_no_edges() -> None:
    graph = build_graph(SKILLS, "")

    assert all(graph.prerequisites(skill.id) == () for skill in graph)


def test_a_cycle_error_lists_the_skill_names_in_order() -> None:
    edges = (
        'builds_on = ["FastAPI"]\nextra = [{ skill = "Python", requires = "FastAPI", why = "x" }]'
    )

    with pytest.raises(CatalogError) as caught:
        build_graph(SKILLS, edges)

    assert caught.value.message in {
        "edges.toml: prerequisites form a cycle: Python -> FastAPI -> Python",
        "edges.toml: prerequisites form a cycle: FastAPI -> Python -> FastAPI",
    }


def test_a_validation_error_names_every_field_at_fault() -> None:
    skills = json.dumps(
        [
            {"id": "x", "name": "Python", "parent_id": None},
            {"id": 2, "name": "", "parent_id": None, "color": "blue"},
        ]
    )

    with pytest.raises(CatalogError) as caught:
        build_graph(skills, EDGES)

    message = caught.value.message
    assert message.startswith("skills.json: ")
    assert all(path in message for path in ("0.id:", "1.name:", "1.color:"))


def test_a_validation_error_without_a_field_path_still_gives_its_reason() -> None:
    with pytest.raises(CatalogError) as caught:
        build_graph("{}", EDGES)

    assert caught.value.message.startswith("skills.json: Input should be")
