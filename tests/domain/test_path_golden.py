import dataclasses

from receipts.domain.catalog import Catalog
from receipts.domain.gap import compute_gap
from receipts.domain.path import LearningPath, plan_path
from receipts.domain.profile import Profile
from receipts.domain.skills import SkillGraph
from tests.domain.gaps import NO_OVERRIDES, make_overrides
from tests.domain.golden_paths import AI_PATH, MAYA_PATH, OVERRIDDEN_PATH
from tests.domain.paths import summarize_path


def plan_for(
    profile: Profile, graph: SkillGraph, catalog: Catalog, *, overridden: bool = False
) -> LearningPath:
    """Plan the profile's goal on the packaged catalog, with or without Maya's overrides."""
    overrides = (
        make_overrides(graph, {"Kubernetes": 1}, ("GitHub Actions",))
        if overridden
        else NO_OVERRIDES
    )
    assert profile.goal is not None
    return plan_path(compute_gap(profile, profile.goal, graph, catalog, overrides), graph, catalog)


def test_mayas_golden_path(maya: Profile, graph: SkillGraph, catalog: Catalog) -> None:
    path = plan_for(maya, graph, catalog)

    assert summarize_path(path, graph) == MAYA_PATH
    assert path.total_minutes == 724


def test_the_kubernetes_and_github_actions_overrides_change_the_path(
    maya: Profile, graph: SkillGraph, catalog: Catalog
) -> None:
    path = plan_for(maya, graph, catalog, overridden=True)

    assert summarize_path(path, graph) == OVERRIDDEN_PATH
    assert path.total_minutes == 744


def test_mayas_ai_path(maya: Profile, graph: SkillGraph, catalog: Catalog) -> None:
    ai_maya = dataclasses.replace(maya, goal=catalog.goal("ai-engineer-python", graph))

    path = plan_for(ai_maya, graph, catalog)

    assert summarize_path(path, graph) == AI_PATH
    assert path.total_minutes == 913
