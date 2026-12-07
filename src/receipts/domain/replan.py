"""What a path was planned from, and how to say what changed between two plans."""

import hashlib
import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Self

from receipts.domain.catalog import Catalog
from receipts.domain.gap import GapOverrides
from receipts.domain.profile import Goal, Profile
from receipts.domain.skills import SkillGraph


@dataclass(frozen=True, slots=True)
class PlanInputs:
    """Everything a path depends on: the goal, the overrides, the profile's levels, the catalog."""

    goal_key: str
    goal_title: str
    targets: Mapping[int, int]
    added: Mapping[int, int]
    removed: frozenset[int]
    levels: Mapping[int, int]
    catalog_version: str

    def to_json(self) -> str:
        """Return the inputs as JSON with sorted keys, so equal inputs give equal text."""
        return json.dumps(
            {
                "goal_key": self.goal_key,
                "goal_title": self.goal_title,
                "targets": dict(self.targets),
                "added": dict(self.added),
                "removed": sorted(self.removed),
                "levels": dict(self.levels),
                "catalog_version": self.catalog_version,
            },
            sort_keys=True,
        )

    @classmethod
    def from_json(cls, text: str) -> Self:
        """Return the inputs that `to_json` wrote."""
        data = json.loads(text)
        return cls(
            goal_key=data["goal_key"],
            goal_title=data["goal_title"],
            targets=_read_levels(data["targets"]),
            added=_read_levels(data["added"]),
            removed=frozenset(data["removed"]),
            levels=_read_levels(data["levels"]),
            catalog_version=data["catalog_version"],
        )

    def fingerprint(self) -> str:
        """Return a hash that changes exactly when an input does."""
        return hashlib.sha256(self.to_json().encode()).hexdigest()


def _read_levels(raw: Mapping[str, int]) -> dict[int, int]:
    """Turn JSON's string keys back into skill ids."""
    return {int(skill_id): level for skill_id, level in raw.items()}


def plan_inputs(
    profile: Profile, goal: Goal, overrides: GapOverrides, catalog: Catalog
) -> PlanInputs:
    """Collect what a path for this profile and goal is planned from."""
    return PlanInputs(
        goal_key=goal.key,
        goal_title=goal.title,
        targets=dict(goal.targets),
        added=dict(overrides.added),
        removed=overrides.removed,
        levels={skill_id: known.level for skill_id, known in profile.skills.items()},
        catalog_version=catalog.version,
    )


def describe_change(old: PlanInputs | None, new: PlanInputs, graph: SkillGraph) -> str:
    """Say what changed between two plans, kind by kind, in the order the spec lists them."""

    def sort_by_name(skill_ids: Iterable[int]) -> list[int]:
        return sorted(skill_ids, key=lambda skill_id: graph[skill_id].name.casefold())

    if old is None:
        return "first plan"
    changes: list[str] = []
    if old.goal_key != new.goal_key:
        changes.append(f"goal changed to {new.goal_title}")
    changes += [f"added {graph[i].name}" for i in sort_by_name(new.added.keys() - old.added.keys())]
    retargeted = (i for i in new.added.keys() & old.added.keys() if new.added[i] != old.added[i])
    changes += [f"{graph[i].name} target set to {new.added[i]}" for i in sort_by_name(retargeted)]
    changes += [
        f"no longer adding {graph[i].name}"
        for i in sort_by_name(old.added.keys() - new.added.keys())
    ]
    changes += [f"removed {graph[i].name}" for i in sort_by_name(new.removed - old.removed)]
    changes += [f"brought back {graph[i].name}" for i in sort_by_name(old.removed - new.removed)]
    releveled = (i for i, level in new.levels.items() if level != old.levels.get(i, 0))
    changes += [f"{graph[i].name} level set to {new.levels[i]}" for i in sort_by_name(releveled)]
    dropped = old.levels.keys() - new.levels.keys()
    changes += [f"{graph[i].name} dropped from your skills" for i in sort_by_name(dropped)]
    if old.catalog_version != new.catalog_version:
        changes.append("the catalog changed")
    return "; ".join(changes) or "replanned on request"
