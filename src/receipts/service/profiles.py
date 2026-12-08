"""Use cases for profiles: create, load, switch, edit their skills and goal, link repositories."""

import re
from dataclasses import dataclass
from pathlib import Path

from receipts.domain.own_goals import is_own_key
from receipts.domain.profile import Goal, Profile, RepoLink
from receipts.domain.skills import Skill
from receipts.errors import ReceiptsError, format_path
from receipts.evidence.git import GitRepo, NotAGitRepoError
from receipts.service.session import Session
from receipts.store.profiles import StoredProfile

_HANDLE = re.compile(r"[a-z0-9][a-z0-9_-]{0,31}")


@dataclass(frozen=True, slots=True)
class _RepoReading:
    """What linking a repository stores, read before anything is written."""

    root: Path
    baseline_sha: str | None
    remote_url: str | None


def create_profile(
    session: Session,
    handle: str,
    *,
    years: float,
    daily_minutes: int,
    goal_text: str | None,
    here: Path,
) -> tuple[Profile, RepoLink | None]:
    """Create a profile, make it active, and link the repository around `here` if there is one."""
    if not _HANDLE.fullmatch(handle):
        raise ReceiptsError(
            "A handle is 1 to 32 lowercase letters, digits, - or _, "
            "and starts with a letter or digit."
        )
    if session.store.profiles.get(handle) is not None:
        raise ReceiptsError(
            f"A profile named '{handle}' already exists.", f"Run receipts profile use {handle}."
        )
    goal = session.catalog.goal(goal_text, session.graph) if goal_text is not None else None
    try:
        reading = _read_repo(GitRepo.discover(here), all_history=False)
    except NotAGitRepoError:
        reading = None

    stored = session.store.profiles.create(
        handle, years, daily_minutes, goal.key if goal is not None else None
    )
    session.store.profiles.set_active(handle)
    link = _store_link(session, stored.id, reading) if reading is not None else None
    return _make_profile(session, stored), link


def load_profile(session: Session, handle: str | None) -> Profile:
    """Return the profile with this handle, or the active one when no handle is given."""
    if handle is None:
        handle = session.store.profiles.get_active_handle()
    if handle is None:
        raise ReceiptsError("No profile yet.", "Run receipts init.")
    stored = session.store.profiles.get(handle)
    if stored is None:
        raise _make_unknown_profile_error(handle)
    return _make_profile(session, stored)


def list_profiles(session: Session) -> tuple[list[Profile], str | None]:
    """Return every profile, by handle, and the handle of the active one."""
    profiles = [_make_profile(session, stored) for stored in session.store.profiles.list_all()]
    return profiles, session.store.profiles.get_active_handle()


def list_repos(session: Session, profile: Profile) -> list[RepoLink]:
    """Return the profile's linked repositories, by root."""
    return session.store.repos.list_for(profile.id)


def use_profile(session: Session, handle: str) -> None:
    """Make the profile with this handle the active one."""
    if session.store.profiles.get(handle) is None:
        raise _make_unknown_profile_error(handle)
    session.store.profiles.set_active(handle)


def set_skill(
    session: Session, profile: Profile, skill_text: str, level: int, years: float
) -> Skill:
    """Set a skill's level and years on the profile; the text may be a name, slug, id or alias."""
    skill = session.graph.resolve(skill_text)
    session.store.profiles.set_skill(profile.id, skill.id, level, years)
    return skill


def remove_skill(session: Session, profile: Profile, skill_text: str) -> Skill:
    """Remove a skill from the profile, or raise when the profile never had it."""
    skill = session.graph.resolve(skill_text)
    if not session.store.profiles.remove_skill(profile.id, skill.id):
        raise ReceiptsError(f"{profile.handle} has no {skill.name} skill.")
    return skill


def set_goal(session: Session, profile: Profile, goal_text: str) -> Goal:
    """Make the goal that the text names the profile's goal."""
    goal = session.catalog.goal(goal_text, session.graph)
    session.store.profiles.update(profile.id, goal_key=goal.key)
    return goal


def set_daily_minutes(session: Session, profile: Profile, minutes: int) -> None:
    """Set the profile's daily time budget."""
    session.store.profiles.update(profile.id, daily_minutes=minutes)


def link_repo(session: Session, profile: Profile, start: Path, *, all_history: bool) -> RepoLink:
    """Link the repository around `start`; with `all_history`, every commit counts."""
    reading = _read_repo(GitRepo.discover(start), all_history=all_history)
    if any(link.root == reading.root for link in list_repos(session, profile)):
        raise ReceiptsError(f"{format_path(reading.root)} is already linked.")
    return _store_link(session, profile.id, reading)


def _read_repo(repo: GitRepo, *, all_history: bool) -> _RepoReading:
    """Read the repository's root, baseline (its HEAD unless `all_history`) and remote."""
    baseline = None if all_history else repo.head()
    return _RepoReading(repo.root, baseline, repo.remote_url())


def _store_link(session: Session, profile_id: int, reading: _RepoReading) -> RepoLink:
    """Store a link to a repository that has been read."""
    return session.store.repos.link(
        profile_id, reading.root, reading.baseline_sha, reading.remote_url
    )


def _make_profile(session: Session, stored: StoredProfile) -> Profile:
    """Turn a stored profile into a domain profile, resolving its goal."""
    return Profile(
        stored.id,
        stored.handle,
        stored.experience_years,
        stored.daily_minutes,
        stored.skills,
        _read_goal(session, stored),
    )


def _read_goal(session: Session, stored: StoredProfile) -> Goal | None:
    """Return the goal a stored key names: an own goal from the store, else a catalog goal."""
    if (key := stored.goal_key) is None:
        return None
    if not is_own_key(key):
        return session.catalog.goal(key, session.graph)
    if (goal := session.store.own_goals.get(stored.id, key)) is None:
        raise ReceiptsError(
            f"{stored.handle}'s goal is missing.",
            "Run receipts profile goal set GOAL or receipts profile goal describe TEXT.",
        )
    return goal


def _make_unknown_profile_error(handle: str) -> ReceiptsError:
    """Return the error for a handle that no profile has."""
    return ReceiptsError(f"No profile named '{handle}'.", "Run receipts profile list.")
