"""Use cases for the gap and the path: change the overrides, and plan again when inputs change."""

from collections.abc import Sequence
from dataclasses import dataclass

from receipts.domain.gap import Gap, compute_gap
from receipts.domain.path import LearningPath, plan_path
from receipts.domain.profile import Goal, Profile
from receipts.domain.progress import PathDiff, Progress, path_diff, progress, sessions
from receipts.domain.receipts import view_receipts
from receipts.domain.replan import describe_change, plan_inputs
from receipts.domain.skills import Skill
from receipts.errors import ReceiptsError
from receipts.service.session import Session

_MAX_LEVEL = 5


@dataclass(frozen=True, slots=True)
class PathView:
    """The current path with its revision, what changed to make it, and where the learner is."""

    path: LearningPath
    revision: int
    reason: str
    diff: PathDiff | None
    progress: Progress
    sessions: int


def change_gap(
    session: Session,
    profile: Profile,
    *,
    add: Sequence[str] = (),
    remove: Sequence[str] = (),
    reset: bool = False,
) -> Gap:
    """Store the overrides given, resetting first when asked, and return the resulting gap."""
    goal = require_goal(profile)
    removals = [session.graph.resolve(text) for text in remove]
    additions = [_parse_addition(session, profile, text) for text in add]
    clashing = {skill.id for skill in removals} & {skill.id for skill, _ in additions}
    if clashing:
        name = session.graph[min(clashing)].name
        raise ReceiptsError(f"{name} can't be both added and removed.")

    overrides = session.store.overrides
    if reset:
        overrides.clear(profile.id)
    for skill in removals:
        overrides.set(profile.id, skill.id, "remove", None)
    for skill, level in additions:
        overrides.set(profile.id, skill.id, "add", level)
    return compute_gap(profile, goal, session.graph, session.catalog, overrides.get(profile.id))


def refresh_path(session: Session, profile: Profile, *, force: bool = False) -> PathView:
    """Plan the profile's path and save a new revision when its inputs or steps changed."""
    goal = require_goal(profile)
    graph, catalog, paths = session.graph, session.catalog, session.store.paths
    overrides = session.store.overrides.get(profile.id)
    path = plan_path(compute_gap(profile, goal, graph, catalog, overrides), graph, catalog)
    inputs = plan_inputs(profile, goal, overrides, catalog)

    receipts = view_receipts(session.store.receipts.list_for(profile.id))
    current = paths.get_current(profile.id)
    current_keys = [step.key for step in current.steps] if current is not None else []
    new_keys = [step.key for step in path.steps]
    same_inputs = current is not None and current.fingerprint == inputs.fingerprint()
    if current is not None and same_inputs and not force and current_keys == new_keys:
        revision, reason, diff = current.revision, current.reason, None
    else:
        reason = (
            "the planner changed"
            if same_inputs and current_keys != new_keys
            else describe_change(current.inputs if current else None, inputs, graph)
        )
        revision = paths.save(profile.id, path, inputs, reason).revision
        diff = path_diff(current_keys, path, receipts) if current is not None else None

    state = progress(path, receipts, profile.daily_minutes, session.today)
    return PathView(
        path,
        revision,
        reason,
        diff,
        state,
        sessions(state.remaining_minutes, profile.daily_minutes),
    )


def require_goal(profile: Profile) -> Goal:
    """Return the profile's goal, or raise when it has none."""
    if profile.goal is None:
        raise ReceiptsError(
            f"{profile.handle} has no goal yet.",
            "Run receipts profile goal set GOAL; receipts goals lists them.",
        )
    return profile.goal


def _parse_addition(session: Session, profile: Profile, text: str) -> tuple[Skill, int]:
    """Split `SKILL[:LEVEL]` into a skill and its target level."""
    name, sep, tail = text.rpartition(":")
    if not sep or not tail.isdecimal():
        skill = session.graph.resolve(text)
        return skill, min(_MAX_LEVEL, profile.level(skill.id) + 1)
    level = int(tail)
    if not 1 <= level <= _MAX_LEVEL:
        raise ReceiptsError(f"A level is 1 to 5, not {level}.")
    return session.graph.resolve(name), level
