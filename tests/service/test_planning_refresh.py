from datetime import date
from pathlib import Path

import pytest

from receipts.domain.catalog import Catalog
from receipts.domain.path import LearningPath
from receipts.domain.profile import Profile
from receipts.domain.progress import PathDiff, progress
from receipts.domain.replan import plan_inputs
from receipts.domain.skills import SkillGraph
from receipts.errors import ReceiptsError
from receipts.service.planning import PathView, change_gap, refresh_path
from receipts.service.profiles import (
    load_profile,
    set_daily_minutes,
    set_goal,
    set_skill,
)
from receipts.service.session import Session
from tests.domain.gaps import NO_OVERRIDES
from tests.domain.paths import list_keys, make_ai_profile, plan_for
from tests.service.maya import add_maya


@pytest.fixture
def first_view(session: Session, stored_maya: Profile) -> PathView:
    """The view of Maya's first refresh."""
    return refresh_path(session, stored_maya)


def test_the_first_refresh_saves_revision_one_with_no_diff(
    session: Session, stored_maya: Profile, graph: SkillGraph, catalog: Catalog
) -> None:
    view = refresh_path(session, stored_maya)

    path = plan_for(stored_maya, graph, catalog)
    assert view == PathView(
        path, 1, "first plan", None, progress(path, {}, 20, date(2026, 12, 7)), 37
    )
    saved = session.store.paths.get_current(stored_maya.id)
    assert saved is not None
    assert [step.key for step in saved.steps] == list_keys(path)


def test_the_first_view_counts_the_minutes_sessions_and_eta(first_view: PathView) -> None:
    assert first_view.progress.remaining_minutes == 724
    assert first_view.progress.eta == date(2027, 1, 13)
    assert first_view.sessions == 37


def test_a_second_refresh_with_nothing_changed_saves_nothing(
    session: Session, stored_maya: Profile, first_view: PathView
) -> None:
    again = refresh_path(session, stored_maya)

    assert again == first_view
    assert session.store.paths.get_revision(stored_maya.id, 2) is None


def test_new_overrides_save_revision_two_with_a_diff(
    session: Session, stored_maya: Profile, first_view: PathView
) -> None:
    change_gap(session, stored_maya, add=["Kubernetes"], remove=["GitHub Actions"])

    view = refresh_path(session, stored_maya)

    kept = tuple(key for key in list_keys(first_view.path) if key != "github-actions:1:ci")
    assert (view.revision, view.reason) == (2, "added Kubernetes; removed GitHub Actions")
    assert view.diff == PathDiff(("kubernetes:1:practice-l1",), ("github-actions:1:ci",), kept, ())
    assert refresh_path(session, stored_maya) == PathView(
        view.path, 2, view.reason, None, view.progress, view.sessions
    )


def test_a_changed_skill_level_replans(
    session: Session, stored_maya: Profile, first_view: PathView
) -> None:
    set_skill(session, stored_maya, "Python", 3, 1)

    view = refresh_path(session, load_profile(session, "maya"))

    old_keys = list_keys(first_view.path)
    assert (view.revision, view.reason) == (2, "Python level set to 3")
    assert view.diff == PathDiff(
        (),
        tuple(key for key in old_keys if key.startswith("python:")),
        tuple(key for key in old_keys if not key.startswith("python:")),
        (),
    )


def test_an_input_that_leaves_the_steps_alone_still_saves_a_revision(
    session: Session, stored_maya: Profile, first_view: PathView
) -> None:
    set_skill(session, stored_maya, "Java", 2, 1)

    view = refresh_path(session, load_profile(session, "maya"))

    assert (view.revision, view.reason) == (2, "Java level set to 2")
    assert view.diff == PathDiff((), (), tuple(list_keys(first_view.path)), ())


def test_a_new_goal_replans_and_the_diff_says_what_carries_over(
    session: Session,
    stored_maya: Profile,
    first_view: PathView,
    graph: SkillGraph,
    catalog: Catalog,
) -> None:
    set_goal(session, stored_maya, "ai-engineer-python")

    view = refresh_path(session, load_profile(session, "maya"))

    old_keys = list_keys(first_view.path)
    ai_path = plan_for(make_ai_profile(stored_maya, graph, catalog), graph, catalog)
    new_keys = list_keys(ai_path)
    assert view.path == ai_path
    assert (view.revision, view.reason) == (2, "goal changed to AI engineer (Python)")
    assert view.diff == PathDiff(
        tuple(key for key in new_keys if key not in old_keys),
        tuple(key for key in old_keys if key not in new_keys),
        tuple(key for key in new_keys if key in old_keys),
        (),
    )
    assert (len(view.diff.added), len(view.diff.removed), len(view.diff.kept)) == (10, 12, 5)


def test_force_saves_a_revision_even_when_nothing_changed(
    session: Session, stored_maya: Profile, first_view: PathView
) -> None:
    view = refresh_path(session, stored_maya, force=True)

    assert (view.revision, view.reason) == (2, "replanned on request")
    assert view.diff == PathDiff((), (), tuple(list_keys(first_view.path)), ())


def test_the_same_inputs_with_other_steps_say_the_planner_changed(
    session: Session,
    stored_maya: Profile,
    first_view: PathView,
    catalog: Catalog,
    graph: SkillGraph,
) -> None:
    older = LearningPath(first_view.path.goal, first_view.path.steps[:-1])
    goal = catalog.goal("python-backend", graph)
    inputs = plan_inputs(stored_maya, goal, NO_OVERRIDES, catalog)
    session.store.paths.save(stored_maya.id, older, inputs, "an older planner")

    view = refresh_path(session, stored_maya)

    keys = list_keys(first_view.path)
    assert (view.revision, view.reason) == (3, "the planner changed")
    assert view.diff == PathDiff((keys[-1],), (), tuple(keys[:-1]), ())


def test_the_daily_budget_moves_the_eta_but_not_the_path(
    session: Session, stored_maya: Profile, first_view: PathView
) -> None:
    set_daily_minutes(session, stored_maya, 45)

    view = refresh_path(session, load_profile(session, "maya"))

    assert (view.revision, view.diff, view.path) == (1, None, first_view.path)
    assert (view.sessions, view.progress.eta) == (17, date(2026, 12, 24))


def test_refresh_without_a_goal_asks_for_one_and_saves_nothing(
    session: Session, plain_folder: Path
) -> None:
    blank = add_maya(session, plain_folder, None)

    with pytest.raises(ReceiptsError) as failure:
        refresh_path(session, blank)

    assert (failure.value.message, failure.value.hint) == (
        "maya has no goal yet.",
        "Run receipts profile goal set GOAL; receipts goals lists them.",
    )
    assert session.store.paths.get_current(blank.id) is None
