import dataclasses
import hashlib
from typing import Any

import pytest

from receipts.domain.catalog import Catalog
from receipts.domain.profile import Profile
from receipts.domain.replan import PlanInputs, plan_inputs
from receipts.domain.skills import SkillGraph
from tests.domain.gaps import make_overrides
from tests.domain.replans import make_inputs

GOLDEN_JSON = (
    '{"added": {"61": 1}, "catalog_version": "v1", "goal_key": "python-backend", '
    '"goal_title": "Python backend engineer", "levels": {"12": 4, "9": 3}, '
    '"removed": [7, 40], "targets": {"11": 3, "9": 2}}'
)


def make_golden() -> PlanInputs:
    """Build the inputs that `GOLDEN_JSON` writes."""
    return PlanInputs(
        "python-backend",
        "Python backend engineer",
        {11: 3, 9: 2},
        {61: 1},
        frozenset({40, 7}),
        {12: 4, 9: 3},
        "v1",
    )


def test_to_json_writes_the_seven_fields_with_sorted_keys() -> None:
    assert make_golden().to_json() == GOLDEN_JSON


def test_from_json_restores_what_to_json_wrote() -> None:
    assert PlanInputs.from_json(GOLDEN_JSON) == make_golden()


def test_json_round_trips_the_inputs_of_a_real_plan(
    maya: Profile, graph: SkillGraph, catalog: Catalog
) -> None:
    overrides = make_overrides(graph, {"Kubernetes": 1}, ("GitHub Actions",))
    inputs = plan_inputs(maya, catalog.goal("python-backend", graph), overrides, catalog)

    assert PlanInputs.from_json(inputs.to_json()) == inputs


def test_fingerprint_is_the_sha256_of_the_json() -> None:
    assert make_golden().fingerprint() == hashlib.sha256(GOLDEN_JSON.encode()).hexdigest()


def test_fingerprint_ignores_the_order_of_entries() -> None:
    reordered = dataclasses.replace(make_golden(), levels={9: 3, 12: 4}, removed=frozenset({7, 40}))

    assert reordered.fingerprint() == make_golden().fingerprint()


@pytest.mark.parametrize(
    "change",
    [
        pytest.param({"goal_key": "ai-engineer-python"}, id="goal-key"),
        pytest.param({"goal_title": "Backend"}, id="goal-title"),
        pytest.param({"targets": {11: 3}}, id="targets"),
        pytest.param({"added": {61: 2}}, id="added"),
        pytest.param({"removed": frozenset({7})}, id="removed"),
        pytest.param({"levels": {9: 4, 12: 4}}, id="levels"),
        pytest.param({"catalog_version": "v2"}, id="catalog-version"),
    ],
)
def test_fingerprint_changes_with_each_input(change: dict[str, Any]) -> None:
    changed = dataclasses.replace(make_golden(), **change)

    assert changed.fingerprint() != make_golden().fingerprint()


def test_plan_inputs_collects_the_profile_goal_overrides_and_catalog(
    maya: Profile, graph: SkillGraph, catalog: Catalog
) -> None:
    overrides = make_overrides(graph, {"Kubernetes": 1}, ("GitHub Actions",))
    goal = catalog.goal("python-backend", graph)

    assert plan_inputs(maya, goal, overrides, catalog) == make_inputs(
        graph,
        targets={
            "Python": 3,
            "FastAPI": 3,
            "REST API": 3,
            "SQL": 2,
            "PostgreSQL": 2,
            "Automation Testing": 2,
            "Docker": 2,
            "Git": 2,
            "GitHub Actions": 1,
            "JWT": 1,
            "Redis": 1,
        },
        added={"Kubernetes": 1},
        removed=("GitHub Actions",),
        levels={
            "TypeScript": 4,
            "JavaScript": 4,
            "Node.js": 4,
            "Express.js": 4,
            "Jest": 3,
            "React.js": 3,
            "MySQL": 3,
            "SQL": 2,
            "Git": 3,
            "Docker": 1,
        },
        version=catalog.version,
    )
