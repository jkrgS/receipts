import pytest
from pydantic_ai.exceptions import ModelAPIError

from receipts.domain.own_goals import KEYWORD_LEVEL, own_goal, own_key
from receipts.domain.profile import GoalKind, Profile
from receipts.domain.skills import SkillGraph
from receipts.service.own_goals import GoalDescribed, describe_goal
from receipts.service.profiles import load_profile
from receipts.service.session import Session
from tests.examiner.fakes import Script, make_goal_reader
from tests.service.readers import API_READING, FASTAPI_REDIS, OFFLINE, goal_key, make_reading

pytestmark = pytest.mark.usefixtures("key")


def _ids(graph: SkillGraph, *names: str) -> list[int]:
    return [graph.resolve(name).id for name in names]


def test_a_reading_becomes_the_profiles_goal_with_its_targets_levels_and_reasons(
    session: Session, stored_maya: Profile, graph: SkillGraph
) -> None:
    agent = make_goal_reader(Script([API_READING]))

    described = describe_goal(session, stored_maya, FASTAPI_REDIS, agent=agent)

    python, fastapi, redis = _ids(graph, "Python", "FastAPI", "Redis")
    expected = own_goal(FASTAPI_REDIS, {python: 3, fastapi: 3, redis: 2})
    assert described == GoalDescribed(
        expected,
        {python: "It runs the service.", fastapi: "It serves the API.", redis: "It caches."},
        "fake-examiner",
        (),
        None,
    )
    assert list(described.goal.targets.items()) == [(python, 3), (fastapi, 3), (redis, 2)]
    assert described.goal.kind is GoalKind.PROJECT
    assert session.store.own_goals.get(stored_maya.id, expected.key) == expected
    assert goal_key(session, stored_maya) == own_key(FASTAPI_REDIS)
    assert load_profile(session, "maya").goal == expected


def test_the_models_that_failed_first_are_kept(session: Session, stored_maya: Profile) -> None:
    primary = Script([ModelAPIError("first", "down")], "first")
    agent = make_goal_reader(primary, Script([API_READING], "second"))

    described = describe_goal(session, stored_maya, FASTAPI_REDIS, agent=agent)

    assert (described.model, described.failed_models) == ("second", ("first",))


def test_without_a_key_the_skills_the_words_name_stand_in_at_level_two(
    session: Session,
    stored_maya: Profile,
    graph: SkillGraph,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    script = Script([API_READING])
    text = "a FastAPI service with Redis and pytest"

    described = describe_goal(session, stored_maya, text, agent=make_goal_reader(script))

    ids = _ids(graph, "FastAPI", "Redis", "Automation Testing")
    assert described.goal == own_goal(text, dict.fromkeys(ids, KEYWORD_LEVEL))
    assert list(described.goal.targets) == ids
    assert (described.reasons, described.model, described.failed_models) == ({}, None, ())
    assert described.failure == OFFLINE
    assert script.calls == 0
    assert session.store.own_goals.get(stored_maya.id, described.goal.key) == described.goal
    assert goal_key(session, stored_maya) == described.goal.key


def test_a_reading_the_graph_cannot_hold_falls_back_to_the_words(
    session: Session, stored_maya: Profile
) -> None:
    script = Script([make_reading(("Cobol", 2, "Old."))])

    described = describe_goal(session, stored_maya, FASTAPI_REDIS, agent=make_goal_reader(script))

    assert described.failure == (
        "the examiner's answers named skills outside the graph after 3 tries"
    )
    assert described.model is None
    assert len(described.goal.targets) == 2
