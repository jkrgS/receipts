"""The curated overlay on the skill graph: goal templates and analogues between stacks."""

import difflib
from collections.abc import Mapping, Sequence
from contextlib import suppress
from dataclasses import dataclass

from receipts.domain.profile import Goal, GoalKind
from receipts.domain.skills import Skill, SkillGraph, UnknownSkill
from receipts.errors import ReceiptsError

_STACK_PREFIX = "stack:"


class UnknownGoal(ReceiptsError):  # noqa: N818 (the specs name it, and it says what was not found)
    """Text that names no goal, with the closest goal keys."""

    def __init__(self, text: str, suggestions: Sequence[str]) -> None:
        hint = (
            f"Did you mean {', '.join(suggestions)}? Run receipts goals to see them all."
            if suggestions
            else "Run receipts goals to see every goal, or use stack:<skill>."
        )
        super().__init__(f"No goal matches '{text}'.", hint)
        self.text = text
        self.suggestions = tuple(suggestions)


@dataclass(frozen=True, slots=True)
class GoalTemplate:
    """A role or project goal from roles.toml."""

    key: str
    kind: GoalKind
    title: str
    aliases: tuple[str, ...]
    targets: Mapping[int, int]

    def names(self) -> tuple[str, ...]:
        """Return every casefolded name that finds this goal."""
        return (self.key, self.title.casefold(), *self.aliases)


@dataclass(frozen=True, slots=True)
class Analogue:
    """A skill whose knowledge shortens learning another, from transfer.toml."""

    from_skill: int
    to_skill: int
    discount: float
    note: str


@dataclass(frozen=True, slots=True)
class Catalog:
    """The goal templates and analogues, stamped with the version of the data they came from."""

    version: str
    goals: tuple[GoalTemplate, ...]
    analogues: tuple[Analogue, ...]

    def goal(self, text: str, graph: SkillGraph) -> Goal:
        """Return the goal that text names: a stack, or a role or project template."""
        text = text.strip()
        if text[: len(_STACK_PREFIX)].casefold() == _STACK_PREFIX:
            return _stack_goal(graph.resolve(text[len(_STACK_PREFIX) :]))
        with suppress(UnknownSkill):
            return _stack_goal(graph.resolve(text))
        key = text.casefold()
        for template in self.goals:
            if key in template.names():
                return Goal(template.kind, template.key, template.title, template.targets)
        owners = {name: template.key for template in self.goals for name in template.names()}
        close = difflib.get_close_matches(key, owners, n=3, cutoff=0.6)
        raise UnknownGoal(text, tuple(dict.fromkeys(owners[name] for name in close)))


def _stack_goal(skill: Skill) -> Goal:
    return Goal(GoalKind.STACK, f"stack:{skill.slug}", f"New stack: {skill.name}", {skill.id: 3})
