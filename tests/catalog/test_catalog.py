import hashlib
import json
from importlib.resources import files
from pathlib import Path

import pytest

from receipts.catalog._version import hash_toml_files
from receipts.catalog.loader import load_catalog, load_graph
from receipts.domain.catalog import Catalog
from receipts.domain.skills import SkillGraph

REPO_ROOT = Path(__file__).parents[2]
DATA = files("receipts") / "data"


def test_packaged_skills_json_is_byte_identical_to_the_root_copy() -> None:
    root_copy = REPO_ROOT / "skills.json"
    if not root_copy.exists():
        pytest.skip("the repository root is not present")

    assert (DATA / "skills.json").read_bytes() == root_copy.read_bytes()


def test_the_packaged_graph_holds_every_skill_in_skills_json_order(graph: SkillGraph) -> None:
    names = [row["name"] for row in json.loads((DATA / "skills.json").read_text(encoding="utf-8"))]

    assert [skill.name for skill in graph] == names
    assert len(names) == 100


def test_a_parent_listed_after_its_child_is_still_the_parent(graph: SkillGraph) -> None:
    names = [skill.name for skill in graph]

    for child, parent in [("Jira", "Project Management"), ("Microsoft Power Platform", "MS 365")]:
        assert names.index(child) < names.index(parent)
        assert graph.resolve(child).parent_id == graph.resolve(parent).id


def test_only_the_builds_on_parents_are_prerequisites(graph: SkillGraph) -> None:
    def list_prerequisite_names(text: str) -> list[str]:
        """Return the names of the prerequisites of the skill that `text` resolves to."""
        return [graph[p.skill_id].name for p in graph.prerequisites(graph.resolve(text).id)]

    assert list_prerequisite_names("FastAPI") == ["Python"]
    assert list_prerequisite_names("Next.js") == ["Node.js", "React.js"]
    assert list_prerequisite_names("Kubernetes") == ["Docker"]
    assert list_prerequisite_names("GitHub Actions") == ["Git"]
    assert list_prerequisite_names("Azure DevOps") == ["Azure", "Git"]
    assert list_prerequisite_names("REST API") == []
    assert list_prerequisite_names("Postman") == []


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
