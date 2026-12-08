"""The curated overlay on the skill graph: goals, analogues between stacks, and step templates."""

import difflib
from collections.abc import Mapping, Sequence
from contextlib import suppress
from dataclasses import dataclass, field

from receipts.domain.profile import LEVEL_NAMES, Goal, GoalKind
from receipts.domain.skills import Skill, SkillGraph, UnknownSkillError
from receipts.errors import ReceiptsError

_STACK_PREFIX = "stack:"
_GENERIC_MINUTES = {1: 60, 2: 90, 3: 120, 4: 180, 5: 240}


class UnknownGoalError(ReceiptsError):
    """Text that names no goal, with the closest goal keys."""

    def __init__(self, text: str, suggestions: Sequence[str]) -> None:
        hint = (
            f"Did you mean {', '.join(suggestions)}? Run receipts goals to see them all."
            if suggestions
            else (
                "Run receipts goals, use stack:<skill>, "
                "or describe yours with receipts profile goal describe."
            )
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
class Requirement:
    """What a step needs from a detector: a number of hits, optionally of one symbol."""

    detector: str
    min_hits: int = 1
    symbol: str | None = None


@dataclass(frozen=True, slots=True)
class StepTemplate:
    """A step that a skill's level can ask for: its text, its size and the proof it needs."""

    skill_id: int
    level: int
    key: str
    title: str
    objective: str
    task: str
    minutes: int
    rubric: tuple[str, ...]
    proof: tuple[Requirement, ...]
    curated: bool


def generic_step(skill: Skill, level: int) -> StepTemplate:
    """Return the practice step for a skill and level that has no curated template."""
    if level not in _GENERIC_MINUTES:
        raise ValueError(f"level must be 1 to 5, not {level}")
    name, level_name = skill.name, LEVEL_NAMES[level]
    return StepTemplate(
        skill_id=skill.id,
        level=level,
        key=f"practice-l{level}",
        title=f"{name}: {level_name} practice",
        objective=f"Reach {level_name} level in {name}.",
        task=(
            f"Build a small exercise that uses {name} and commit it. Then write "
            f"learning/{skill.slug}/level-{level}.md (at least 120 words): what you built, "
            f"two {name} concepts it uses, and one thing that surprised you."
        ),
        minutes=_GENERIC_MINUTES[level],
        rubric=(
            "Describes something concrete that was built",
            f"Names at least two {name} concepts correctly",
            "Reflects on a difficulty or a surprise",
        ),
        proof=(Requirement("notes.level_note", 1, f"{skill.slug}/level-{level}"),),
        curated=False,
    )


@dataclass(frozen=True, slots=True)
class Catalog:
    """The goal templates, analogues and curated steps, stamped with their data's version."""

    version: str
    goals: tuple[GoalTemplate, ...]
    analogues: tuple[Analogue, ...]
    steps: Mapping[tuple[int, int], tuple[StepTemplate, ...]] = field(default_factory=dict)

    def goal(self, text: str, graph: SkillGraph) -> Goal:
        """Return the goal that text names: a stack, or a role or project template."""
        text = text.strip()
        if text[: len(_STACK_PREFIX)].casefold() == _STACK_PREFIX:
            return _stack_goal(graph.resolve(text[len(_STACK_PREFIX) :]))
        with suppress(UnknownSkillError):
            return _stack_goal(graph.resolve(text))
        key = text.casefold()
        for template in self.goals:
            if key in template.names():
                return Goal(template.kind, template.key, template.title, template.targets)
        owners = {name: template.key for template in self.goals for name in template.names()}
        close = difflib.get_close_matches(key, owners, n=3, cutoff=0.6)
        raise UnknownGoalError(text, tuple(dict.fromkeys(owners[name] for name in close)))

    def templates(self, skill: Skill, level: int) -> tuple[StepTemplate, ...]:
        """Return the curated templates of a skill and level, else its generic step."""
        return self.steps.get((skill.id, level)) or (generic_step(skill, level),)


def _stack_goal(skill: Skill) -> Goal:
    return Goal(GoalKind.STACK, f"stack:{skill.slug}", f"New stack: {skill.name}", {skill.id: 3})
