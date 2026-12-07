from receipts.domain.catalog import Catalog
from receipts.domain.profile import Profile
from receipts.domain.progress import sessions
from receipts.domain.skills import SkillGraph
from tests.domain.golden_paths import AI_PATH, MAYA_PATH, OVERRIDDEN_PATH
from tests.domain.paths import make_ai_profile, plan_for, summarize_path


def test_mayas_golden_path(maya: Profile, graph: SkillGraph, catalog: Catalog) -> None:
    path = plan_for(maya, graph, catalog)

    assert summarize_path(path, graph) == MAYA_PATH
    assert path.total_minutes == 724
    assert sessions(path.total_minutes, 20) == 37


def test_the_kubernetes_and_github_actions_overrides_change_the_path(
    maya: Profile, graph: SkillGraph, catalog: Catalog
) -> None:
    path = plan_for(maya, graph, catalog, overridden=True)

    assert summarize_path(path, graph) == OVERRIDDEN_PATH
    assert path.total_minutes == 744
    assert sessions(path.total_minutes, 20) == 38


def test_mayas_ai_path(maya: Profile, graph: SkillGraph, catalog: Catalog) -> None:
    path = plan_for(make_ai_profile(maya, graph, catalog), graph, catalog)

    assert summarize_path(path, graph) == AI_PATH
    assert path.total_minutes == 913
    assert sessions(path.total_minutes, 20) == 46
