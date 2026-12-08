import pytest

from receipts.domain.gap import Reason
from receipts.domain.own_goals import own_key
from receipts.domain.profile import Profile
from receipts.domain.skills import SkillGraph
from receipts.service.own_goals import describe_goal
from receipts.service.planning import change_gap, refresh_path
from receipts.service.profiles import load_profile
from receipts.service.session import Session
from tests.examiner.fakes import Script, make_goal_reader
from tests.service.readers import API_READING, FASTAPI_REDIS, make_reading

pytestmark = pytest.mark.usefixtures("key")

_OTHER = make_reading(("Redis", 3, "It is the cache."), ("Docker", 2, "It ships."))


def test_the_same_text_described_twice_keeps_one_goal_the_second_readings(
    session: Session, stored_maya: Profile, graph: SkillGraph
) -> None:
    describe_goal(
        session, stored_maya, FASTAPI_REDIS, agent=make_goal_reader(Script([API_READING]))
    )

    second = describe_goal(
        session, stored_maya, FASTAPI_REDIS, agent=make_goal_reader(Script([_OTHER]))
    )

    redis, docker = graph.resolve("Redis").id, graph.resolve("Docker").id
    assert list(second.goal.targets.items()) == [(redis, 3), (docker, 2)]
    stored = session.store.own_goals.get(stored_maya.id, own_key(FASTAPI_REDIS))
    assert stored == second.goal
    assert load_profile(session, "maya").goal == second.goal


def test_gap_and_path_work_on_an_own_goal(
    session: Session, stored_maya: Profile, graph: SkillGraph
) -> None:
    describe_goal(
        session, stored_maya, FASTAPI_REDIS, agent=make_goal_reader(Script([API_READING]))
    )
    profile = load_profile(session, "maya")

    gap = change_gap(session, profile)
    view = refresh_path(session, profile)

    wanted = {item.skill_id: item.target for item in gap.items if item.reason is Reason.GOAL}
    assert gap.goal == profile.goal
    assert wanted[graph.resolve("FastAPI").id] == 3
    assert wanted[graph.resolve("Redis").id] == 2
    assert {step.template.skill_id for step in view.path.steps} >= set(wanted)


def test_describing_a_goal_replans_with_the_goal_and_again_with_its_skills_changed(
    session: Session, stored_maya: Profile
) -> None:
    assert refresh_path(session, stored_maya).reason == "first plan"
    describe_goal(
        session, stored_maya, FASTAPI_REDIS, agent=make_goal_reader(Script([API_READING]))
    )
    assert refresh_path(session, load_profile(session, "maya")).reason == (
        f"goal changed to {FASTAPI_REDIS}"
    )

    describe_goal(session, stored_maya, FASTAPI_REDIS, agent=make_goal_reader(Script([_OTHER])))
    view = refresh_path(session, load_profile(session, "maya"))

    assert (view.revision, view.reason) == (3, "the goal's skills changed")
