"""The planning rules, worked out again in the tests' own words, to check the domain against."""

from collections.abc import Mapping

from receipts.domain.gap import Gap, GapItem, Transfer
from receipts.domain.path import LearningPath
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof, ReceiptView, StepState
from tests.domain.strategies import CATALOG, GRAPH

_BOOST = {3: 1.0, 4: 1.15, 5: 1.3}
_MAX_DISCOUNT = 0.6


def expect_transfer(profile: Profile, skill_id: int) -> Transfer | None:
    """Planning §4 rule 4: the highest effective discount from a skill held at level 3 or more."""
    options = [
        Transfer(
            analogue.from_skill,
            level,
            min(_MAX_DISCOUNT, analogue.discount * _BOOST[level]),
            analogue.note,
        )
        for analogue in CATALOG.analogues
        if analogue.to_skill == skill_id and (level := profile.level(analogue.from_skill)) >= 3
    ]
    # A tie goes to the `from` name that sorts first; no two packaged analogues into one skill tie.
    return min(
        options,
        key=lambda option: (-option.discount, GRAPH[option.from_skill].name.casefold()),
        default=None,
    )


def _list_keys(item: GapItem) -> list[str]:
    """Planning §5: the keys of an item's steps, level by level and template by template."""
    skill = GRAPH[item.skill_id]
    return [
        f"{skill.slug}:{level}:{template.key}"
        for level in range(item.current + 1, item.target + 1)
        for template in CATALOG.templates(skill, level)
    ]


def expect_dependencies(gap: Gap) -> dict[str, tuple[str, ...]]:
    """Planning §5 "Dependencies": each step's `depends_on`, by step key, worked out from a gap."""
    items = {item.skill_id: item for item in gap.items}
    expected: dict[str, tuple[str, ...]] = {}
    for item in gap.items:
        keys = _list_keys(item)
        for position, key in enumerate(keys):
            level = int(key.split(":")[1])
            depends_on = [keys[position - 1]] if position else []
            for prerequisite in GRAPH.prerequisites(item.skill_id):
                required = items.get(prerequisite.skill_id)
                if required is None or (needed := min(level, required.target)) <= required.current:
                    continue
                depends_on.append(
                    next(
                        step_key
                        for step_key in reversed(_list_keys(required))
                        if step_key.split(":")[1] == str(needed)
                    )
                )
            expected[key] = tuple(depends_on)
    return expected


def expect_states(path: LearningPath, receipts: Mapping[str, ReceiptView]) -> dict[str, StepState]:
    """Planning §6 State rule for each step, with the first TODO turned NEXT."""
    states: dict[str, StepState] = {}
    for step in path.steps:
        held = receipts.get(step.key)
        if held is None or (held.skipped_reason is None and held.proof is Proof.REJECTED):
            states[step.key] = StepState.TODO
        elif held.skipped_reason is not None:
            states[step.key] = StepState.SKIPPED
        else:
            states[step.key] = StepState.DONE
    first = next((key for key, state in states.items() if state is StepState.TODO), None)
    if first is not None:
        states[first] = StepState.NEXT
    return states
