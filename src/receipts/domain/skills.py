"""Skills, their prerequisites, and the lookup that turns user text into a skill."""

import difflib
import re
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass

from receipts.errors import ReceiptsError

_SPECIAL_SLUGS = {"C#": "csharp", "C++": "cpp", ".NET": "dotnet", ".NET Core": "dotnet-core"}


def slug(name: str) -> str:
    """Return the lowercase, hyphenated identifier of a skill name."""
    if (special := _SPECIAL_SLUGS.get(name)) is not None:
        return special
    return re.sub(r"[^a-z0-9]+", "-", name.lower().replace(".js", "js").replace(".", "")).strip("-")


@dataclass(frozen=True, slots=True)
class Skill:
    """One entry of skills.json."""

    id: int
    name: str
    slug: str
    parent_id: int | None


@dataclass(frozen=True, slots=True)
class Prerequisite:
    """A skill to learn first, and the reason."""

    skill_id: int
    why: str


class UnknownSkill(ReceiptsError):  # noqa: N818 (the specs name it, and it says what was not found)
    """Text that names no skill, with the closest names."""

    def __init__(self, text: str, suggestions: Sequence[str]) -> None:
        hint = (
            f"Did you mean {', '.join(suggestions)}?"
            if suggestions
            else "Use a skill name from skills.json, such as Python or REST API."
        )
        super().__init__(f"No skill matches '{text}'.", hint)
        self.text = text
        self.suggestions = tuple(suggestions)


class SkillGraph:
    """The skills, with their prerequisites and the names that resolve to them."""

    def __init__(
        self,
        skills: Iterable[Skill],
        builds_on: Collection[int],
        extra: Mapping[int, Sequence[Prerequisite]],
        aliases: Mapping[str, int],
    ) -> None:
        self._skills = {skill.id: skill for skill in skills}
        self._builds_on = frozenset(builds_on)
        self._extra = extra
        self._by_slug = {skill.slug: skill for skill in self._skills.values()}
        self._by_name = {skill.name.casefold(): skill for skill in self._skills.values()}
        self._by_alias = {alias: self._skills[skill_id] for alias, skill_id in aliases.items()}
        self._suggestable = {
            candidate: skill.name
            for skill in self._skills.values()
            for candidate in (skill.name.casefold(), skill.slug)
        }

    def __getitem__(self, skill_id: int) -> Skill:
        return self._skills[skill_id]

    def __iter__(self) -> Iterator[Skill]:
        return iter(self._skills.values())

    def prerequisites(self, skill_id: int) -> tuple[Prerequisite, ...]:
        """Return the parent, when the skill builds on it, then the extra edges."""
        skill = self._skills[skill_id]
        foundation: tuple[Prerequisite, ...] = ()
        if skill_id in self._builds_on and skill.parent_id is not None:
            parent = self._skills[skill.parent_id]
            why = f"{parent.name} is the foundation of {skill.name}."
            foundation = (Prerequisite(parent.id, why),)
        return (*foundation, *self._extra.get(skill_id, ()))

    def resolve(self, text: str) -> Skill:
        """Return the skill that an id, slug, name or alias names."""
        key = text.strip().casefold()
        by_id = self._skills.get(int(key)) if key.isdecimal() else None
        if found := by_id or self._by_slug.get(key) or self._by_name.get(key):
            return found
        if (aliased := self._by_alias.get(key)) is not None:
            return aliased
        close = difflib.get_close_matches(key, self._suggestable, n=3, cutoff=0.6)
        raise UnknownSkill(text, tuple(dict.fromkeys(self._suggestable[match] for match in close)))
