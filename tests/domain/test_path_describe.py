from receipts.domain.catalog import Catalog
from receipts.domain.path import describe_skill, describe_step
from receipts.domain.profile import Profile
from receipts.domain.skills import SkillGraph
from tests.domain.paths import plan_for


def test_a_step_reads_as_its_skill_and_level(
    maya: Profile, graph: SkillGraph, catalog: Catalog
) -> None:
    steps = plan_for(maya, graph, catalog).steps

    assert describe_skill(steps[0], graph) == "Python 1"
    assert describe_skill(steps[2], graph) == "REST API 1"


def test_a_step_reads_as_its_title_with_its_skill_and_level(
    maya: Profile, graph: SkillGraph, catalog: Catalog
) -> None:
    path = plan_for(maya, graph, catalog)

    assert describe_step(path.steps[0], graph) == "Typed functions and modules (Python 1)"
    assert describe_step(path.steps[2], graph) == (
        "Resource routes with the right verbs (REST API 1)"
    )
