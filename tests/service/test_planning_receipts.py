from datetime import date

import pytest

from receipts.domain.catalog import Catalog
from receipts.domain.profile import Profile
from receipts.domain.progress import PathDiff, Proof, StepState, progress
from receipts.domain.skills import SkillGraph
from receipts.errors import ReceiptsError
from receipts.service.planning import refresh_path, require_goal
from receipts.service.profiles import load_profile, set_goal
from receipts.service.session import Session
from tests.domain.golden_progress import MAYA_RECEIPTS
from tests.domain.paths import list_keys, make_ai_profile, plan_for
from tests.service.receipts import save_receipts

TODAY = date(2026, 12, 7)


@pytest.fixture
def golden_session(session: Session, stored_maya: Profile) -> Session:
    """The session after Maya's six golden receipts were stored on her first path."""
    view = refresh_path(session, stored_maya)
    save_receipts(session, stored_maya.id, view.path, MAYA_RECEIPTS)
    return session


def test_the_view_counts_the_stored_receipts(golden_session: Session, stored_maya: Profile) -> None:
    view = refresh_path(golden_session, stored_maya)

    state = view.progress
    assert state.by_proof == {
        Proof.CLAIMED: 1,
        Proof.EVIDENCED: 2,
        Proof.EXAMINED: 1,
        Proof.DEFENDED: 0,
        Proof.REJECTED: 1,
    }
    assert (state.done_minutes, state.remaining_minutes) == (148, 576)
    assert state.eta == date(2027, 1, 5)
    assert view.sessions == 29


def test_the_view_reads_states_notes_and_proven_levels_from_the_receipts(
    golden_session: Session, stored_maya: Profile, graph: SkillGraph
) -> None:
    state = refresh_path(golden_session, stored_maya).progress

    assert [entry.state for entry in state.steps[:6]] == [
        StepState.DONE,
        StepState.DONE,
        StepState.NEXT,
        StepState.SKIPPED,
        StepState.DONE,
        StepState.DONE,
    ]
    assert state.next is not None
    assert state.next.note == "The routes only use GET and POST."
    assert state.steps[5].exam_pending
    assert state.proven_levels == {graph.resolve("Python").id: 2, graph.resolve("FastAPI").id: 1}


def test_the_view_matches_progress_on_the_receipts_a_domain_test_builds(
    golden_session: Session, stored_maya: Profile
) -> None:
    view = refresh_path(golden_session, stored_maya)

    assert view.progress == progress(view.path, MAYA_RECEIPTS, 20, TODAY)


def test_a_replan_carries_the_receipts_of_steps_that_stay(
    golden_session: Session, stored_maya: Profile, graph: SkillGraph, catalog: Catalog
) -> None:
    first_keys = list_keys(refresh_path(golden_session, stored_maya).path)
    set_goal(golden_session, stored_maya, "ai-engineer-python")

    view = refresh_path(golden_session, load_profile(golden_session, "maya"))

    ai_path = plan_for(make_ai_profile(stored_maya, graph, catalog), graph, catalog)
    assert view.path == ai_path
    assert isinstance(view.diff, PathDiff)
    assert view.diff.carried == (
        "python:1:typed-functions",
        "fastapi:1:first-endpoints",
        "python:2:data-and-errors",
    )
    assert set(view.diff.removed) <= set(first_keys)
    assert (view.progress.done_minutes, view.progress.remaining_minutes) == (102, 811)
    assert view.progress.eta == date(2027, 1, 17)


def test_a_receipt_of_another_profile_counts_for_nobody_else(
    session: Session, stored_maya: Profile
) -> None:
    other = session.store.profiles.create("sam", 1, 30, None)
    view = refresh_path(session, stored_maya)
    save_receipts(session, other.id, view.path, MAYA_RECEIPTS)

    again = refresh_path(session, stored_maya)

    assert again.progress.done_minutes == 0
    assert again.progress.next is not None
    assert again.progress.next.step.key == "python:1:typed-functions"


def test_require_goal_returns_the_profiles_goal(stored_maya: Profile) -> None:
    assert require_goal(stored_maya) is stored_maya.goal


def test_require_goal_raises_for_a_profile_without_one(blank_maya: Profile) -> None:
    with pytest.raises(ReceiptsError) as raised:
        require_goal(blank_maya)

    assert raised.value.message == "maya has no goal yet."
    assert raised.value.hint == "Run receipts profile goal set GOAL; receipts goals lists them."
