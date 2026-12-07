import sqlite3
from datetime import UTC
from pathlib import Path

import pytest

from receipts.domain.catalog import Catalog
from receipts.domain.path import LearningPath
from receipts.domain.profile import Profile
from receipts.domain.replan import PlanInputs, plan_inputs
from receipts.domain.skills import SkillGraph
from receipts.store.paths import StoredStep
from receipts.store.store import Store
from tests.domain.gaps import NO_OVERRIDES
from tests.domain.paths import list_keys, plan_for
from tests.store.rows import read_rows

PYTHON, FASTAPI = 75, 430


@pytest.fixture
def path(maya: Profile, graph: SkillGraph, catalog: Catalog) -> LearningPath:
    """Maya's golden path."""
    return plan_for(maya, graph, catalog)


@pytest.fixture
def inputs(maya: Profile, catalog: Catalog, graph: SkillGraph) -> PlanInputs:
    """The inputs of Maya's golden path."""
    return plan_inputs(maya, catalog.goal("python-backend", graph), NO_OVERRIDES, catalog)


def test_save_returns_the_first_revision_with_every_step(
    store: Store, path: LearningPath, inputs: PlanInputs
) -> None:
    profile = store.profiles.create("maya", 5, 20, "python-backend")

    saved = store.paths.save(profile.id, path, inputs, "first plan")

    assert (saved.revision, saved.reason, saved.fingerprint) == (
        1,
        "first plan",
        inputs.fingerprint(),
    )
    assert saved.inputs == inputs
    assert saved.created_at.tzinfo is UTC
    assert [step.key for step in saved.steps] == list_keys(path)
    assert saved.steps[:2] == (
        StoredStep("python:1:typed-functions", PYTHON, 1, 32, ()),
        StoredStep("fastapi:1:first-endpoints", FASTAPI, 1, 27, ("python:1:typed-functions",)),
    )
    assert saved.steps[15].depends_on == ("fastapi:2:validated-input", "python:3:idiomatic-flow")


def test_get_current_returns_what_save_returned(
    store: Store, path: LearningPath, inputs: PlanInputs
) -> None:
    profile = store.profiles.create("maya", 5, 20, "python-backend")
    saved = store.paths.save(profile.id, path, inputs, "first plan")

    assert store.paths.get_current(profile.id) == saved
    assert store.paths.get_revision(profile.id, 1) == saved


def test_nothing_is_current_before_the_first_save(store: Store) -> None:
    profile = store.profiles.create("maya", 5, 20, None)

    assert store.paths.get_current(profile.id) is None
    assert store.paths.get_revision(profile.id, 1) is None


def test_each_save_numbers_the_next_revision_per_profile(
    store: Store, path: LearningPath, inputs: PlanInputs
) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    sam = store.profiles.create("sam", 1, 30, None)

    revisions = [
        store.paths.save(maya.id, path, inputs, "first plan").revision,
        store.paths.save(maya.id, path, inputs, "replanned on request").revision,
        store.paths.save(sam.id, path, inputs, "first plan").revision,
    ]

    assert revisions == [1, 2, 1]


def test_get_current_is_the_highest_revision_and_get_revision_reaches_the_older(
    store: Store, path: LearningPath, inputs: PlanInputs
) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    first = store.paths.save(maya.id, path, inputs, "first plan")
    second = store.paths.save(maya.id, path, inputs, "replanned on request")

    assert store.paths.get_current(maya.id) == second
    assert store.paths.get_revision(maya.id, 1) == first
    assert store.paths.get_revision(maya.id, 3) is None


def test_save_stores_the_inputs_and_numbers_the_steps_from_one(
    store: Store, path: LearningPath, inputs: PlanInputs, tmp_path: Path
) -> None:
    maya = store.profiles.create("maya", 5, 20, None)

    store.paths.save(maya.id, path, inputs, "first plan")

    assert read_rows(tmp_path, "SELECT fingerprint, inputs FROM paths") == [
        (inputs.fingerprint(), inputs.to_json())
    ]
    positions = read_rows(tmp_path, "SELECT position FROM path_steps ORDER BY position")
    assert positions == [(number,) for number in range(1, 18)]


def test_a_failed_save_writes_nothing(
    store: Store, path: LearningPath, inputs: PlanInputs, tmp_path: Path
) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    twice = LearningPath(path.goal, (path.steps[0], path.steps[0]))

    with pytest.raises(sqlite3.IntegrityError):
        store.paths.save(maya.id, twice, inputs, "first plan")

    assert store.paths.get_current(maya.id) is None
    assert read_rows(tmp_path, "SELECT COUNT(*) FROM paths") == [(0,)]
    assert store.paths.save(maya.id, path, inputs, "first plan").revision == 1
