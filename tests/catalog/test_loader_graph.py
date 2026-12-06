import json

import pytest

from receipts.catalog.loader import CatalogError, build_graph
from receipts.domain.skills import Prerequisite

SKILLS = json.dumps(
    [
        {"id": 1, "name": "Python", "parent_id": None},
        {"id": 2, "name": "FastAPI", "parent_id": 1},
        {"id": 3, "name": "Docker", "parent_id": None},
        {"id": 4, "name": "Kubernetes", "parent_id": None},
        {"id": 5, "name": "REST API", "parent_id": None},
    ]
)
EDGES = """
builds_on = ["FastAPI"]
extra = [
  { skill = "Kubernetes", requires = "Docker", why = "Kubernetes runs containers." },
  { skill = "Kubernetes", requires = "Python", why = "Operators are written in Python." },
]

[aliases]
k8s = "Kubernetes"
"""


def skills_with(*rows: dict[str, object]) -> str:
    return json.dumps([*json.loads(SKILLS), *rows])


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


@pytest.mark.parametrize(
    ("skills", "edges", "message"),
    [
        ("[", EDGES, "skills.json: "),
        (
            json.dumps([{"id": 1, "name": "Python", "parent_id": None, "color": "blue"}]),
            EDGES,
            "skills.json: 0.color: Extra inputs are not permitted",
        ),
        (
            json.dumps([{"id": 1, "name": "", "parent_id": None}]),
            EDGES,
            "skills.json: 0.name: ",
        ),
        (
            skills_with({"id": 1, "name": "Ruby", "parent_id": None}),
            EDGES,
            "skills.json: 'Ruby' repeats the id 1",
        ),
        (
            skills_with({"id": 6, "name": "PYTHON", "parent_id": None}),
            EDGES,
            "skills.json: 'PYTHON' repeats the name 'python'",
        ),
        (
            skills_with(
                {"id": 6, "name": "Node.js", "parent_id": None},
                {"id": 7, "name": "Nodejs", "parent_id": None},
            ),
            EDGES,
            "skills.json: 'Nodejs' repeats the slug 'nodejs'",
        ),
        (
            skills_with({"id": 6, "name": "Orphan", "parent_id": 99}),
            EDGES,
            "skills.json: 'Orphan' has parent_id 99, which is not a skill",
        ),
        (SKILLS, "builds_on = [", "edges.toml: "),
        (SKILLS, "surprise = 1", "edges.toml: surprise: Extra inputs are not permitted"),
        (
            SKILLS,
            'extra = [{ skill = "Docker", requires = "Python" }]',
            "edges.toml: extra.0.why: Field required",
        ),
        (SKILLS, 'builds_on = ["Cobol"]', "edges.toml: builds_on: 'Cobol' is not a skill"),
        (
            SKILLS,
            'extra = [{ skill = "Cobol", requires = "Python", why = "x" }]',
            "edges.toml: extra: 'Cobol' is not a skill",
        ),
        (
            SKILLS,
            'extra = [{ skill = "Docker", requires = "Cobol", why = "x" }]',
            "edges.toml: extra: 'Cobol' is not a skill",
        ),
        (SKILLS, '[aliases]\nrb = "Cobol"', "edges.toml: aliases: 'Cobol' is not a skill"),
        (SKILLS, 'builds_on = ["Python"]', "edges.toml: builds_on: 'Python' has no parent"),
        (SKILLS, '[aliases]\nJS = "Python"', "edges.toml: alias 'JS' must be lowercase"),
        (SKILLS, '[aliases]\n" py" = "Python"', "edges.toml: alias ' py' must be lowercase"),
        (
            SKILLS,
            '[aliases]\ndocker = "Kubernetes"',
            "edges.toml: alias 'docker' is already a skill's slug or name",
        ),
        (
            SKILLS,
            '[aliases]\n"rest-api" = "Python"',
            "edges.toml: alias 'rest-api' is already a skill's slug or name",
        ),
        (
            SKILLS,
            '[aliases]\n"rest api" = "Python"',
            "edges.toml: alias 'rest api' is already a skill's slug or name",
        ),
        (
            SKILLS,
            'extra = [{ skill = "Docker", requires = "Docker", why = "x" }]',
            "edges.toml: prerequisites form a cycle: Docker -> Docker",
        ),
    ],
)
def test_build_graph_rejects(skills: str, edges: str, message: str) -> None:
    with pytest.raises(CatalogError) as caught:
        build_graph(skills, edges)

    assert message in caught.value.message
    assert caught.value.hint is None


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
