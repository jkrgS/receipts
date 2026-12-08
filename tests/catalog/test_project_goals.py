import pytest

from receipts.domain.catalog import Catalog
from receipts.domain.gap import GapOverrides, compute_gap
from receipts.domain.path import plan_path
from receipts.domain.profile import Profile
from receipts.domain.skills import SkillGraph

NEW_PROJECTS = [
    "data-pipeline",
    "cached-api",
    "cli-tool",
    "llm-assistant",
    "containerized-service",
]


@pytest.mark.parametrize("key", NEW_PROJECTS)
def test_a_learner_with_no_skills_gets_only_curated_steps_on_a_new_project(
    key: str, catalog: Catalog, graph: SkillGraph
) -> None:
    goal = catalog.goal(key, graph)
    profile = Profile(1, "newcomer", 0, 20, {}, goal)

    gap = compute_gap(profile, goal, graph, catalog, GapOverrides({}, frozenset()))
    path = plan_path(gap, graph, catalog)

    assert path.steps
    generic = [step.key for step in path.steps if not step.template.curated]
    assert generic == []
