import json
from importlib.resources import files
from pathlib import Path

import pytest

from receipts.catalog.loader import load_graph
from receipts.domain.skills import SkillGraph

REPO_ROOT = Path(__file__).parents[2]
DATA = files("receipts") / "data"


def test_packaged_skills_json_is_byte_identical_to_the_root_copy() -> None:
    root_copy = REPO_ROOT / "skills.json"
    if not root_copy.exists():
        pytest.skip("the repository root is not present")

    assert (DATA / "skills.json").read_bytes() == root_copy.read_bytes()


def test_the_packaged_graph_holds_every_skill_in_skills_json_order(graph: SkillGraph) -> None:
    names = [row["name"] for row in json.loads((DATA / "skills.json").read_text("utf-8"))]

    assert [skill.name for skill in graph] == names
    assert len(names) == 100


def test_a_parent_listed_after_its_child_is_still_the_parent(graph: SkillGraph) -> None:
    names = [skill.name for skill in graph]

    for child, parent in [("Jira", "Project Management"), ("Microsoft Power Platform", "MS 365")]:
        assert names.index(child) < names.index(parent)
        assert graph.resolve(child).parent_id == graph.resolve(parent).id


def test_only_the_builds_on_parents_are_prerequisites(graph: SkillGraph) -> None:
    def names(text: str) -> list[str]:
        return [graph[p.skill_id].name for p in graph.prerequisites(graph.resolve(text).id)]

    assert names("FastAPI") == ["Python"]
    assert names("Next.js") == ["Node.js", "React.js"]
    assert names("Kubernetes") == ["Docker"]
    assert names("GitHub Actions") == ["Git"]
    assert names("Azure DevOps") == ["Azure", "Git"]
    assert names("REST API") == []
    assert names("Postman") == []


def test_the_packaged_aliases_resolve(graph: SkillGraph) -> None:
    aliases = {
        "pytest": "Automation Testing",
        "postgres": "PostgreSQL",
        "js": "JavaScript",
        "ts": "TypeScript",
        "node": "Node.js",
        "react": "React.js",
        "vue": "Vue.js",
        "next": "Next.js",
        "express": "Express.js",
        "nest": "Nest.js",
        "go": "Golang",
        "k8s": "Kubernetes",
        "gha": "GitHub Actions",
        "llm": "AI Engineering",
    }

    assert {alias: graph.resolve(alias).name for alias in aliases} == aliases


def test_load_graph_builds_once() -> None:
    assert load_graph() is load_graph()
