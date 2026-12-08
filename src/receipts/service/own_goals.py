"""Use case: set a goal in the learner's own words, read by the examiner or by keywords."""

from collections.abc import Mapping
from dataclasses import dataclass

from pydantic_ai import Agent

from receipts.domain.own_goals import KEYWORD_LEVEL, match_words, own_goal
from receipts.domain.profile import Goal, Profile
from receipts.errors import ReceiptsError, mask_home
from receipts.evidence.redact import redact
from receipts.examiner.schema import GoalContext, GoalReading
from receipts.examiner.service import read_goal
from receipts.service.session import Session

_MIN_CHARACTERS = 3
_MAX_CHARACTERS = 200


@dataclass(frozen=True, slots=True)
class GoalDescribed:
    """The goal that was set, and how the words were read."""

    goal: Goal
    reasons: Mapping[int, str]  # skill id → the examiner's why; empty for a word match
    model: str | None  # the model that read it; None for a word match
    failed_models: tuple[str, ...]  # the models that failed before `model` answered
    failure: str | None  # why the examiner didn't read it; None when it did


def describe_goal(
    session: Session,
    profile: Profile,
    text: str,
    *,
    agent: Agent[GoalContext, GoalReading] | None = None,
) -> GoalDescribed:
    """Set the profile's goal to the words, read onto the graph's skills, and store it."""
    words = redact(mask_home(" ".join(text.split())))
    if not _MIN_CHARACTERS <= len(words) <= _MAX_CHARACTERS or not any(map(str.isalpha, words)):
        raise ReceiptsError(
            f"Describe the goal in {_MIN_CHARACTERS} to {_MAX_CHARACTERS} characters.",
            'For example: receipts profile goal describe "a FastAPI service with Redis"',
        )
    graph = session.graph
    names = tuple(skill.name for skill in graph)
    answer = read_goal(GoalContext(words, names), session.settings, agent=agent)
    reasons: dict[int, str] = {}
    if answer.output is not None:
        targets: dict[int, int] = {}
        for named in answer.output.skills:
            skill_id = graph.resolve(named.name).id
            targets[skill_id] = named.level
            reasons[skill_id] = named.why
    else:
        targets = dict.fromkeys(match_words(words, graph), KEYWORD_LEVEL)
        if not targets:
            raise ReceiptsError(
                f"No skill in the graph matches '{words}'.",
                f"The examiner couldn't read it ({answer.failure}). Name a tool or two, such as "
                "FastAPI or Redis, or run receipts goals.",
            )
    goal = own_goal(words, targets)
    session.store.own_goals.save(profile.id, goal)
    session.store.profiles.update(profile.id, goal_key=goal.key)
    return GoalDescribed(goal, reasons, answer.model, answer.failed_models, answer.failure)
