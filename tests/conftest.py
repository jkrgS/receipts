"""Shared fixtures: an isolated git repository, the packaged data, and an LLM without network."""

import os
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Self

import pytest
from pydantic_ai import models

from receipts.catalog.loader import load_catalog, load_graph
from receipts.domain.catalog import Catalog
from receipts.domain.profile import Profile, SkillLevel
from receipts.domain.skills import SkillGraph
from receipts.evidence.detectors import COMMIT_REGISTRY, REGISTRY, CommitDetector, Detector
from receipts.service.session import Session
from receipts.settings import Settings
from receipts.store.store import Store
from tests.personas import MAYA_SKILLS
from tests.repos import TempRepo
from tests.service.maya import add_maya, create_maya
from tests.service.repos import link_practice

# pytester for test_limits_fixtures.py; tests.examiner.limits shares key and set_timezone
pytest_plugins = ["pytester", "tests.examiner.limits"]
models.ALLOW_MODEL_REQUESTS = False
# The render consoles read these once, when `receipts.cli` is imported, so they go first.
for variable in ("COLUMNS", "TERM"):
    os.environ.pop(variable, None)
# A developer's own key must never reach a test; the evals put these back (examiner spec §8).
REMOVED_KEYS = {
    variable: value
    for variable in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY")
    if (value := os.environ.pop(variable, None)) is not None
}


@pytest.fixture
def eval_keys(monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest) -> None:
    """Give an eval the developer's keys and the network back, only for `-m eval` with keys."""
    if request.config.option.markexpr != "eval":
        pytest.skip("the evals run only when the mark expression is exactly eval")
    if not REMOVED_KEYS:
        pytest.skip("no ANTHROPIC_API_KEY or OPENAI_API_KEY is set")
    for variable, value in REMOVED_KEYS.items():
        monkeypatch.setenv(variable, value)
    monkeypatch.setattr(models, "ALLOW_MODEL_REQUESTS", True)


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
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A home directory inside `tmp_path`, which `Path.home()` returns."""
    path = tmp_path / "home"
    path.mkdir()
    monkeypatch.setenv("HOME", str(path))
    return path


@pytest.fixture
def store(tmp_path: Path) -> Iterator[Store]:
    """A migrated store in `tmp_path`, closed after the test."""
    with Store.open(tmp_path / "receipts.db") as opened:
        yield opened


@pytest.fixture
def plain_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A folder with no repository above it, however the machine lays out its temp files."""
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    folder = tmp_path / "plain"
    folder.mkdir()
    return folder


@pytest.fixture
def plain_folder_in_cwd(plain_folder: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """`plain_folder`, with the working directory moved into it."""
    monkeypatch.chdir(plain_folder)
    return plain_folder


@pytest.fixture
def empty_registry() -> Iterator[dict[str, Detector]]:
    """The detector registry, emptied for the test and refilled afterwards."""
    saved = dict(REGISTRY)
    REGISTRY.clear()
    yield REGISTRY
    REGISTRY.clear()
    REGISTRY.update(saved)


@pytest.fixture
def empty_commit_registry() -> Iterator[dict[str, CommitDetector]]:
    """The commit detector registry, emptied for the test and refilled afterwards."""
    saved = dict(COMMIT_REGISTRY)
    COMMIT_REGISTRY.clear()
    yield COMMIT_REGISTRY
    COMMIT_REGISTRY.clear()
    COMMIT_REGISTRY.update(saved)


@pytest.fixture
def graph() -> SkillGraph:
    """The packaged skill graph."""
    return load_graph()


@pytest.fixture
def catalog() -> Catalog:
    """The packaged goal templates and analogues."""
    return load_catalog()


@pytest.fixture
def maya(graph: SkillGraph, catalog: Catalog) -> Profile:
    """The demo persona: a TypeScript developer who wants to become a Python backend engineer."""
    skills: dict[int, SkillLevel] = {}
    for name, (level, years) in MAYA_SKILLS.items():
        skill_id = graph.resolve(name).id
        skills[skill_id] = SkillLevel(skill_id, level, years)
    return Profile(1, "maya", 5, 20, skills, catalog.goal("python-backend", graph))


@pytest.fixture
def session(store: Store, graph: SkillGraph, catalog: Catalog, tmp_path: Path) -> Session:
    """A session on the `store` fixture, with the packaged data and 2026-12-07 as today."""
    settings = Settings.from_env({"RECEIPTS_HOME": str(tmp_path)})
    return Session(store, graph, catalog, settings, date(2026, 12, 7))


@pytest.fixture
def stored_maya(session: Session, plain_folder: Path) -> Profile:
    """Maya, created and loaded through the profile use cases, outside any repository."""
    return add_maya(session, plain_folder)


@pytest.fixture
def blank_maya(session: Session, plain_folder: Path) -> Profile:
    """Maya's profile with no skills, no goal and no linked repository."""
    profile, _ = create_maya(session, plain_folder, None)
    return profile


@pytest.fixture
def linked_repo(session: Session, stored_maya: Profile, git_repo: TempRepo) -> TempRepo:
    """The temporary repository, linked to Maya; the working directory stays where it was."""
    link_practice(session, stored_maya, git_repo)
    return git_repo


@pytest.fixture
def fixed_today(monkeypatch: pytest.MonkeyPatch) -> date:
    """Make the CLI's `date.today()` return 2026-12-07, and return that day."""

    class FixedDate(date):
        """A date whose `today()` is the day the goldens were computed on."""

        @classmethod
        def today(cls) -> Self:
            """Return 2026-12-07."""
            return cls(2026, 12, 7)

    monkeypatch.setattr("receipts.cli.context.date", FixedDate)
    return FixedDate(2026, 12, 7)
