"""Shared fixtures: an isolated git repository, the packaged data, and an LLM without network."""

import os
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import pytest
from pydantic_ai import models

from receipts.catalog.loader import load_catalog, load_graph
from receipts.domain.catalog import Catalog
from receipts.domain.profile import Profile, SkillLevel
from receipts.domain.skills import SkillGraph

models.ALLOW_MODEL_REQUESTS = False


@dataclass(frozen=True, slots=True)
class TempRepo:
    """A temporary git repository."""

    root: Path

    def git(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        """Run git in the repository and capture its output."""
        return subprocess.run(
            ["git", *args], cwd=self.root, check=check, capture_output=True, encoding="utf-8"
        )

    def commit(self, files: Mapping[str, str], message: str) -> str:
        """Write the files, commit everything, and return the new commit's full sha."""
        for name, content in files.items():
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        self.git("add", "--all")
        self.git("commit", "--message", message)
        return self.git("rev-parse", "HEAD").stdout.strip()


@pytest.fixture
def git_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TempRepo:
    """An empty repository on `main`, cut off from user config, hooks and real identity."""
    for name in [name for name in os.environ if name.startswith("GIT_")]:
        monkeypatch.delenv(name)
    empty_config = tmp_path / "gitconfig"
    empty_config.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty_config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "Test")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "test@example.com")
    # A subdirectory keeps the config file above out of the repository.
    root = tmp_path / "repo"
    root.mkdir()
    repo = TempRepo(root)
    repo.git("init", "--initial-branch", "main")
    return repo


@pytest.fixture
def git_repo_in_cwd(git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch) -> TempRepo:
    """`git_repo`, with the working directory moved to its root."""
    monkeypatch.chdir(git_repo.root)
    return git_repo


@pytest.fixture
def graph() -> SkillGraph:
    """The packaged skill graph."""
    return load_graph()


@pytest.fixture
def catalog() -> Catalog:
    """The packaged goal templates and analogues."""
    return load_catalog()


MAYA_SKILLS = {
    "TypeScript": (4, 4),
    "JavaScript": (4, 5),
    "Node.js": (4, 4),
    "Express.js": (4, 4),
    "Jest": (3, 3),
    "React.js": (3, 3),
    "MySQL": (3, 3),
    "SQL": (2, 3),
    "Git": (3, 5),
    "Docker": (1, 1),
}


@pytest.fixture
def maya(graph: SkillGraph, catalog: Catalog) -> Profile:
    """The demo persona: a TypeScript developer who wants to become a Python backend engineer."""
    skills: dict[int, SkillLevel] = {}
    for name, (level, years) in MAYA_SKILLS.items():
        skill_id = graph.resolve(name).id
        skills[skill_id] = SkillLevel(skill_id, level, years)
    return Profile(1, "maya", 5, 20, skills, catalog.goal("python-backend", graph))
