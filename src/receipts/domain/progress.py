"""Progress along a learning path: what each receipt makes of a step, and how long is left."""

import math
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum, auto

from receipts.domain.path import LearningPath, Step


class Proof(StrEnum):
    """How far a receipt backs a step, from a claim to a defended explanation."""

    CLAIMED = auto()
    EVIDENCED = auto()
    EXAMINED = auto()
    DEFENDED = auto()
    REJECTED = auto()


class StepState(StrEnum):
    """Where a step stands for the learner."""

    TODO = auto()
    NEXT = auto()
    DONE = auto()
    SKIPPED = auto()


_SETTLED = frozenset({StepState.DONE, StepState.SKIPPED})
_PROVEN = frozenset({Proof.EVIDENCED, Proof.EXAMINED, Proof.DEFENDED})


@dataclass(frozen=True, slots=True)
class ReceiptView:
    """What progress needs from a receipt; the store's receipts map onto it."""

    proof: Proof
    exam_pending: bool
    skipped_reason: str | None
    note: str | None


@dataclass(frozen=True, slots=True)
class StepProgress:
    """A step with its state and the parts of its receipt the learner sees."""

    step: Step
    state: StepState
    proof: Proof | None
    exam_pending: bool
    note: str | None


@dataclass(frozen=True, slots=True)
class Progress:
    """Every step's state, the next step, the counts, the minutes and the proven levels."""

    steps: tuple[StepProgress, ...]
    next: StepProgress | None
    by_proof: Mapping[Proof, int]
    done_minutes: int
    remaining_minutes: int
    eta: date | None
    proven_levels: Mapping[int, int]


@dataclass(frozen=True, slots=True)
class PathDiff:
    """How a new path differs from the previous revision's step keys."""

    added: tuple[str, ...]
    removed: tuple[str, ...]
    kept: tuple[str, ...]
    carried: tuple[str, ...]


def sessions(minutes: int, daily_minutes: int) -> int:
    """Return how many daily sessions the minutes take; `daily_minutes` is above 0."""
    return math.ceil(minutes / daily_minutes)


def eta(remaining_minutes: int, daily_minutes: int, today: date) -> date | None:
    """Return the day the remaining minutes are done at the daily pace, or None when none remain."""
    if remaining_minutes == 0:
        return None
    return today + timedelta(days=sessions(remaining_minutes, daily_minutes))


def progress(
    path: LearningPath, receipts: Mapping[str, ReceiptView], daily_minutes: int, today: date
) -> Progress:
    """Return the state of every step of the path under the receipts that its keys match."""
    held = {step.key: receipts[step.key] for step in path.steps if step.key in receipts}
    states = {step.key: _find_state(held.get(step.key)) for step in path.steps}
    next_key = next((key for key, state in states.items() if state is StepState.TODO), None)
    entries = {
        step.key: _make_progress(
            step, StepState.NEXT if step.key == next_key else states[step.key], held.get(step.key)
        )
        for step in path.steps
    }
    done_minutes = sum(step.minutes for step in path.steps if states[step.key] in _SETTLED)
    remaining_minutes = path.total_minutes - done_minutes
    return Progress(
        tuple(entries.values()),
        entries[next_key] if next_key is not None else None,
        _count_proofs(held),
        done_minutes,
        remaining_minutes,
        eta(remaining_minutes, daily_minutes, today),
        _find_proven_levels(path, held),
    )


def describe_proof_counts(by_proof: Mapping[Proof, int]) -> str:
    """Return the count of each proof, in the ladder's order, as `claimed 1 · evidenced 0 · …`."""
    return " · ".join(f"{proof} {by_proof[proof]}" for proof in Proof)


def path_diff(
    old_keys: Sequence[str], new: LearningPath, receipts: Mapping[str, ReceiptView]
) -> PathDiff:
    """Return which steps a new path adds, removes and keeps, and which of its steps are settled."""
    new_keys = [step.key for step in new.steps]
    old, current = set(old_keys), set(new_keys)
    return PathDiff(
        added=tuple(key for key in new_keys if key not in old),
        removed=tuple(key for key in old_keys if key not in current),
        kept=tuple(key for key in new_keys if key in old),
        carried=tuple(key for key in new_keys if _find_state(receipts.get(key)) in _SETTLED),
    )


def _find_state(receipt: ReceiptView | None) -> StepState:
    """Return TODO, SKIPPED or DONE for a step's receipt; NEXT is chosen across the path."""
    if receipt is None:
        return StepState.TODO
    if receipt.skipped_reason is not None:
        return StepState.SKIPPED
    return StepState.TODO if receipt.proof is Proof.REJECTED else StepState.DONE


def _make_progress(step: Step, state: StepState, receipt: ReceiptView | None) -> StepProgress:
    """Join a step and its state with the parts of its receipt that the learner sees."""
    if receipt is None:
        return StepProgress(step, state, None, False, None)
    return StepProgress(step, state, receipt.proof, receipt.exam_pending, receipt.note)


def _count_proofs(held: Mapping[str, ReceiptView]) -> dict[Proof, int]:
    """Count the receipts by proof, skipped ones left out, with 0 for a proof none has."""
    counts = Counter(receipt.proof for receipt in held.values() if receipt.skipped_reason is None)
    return {proof: counts[proof] for proof in Proof}


def _find_proven_levels(path: LearningPath, held: Mapping[str, ReceiptView]) -> dict[int, int]:
    """Map each skill to the highest level whose steps, and those below, all have proof."""
    levels: dict[int, dict[int, bool]] = {}
    for step in path.steps:
        receipt = held.get(step.key)
        proven = receipt is not None and receipt.skipped_reason is None and receipt.proof in _PROVEN
        by_level = levels.setdefault(step.template.skill_id, {})
        by_level[step.template.level] = by_level.get(step.template.level, True) and proven
    highest = {skill_id: _find_highest_level(by_level) for skill_id, by_level in levels.items()}
    return {skill_id: level for skill_id, level in highest.items() if level}


def _find_highest_level(by_level: Mapping[int, bool]) -> int:
    """Return the highest level whose steps, and the path's steps below it, all have proof."""
    # A skill's lowest level in the path can be above 1: the profile covers the levels below.
    highest = 0
    for level in sorted(by_level):
        if not by_level[level]:
            break
        highest = level
    return highest
