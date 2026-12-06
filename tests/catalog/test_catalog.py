import hashlib
import json
from importlib.resources import files
from pathlib import Path

import pytest

from receipts.catalog._version import hash_toml_files
from receipts.catalog.loader import load_catalog, load_graph
from receipts.domain.catalog import Catalog
from receipts.domain.profile import GoalKind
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


GOALS = [
    ("python-backend", GoalKind.ROLE, "Python backend engineer"),
    ("ai-engineer-python", GoalKind.ROLE, "AI engineer (Python)"),
    ("data-engineer", GoalKind.ROLE, "Data engineer"),
    ("typescript-fullstack", GoalKind.ROLE, "Full-stack TypeScript"),
    ("platform-engineer", GoalKind.ROLE, "Platform engineer"),
    ("rag-chatbot", GoalKind.PROJECT, "A RAG chatbot over your docs"),
    ("rest-api-service", GoalKind.PROJECT, "A REST API with auth and a database"),
]
TARGETS = {
    "python-backend": "Python 3, FastAPI 3, REST API 3, SQL 2, PostgreSQL 2, Automation Testing 2,"
    " Docker 2, Git 2, GitHub Actions 1, JWT 1, Redis 1",
    "ai-engineer-python": "Python 3, AI Engineering 3, OpenAI API 2, Prompt Engineering 2, RAG 2,"
    " LangChain 1, FastAPI 2, Docker 1, Git 2",
    "data-engineer": "Python 3, SQL 3, PostgreSQL 2, Pandas 3, Data Engineering 2, Docker 2, AWS 1,"
    " Git 2",
    "typescript-fullstack": "TypeScript 3, React.js 3, Node.js 3, Next.js 2, REST API 2,"
    " PostgreSQL 2, Jest 2, Docker 1, Git 2",
    "platform-engineer": "Linux 3, Bash 2, Docker 3, Kubernetes 2, Terraform 2, GitHub Actions 3,"
    " AWS 2, Grafana 1, Git 3",
    "rag-chatbot": "Python 2, AI Engineering 2, RAG 3, OpenAI API 2, FastAPI 2, Docker 1",
    "rest-api-service": "REST API 3, FastAPI 2, Python 2, SQL 2, PostgreSQL 2, JWT 2,"
    " Automation Testing 2, Docker 1",
}
PAIRS = [
    ("Express.js", "FastAPI", 0.35),
    ("Express.js", "Flask", 0.40),
    ("Express.js", "Nest.js", 0.35),
    ("Jest", "Automation Testing", 0.40),
    ("TypeScript", "Python", 0.25),
    ("JavaScript", "Python", 0.20),
    ("MySQL", "PostgreSQL", 0.50),
    ("PostgreSQL", "MySQL", 0.50),
    ("SQLite", "PostgreSQL", 0.30),
    ("Flask", "FastAPI", 0.45),
    ("Django", "FastAPI", 0.30),
    ("Laravel", "Django", 0.35),
    ("React.js", "Vue.js", 0.40),
    ("Vue.js", "React.js", 0.35),
    ("Angular", "React.js", 0.25),
    ("Java", "Kotlin", 0.45),
    ("C#", "Java", 0.40),
    ("Java", "C#", 0.40),
    ("Jenkins", "GitHub Actions", 0.35),
    ("GitLab", "GitHub Actions", 0.40),
    ("AWS", "Azure", 0.35),
    ("AWS", "Google Cloud", 0.35),
    ("Cypress", "Playwright", 0.50),
    ("Selenium", "Playwright", 0.40),
]


def test_the_packaged_goals_are_the_v1_set_in_file_order(catalog: Catalog) -> None:
    assert [(goal.key, goal.kind, goal.title) for goal in catalog.goals] == GOALS


def test_the_packaged_goals_have_the_v1_targets(catalog: Catalog, graph: SkillGraph) -> None:
    def written(targets: dict[int, int]) -> str:
        return ", ".join(f"{graph[skill_id].name} {level}" for skill_id, level in targets.items())

    assert {goal.key: written(dict(goal.targets)) for goal in catalog.goals} == TARGETS


def test_the_packaged_aliases_find_their_goals(catalog: Catalog, graph: SkillGraph) -> None:
    assert catalog.goal("fastapi developer", graph).key == "python-backend"
    assert catalog.goal("SRE", graph).key == "platform-engineer"
    assert catalog.goal("crud api", graph).key == "rest-api-service"


def test_the_packaged_analogues_are_the_v1_pairs_in_file_order(
    catalog: Catalog, graph: SkillGraph
) -> None:
    pairs = [
        (graph[a.from_skill].name, graph[a.to_skill].name, a.discount) for a in catalog.analogues
    ]

    assert pairs == PAIRS


def test_every_packaged_note_is_one_sentence_under_140_characters(catalog: Catalog) -> None:
    for analogue in catalog.analogues:
        assert 0 < len(analogue.note) < 140
        assert analogue.note.endswith(".")
        assert analogue.note.count(". ") == 0


def test_the_notes_in_the_demo_are_the_specified_ones(catalog: Catalog, graph: SkillGraph) -> None:
    notes = {(graph[a.from_skill].name, graph[a.to_skill].name): a.note for a in catalog.analogues}

    assert notes["TypeScript", "Python"] == (
        "Typed code, modules and async/await carry over; Python adds indentation-based blocks,"
        " duck typing and its own tooling."
    )
    assert notes["Express.js", "FastAPI"] == (
        "Routing and middleware map directly; FastAPI adds type-driven validation and"
        " dependency injection."
    )
    assert notes["Jest", "Automation Testing"] == (
        "Test structure, assertions and mocks carry over; pytest adds fixtures, parametrize and"
        " plain assert statements."
    )
    assert notes["MySQL", "PostgreSQL"] == (
        "SQL, indexes and transactions carry over; Postgres adds stricter types, JSONB,"
        " RETURNING and its own tooling."
    )


def test_the_version_hashes_every_toml_file_by_path(catalog: Catalog) -> None:
    root = Path(str(DATA / "catalog"))
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*.toml"), key=lambda path: path.relative_to(root).as_posix()):
        digest.update(
            path.relative_to(root).as_posix().encode() + b"\0" + path.read_bytes() + b"\0"
        )

    assert catalog.version == digest.hexdigest()


def test_load_catalog_builds_once() -> None:
    assert load_catalog() is load_catalog()


def test_the_version_sorts_full_posix_paths_not_each_folder(tmp_path: Path) -> None:
    (tmp_path / "steps").mkdir()
    (tmp_path / "roles.toml").write_bytes(b"a = 1\n")
    (tmp_path / "steps-old.toml").write_bytes(b"c = 3\n")
    (tmp_path / "steps" / "python.toml").write_bytes(b"b = 2\n")
    (tmp_path / "steps" / "notes.txt").write_bytes(b"ignored")
    # "-" sorts before "/", so steps-old.toml comes before the steps folder's files.
    expected = hashlib.sha256(
        b"roles.toml\0a = 1\n\0steps-old.toml\0c = 3\n\0steps/python.toml\0b = 2\n\0"
    ).hexdigest()

    assert hash_toml_files(tmp_path) == expected
