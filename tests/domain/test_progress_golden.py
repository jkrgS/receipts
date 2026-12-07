from datetime import date

from receipts.domain.catalog import Catalog
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof, StepState, progress
from receipts.domain.skills import SkillGraph
from tests.domain.golden_progress import MAYA_RECEIPTS
from tests.domain.paths import make_ai_profile, plan_for
from tests.domain.progresses import TODAY

PROVEN = {"Python": 2, "FastAPI": 1}


def test_mayas_golden_progress(maya: Profile, graph: SkillGraph, catalog: Catalog) -> None:
    path = plan_for(maya, graph, catalog)

    result = progress(path, MAYA_RECEIPTS, 20, TODAY)

    done, skipped, todo = StepState.DONE, StepState.SKIPPED, StepState.TODO
    assert [entry.state for entry in result.steps] == [
        *(done, done, StepState.NEXT, skipped, done, done),
        *[todo] * 11,
    ]
    assert result.next is not None
    assert (result.next.step.key, result.next.note) == (
        "rest-api:1:resource-routes",
        "The routes only use GET and POST.",
    )
    assert [entry.exam_pending for entry in result.steps] == [False] * 5 + [True] + [False] * 11
    assert dict(result.by_proof) == {
        Proof.CLAIMED: 1,
        Proof.EVIDENCED: 2,
        Proof.EXAMINED: 1,
        Proof.DEFENDED: 0,
        Proof.REJECTED: 1,
    }
    assert (result.done_minutes, result.remaining_minutes) == (148, 576)
    assert result.eta == date(2027, 1, 5)
    assert {
        graph[skill_id].name: level for skill_id, level in result.proven_levels.items()
    } == PROVEN
    assert list(result.proven_levels) == [graph.resolve(name).id for name in PROVEN]


def test_mayas_ai_path_progress(maya: Profile, graph: SkillGraph, catalog: Catalog) -> None:
    path = plan_for(make_ai_profile(maya, graph, catalog), graph, catalog)

    result = progress(path, MAYA_RECEIPTS, 20, TODAY)

    done, todo = StepState.DONE, StepState.TODO
    assert [entry.state for entry in result.steps] == [
        *(StepState.NEXT, done, done, todo, todo, todo, todo, done),
        *[todo] * 7,
    ]
    assert dict(result.by_proof) == {
        Proof.CLAIMED: 0,
        Proof.EVIDENCED: 2,
        Proof.EXAMINED: 1,
        Proof.DEFENDED: 0,
        Proof.REJECTED: 0,
    }
    assert (result.done_minutes, result.remaining_minutes) == (102, 811)
    assert result.eta == date(2027, 1, 17)
    assert {
        graph[skill_id].name: level for skill_id, level in result.proven_levels.items()
    } == PROVEN
