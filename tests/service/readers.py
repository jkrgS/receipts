"""Helpers the own-goal tests share: a fake goal reader, and its readings."""

import pytest

from receipts.domain.profile import Profile
from receipts.examiner.schema import GoalReading, GoalSkill
from receipts.service.session import Session
from tests.examiner.fakes import Script, Step, make_goal_reader
from tests.service.examining import set_key

SLACK = "a Slack bot that summarizes threads"
FASTAPI_REDIS = "a FastAPI service with Redis"
OFFLINE = "examiner offline: ANTHROPIC_API_KEY is not set"


def make_reading(*skills: tuple[str, int, str]) -> GoalReading:
    """Build a reading from (name, level, why) triples."""
    return GoalReading(skills=[GoalSkill(name=n, level=lv, why=why) for n, lv, why in skills])


API_READING = make_reading(
    ("Python", 3, "It runs the service."),
    ("FastAPI", 3, "It serves the API."),
    ("Redis", 2, "It caches."),
)


def use_reader(
    monkeypatch: pytest.MonkeyPatch, *steps: Step, name: str = "fake-examiner"
) -> Script:
    """Set a fake key and answer every goal reading from a scripted model; count its calls."""
    set_key(monkeypatch)
    script = Script(steps, name)
    monkeypatch.setattr(
        "receipts.examiner.service.build_goal_reader", lambda *_args: make_goal_reader(script)
    )
    return script


def goal_key(session: Session, profile: Profile) -> str | None:
    """Return the goal key the store holds for the profile."""
    stored = session.store.profiles.get(profile.handle)
    assert stored is not None
    return stored.goal_key
