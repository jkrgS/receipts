"""Helpers the service tests share: Maya, created through the use cases the CLI calls."""

from pathlib import Path

from receipts.domain.profile import Profile, RepoLink
from receipts.service.profiles import create_profile, load_profile, remove_skill, set_skill
from receipts.service.session import Session
from tests.personas import MAYA_SKILLS


def create_maya(
    session: Session, here: Path, goal_text: str | None = "python-backend"
) -> tuple[Profile, RepoLink | None]:
    """Create Maya's profile, with no skills yet, in the repository around `here` if any."""
    return create_profile(
        session, "maya", years=5, daily_minutes=20, goal_text=goal_text, here=here
    )


def add_maya(session: Session, here: Path, goal_text: str | None = "python-backend") -> Profile:
    """Create Maya with her ten skills, and return her as the store holds her."""
    profile, _ = create_maya(session, here, goal_text)
    for name, (level, years) in MAYA_SKILLS.items():
        set_skill(session, profile, name, level, years)
    return load_profile(session, "maya")


def drop_git(session: Session, profile: Profile) -> Profile:
    """Remove the Git skill, so Git level 1 is on the path, and return the profile as stored."""
    remove_skill(session, profile, "Git")
    return load_profile(session, profile.handle)
