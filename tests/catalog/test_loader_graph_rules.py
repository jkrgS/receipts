import json

import pytest

from receipts.catalog.loader import CatalogError, build_graph
from tests.catalog.graphs import EDGES, SKILLS, build_skills_json


@pytest.mark.parametrize(
    ("skills", "edges", "message"),
    [
        pytest.param("[", EDGES, "skills.json: ", id="bad-json"),
        pytest.param(
            json.dumps([{"id": 1, "name": "Python", "parent_id": None, "color": "blue"}]),
            EDGES,
            "skills.json: 0.color: Extra inputs are not permitted",
            id="skills-extra-field",
        ),
        pytest.param(
            json.dumps([{"id": 1, "name": "", "parent_id": None}]),
            EDGES,
            "skills.json: 0.name: ",
            id="empty-name",
        ),
        pytest.param(
            build_skills_json({"id": 1, "name": "Ruby", "parent_id": None}),
            EDGES,
            "skills.json: 'Ruby' repeats the id 1",
            id="repeated-id",
        ),
        pytest.param(
            build_skills_json({"id": 6, "name": "PYTHON", "parent_id": None}),
            EDGES,
            "skills.json: 'PYTHON' repeats the name 'python'",
            id="repeated-name-casefolded",
        ),
        pytest.param(
            build_skills_json(
                {"id": 6, "name": "Node.js", "parent_id": None},
                {"id": 7, "name": "Nodejs", "parent_id": None},
            ),
            EDGES,
            "skills.json: 'Nodejs' repeats the slug 'nodejs'",
            id="repeated-slug",
        ),
        pytest.param(
            build_skills_json({"id": 6, "name": "Orphan", "parent_id": 99}),
            EDGES,
            "skills.json: 'Orphan' has parent_id 99, which is not a skill",
            id="missing-parent",
        ),
        pytest.param(SKILLS, "builds_on = [", "edges.toml: ", id="bad-toml"),
        pytest.param(
            SKILLS,
            "surprise = 1",
            "edges.toml: surprise: Extra inputs are not permitted",
            id="edges-extra-field",
        ),
        pytest.param(
            SKILLS,
            'extra = [{ skill = "Docker", requires = "Python" }]',
            "edges.toml: extra.0.why: Field required",
            id="extra-without-why",
        ),
        pytest.param(
            SKILLS,
            'builds_on = ["Cobol"]',
            "edges.toml: builds_on: 'Cobol' is not a skill",
            id="builds-on-unknown-skill",
        ),
        pytest.param(
            SKILLS,
            'extra = [{ skill = "Cobol", requires = "Python", why = "x" }]',
            "edges.toml: extra: 'Cobol' is not a skill",
            id="extra-unknown-skill",
        ),
        pytest.param(
            SKILLS,
            'extra = [{ skill = "Docker", requires = "Cobol", why = "x" }]',
            "edges.toml: extra: 'Cobol' is not a skill",
            id="extra-unknown-requirement",
        ),
        pytest.param(
            SKILLS,
            '[aliases]\nrb = "Cobol"',
            "edges.toml: aliases: 'Cobol' is not a skill",
            id="alias-unknown-target",
        ),
        pytest.param(
            SKILLS,
            'builds_on = ["Python"]',
            "edges.toml: builds_on: 'Python' has no parent",
            id="builds-on-without-parent",
        ),
        pytest.param(
            SKILLS,
            'builds_on = ["FastAPI"]\n'
            'extra = [{ skill = "FastAPI", requires = "Python", why = "x" }]',
            "edges.toml: extra: 'FastAPI' already requires 'Python'",
            id="extra-repeats-the-builds-on-parent",
        ),
        pytest.param(
            SKILLS,
            'extra = [{ skill = "Docker", requires = "Python", why = "x" },'
            ' { skill = "Docker", requires = "Python", why = "y" }]',
            "edges.toml: extra: 'Docker' already requires 'Python'",
            id="extra-repeated-twice",
        ),
        pytest.param(
            SKILLS,
            '[aliases]\nJS = "Python"',
            "edges.toml: alias 'JS' must be lowercase",
            id="alias-uppercase",
        ),
        pytest.param(
            SKILLS,
            '[aliases]\n" py" = "Python"',
            "edges.toml: alias ' py' must be lowercase",
            id="alias-padded",
        ),
        pytest.param(
            SKILLS,
            '[aliases]\ndocker = "Kubernetes"',
            "edges.toml: alias 'docker' is already a skill's slug or name",
            id="alias-equals-slug-and-name",
        ),
        pytest.param(
            SKILLS,
            '[aliases]\n"rest-api" = "Python"',
            "edges.toml: alias 'rest-api' is already a skill's slug or name",
            id="alias-equals-slug",
        ),
        pytest.param(
            SKILLS,
            '[aliases]\n"rest api" = "Python"',
            "edges.toml: alias 'rest api' is already a skill's slug or name",
            id="alias-equals-name",
        ),
        pytest.param(
            SKILLS,
            'extra = [{ skill = "Docker", requires = "Docker", why = "x" }]',
            "edges.toml: prerequisites form a cycle: Docker -> Docker",
            id="self-cycle",
        ),
    ],
)
def test_build_graph_rejects(skills: str, edges: str, message: str) -> None:
    with pytest.raises(CatalogError) as caught:
        build_graph(skills, edges)

    assert message in caught.value.message
    assert caught.value.hint is None
