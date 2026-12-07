"""A learner's profile and the goal they work toward."""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum, auto
from pathlib import Path

LEVEL_NAMES = {1: "Basics", 2: "Working", 3: "Practitioner", 4: "Advanced", 5: "Expert"}


class GoalKind(StrEnum):
    """Where a goal comes from."""

    ROLE = auto()
    PROJECT = auto()
    STACK = auto()


@dataclass(frozen=True, slots=True)
class Goal:
    """What to learn: a target level for each skill, in order."""

    kind: GoalKind
    key: str
    title: str
    targets: Mapping[int, int]


@dataclass(frozen=True, slots=True)
class SkillLevel:
    """How well a profile knows one skill."""

    skill_id: int
    level: int
    years: float


@dataclass(frozen=True, slots=True)
class Profile:
    """A learner: their skills, their pace and their goal."""

    id: int
    handle: str
    experience_years: float
    daily_minutes: int
    skills: Mapping[int, SkillLevel]
    goal: Goal | None

    def level(self, skill_id: int) -> int:
        """Return the level of a skill, or 0 when the profile lacks it."""
        known = self.skills.get(skill_id)
        return known.level if known is not None else 0


@dataclass(frozen=True, slots=True)
class RepoLink:
    """A practice repository linked to a profile, and how far its commits have been scanned."""

    id: int
    profile_id: int
    root: Path
    baseline_sha: str | None
    cursor_sha: str | None
    remote_url: str | None
