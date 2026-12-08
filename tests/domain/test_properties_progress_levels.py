"""Properties of proven levels and of the path diff (planning spec §6)."""

from datetime import date

from hypothesis import given

from receipts.domain.progress import Proof, ReceiptView, StepState, path_diff, progress
from tests.domain.strategies import ProgressCase, progress_cases

TODAY = date(2026, 12, 7)
_PROVEN = (Proof.EVIDENCED, Proof.EXAMINED, Proof.DEFENDED)


def _is_proven(held: ReceiptView | None) -> bool:
    return held is not None and held.skipped_reason is None and held.proof in _PROVEN


@given(progress_cases())
def test_a_proven_level_has_every_step_at_or_below_it_proven(case: ProgressCase) -> None:
    path, receipts = case.plan.path, case.receipts
    result = progress(path, receipts, case.plan.profile.daily_minutes, TODAY)
    for skill_id, level in result.proven_levels.items():
        steps = [step for step in path.steps if step.template.skill_id == skill_id]
        assert any(step.template.level == level for step in steps)
        for step in steps:
            if step.template.level <= level:
                assert _is_proven(receipts.get(step.key))


@given(progress_cases())
def test_a_skill_proves_every_level_below_its_first_unproven_step(case: ProgressCase) -> None:
    path, receipts = case.plan.path, case.receipts
    result = progress(path, receipts, case.plan.profile.daily_minutes, TODAY)
    for skill_id in {step.template.skill_id for step in path.steps}:
        steps = [step for step in path.steps if step.template.skill_id == skill_id]
        unproven = [step.template.level for step in steps if not _is_proven(receipts.get(step.key))]
        below = [
            step.template.level for step in steps if step.template.level < min(unproven, default=6)
        ]
        assert result.proven_levels.get(skill_id, 0) == max(below, default=0)


@given(progress_cases())
def test_a_diff_against_the_paths_own_keys_adds_and_removes_nothing(case: ProgressCase) -> None:
    keys = [step.key for step in case.plan.path.steps]
    diff = path_diff(keys, case.plan.path, case.receipts)

    assert diff.added == diff.removed == ()
    assert list(diff.kept) == keys


@given(progress_cases())
def test_a_diff_splits_the_new_keys_and_carries_only_settled_steps(case: ProgressCase) -> None:
    path, receipts = case.plan.path, case.receipts
    keys = [step.key for step in path.steps]
    diff = path_diff(case.old_keys, path, receipts)
    settled = [
        entry.step.key
        for entry in progress(path, receipts, case.plan.profile.daily_minutes, TODAY).steps
        if entry.state in (StepState.DONE, StepState.SKIPPED)
    ]

    assert set(diff.added).isdisjoint(diff.kept)
    assert set(diff.added) | set(diff.kept) == set(keys)
    assert list(diff.added) == [key for key in keys if key not in case.old_keys]
    assert list(diff.kept) == [key for key in keys if key in case.old_keys]
    assert list(diff.removed) == [key for key in case.old_keys if key not in keys]
    assert list(diff.carried) == settled
