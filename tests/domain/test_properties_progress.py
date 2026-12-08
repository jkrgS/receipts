"""Properties of progress (planning spec §6): minutes, the ETA, the next step and the counts."""

from collections import Counter
from datetime import date

from hypothesis import given
from hypothesis import strategies as st

from receipts.domain.progress import Proof, StepState, eta, progress, sessions
from tests.domain.strategies import ProgressCase, progress_cases

TODAY = date(2026, 12, 7)


def _opens(proof: Proof, skipped_reason: str | None) -> bool:
    """Whether a receipt leaves its step to do: a rejection that wasn't skipped."""
    return skipped_reason is None and proof is Proof.REJECTED


@given(st.integers(min_value=0, max_value=10_000), st.integers(min_value=1, max_value=500))
def test_sessions_is_the_ceiling_of_the_division(minutes: int, daily_minutes: int) -> None:
    count = sessions(minutes, daily_minutes)

    assert count == -(-minutes // daily_minutes)


@given(
    st.integers(min_value=0, max_value=10_000),
    st.integers(min_value=0, max_value=10_000),
    st.integers(min_value=1, max_value=500),
)
def test_the_eta_is_none_only_when_nothing_remains_and_never_moves_earlier(
    less: int, extra: int, daily_minutes: int
) -> None:
    sooner, later = eta(less, daily_minutes, TODAY), eta(less + extra, daily_minutes, TODAY)

    assert (sooner is None) == (less == 0)
    assert (later is None) == (less + extra == 0)
    if sooner is not None and later is not None:
        assert sooner <= later


@given(progress_cases(), st.data())
def test_more_receipts_never_leave_more_to_do_or_a_later_eta(
    case: ProgressCase, data: st.DataObject
) -> None:
    daily = case.plan.profile.daily_minutes
    kept = data.draw(st.integers(min_value=0, max_value=len(case.receipts)))
    fewer = progress(case.plan.path, dict(list(case.receipts.items())[:kept]), daily, TODAY)
    more = progress(case.plan.path, case.receipts, daily, TODAY)

    assert more.remaining_minutes <= fewer.remaining_minutes
    assert (more.eta is None) == (more.remaining_minutes == 0)
    if more.eta is not None and fewer.eta is not None:
        assert more.eta <= fewer.eta


@given(progress_cases())
def test_done_and_remaining_minutes_add_up_to_the_paths_total(case: ProgressCase) -> None:
    daily = case.plan.profile.daily_minutes
    result = progress(case.plan.path, case.receipts, daily, TODAY)

    assert result.done_minutes + result.remaining_minutes == case.plan.path.total_minutes
    assert result.eta == eta(result.remaining_minutes, daily, TODAY)


@given(progress_cases())
def test_next_is_the_first_step_to_do_and_every_step_before_it_is_settled(
    case: ProgressCase,
) -> None:
    result = progress(case.plan.path, case.receipts, case.plan.profile.daily_minutes, TODAY)
    todo = [
        step.key
        for step in case.plan.path.steps
        if (held := case.receipts.get(step.key)) is None or _opens(held.proof, held.skipped_reason)
    ]

    if not todo:
        assert result.next is None
        return
    assert result.next is not None
    assert result.next.step.key == todo[0]
    assert result.next.state is StepState.NEXT
    for entry in result.steps:
        if entry.step.key == todo[0]:
            break
        assert entry.state in (StepState.DONE, StepState.SKIPPED)


@given(progress_cases())
def test_the_proof_counts_add_up_to_the_unskipped_receipts_on_the_path(
    case: ProgressCase,
) -> None:
    result = progress(case.plan.path, case.receipts, case.plan.profile.daily_minutes, TODAY)
    keys = {step.key for step in case.plan.path.steps}
    counted = Counter(
        held.proof
        for key, held in case.receipts.items()
        if key in keys and held.skipped_reason is None
    )

    assert sum(result.by_proof.values()) == counted.total()
    assert dict(result.by_proof) == {proof: counted[proof] for proof in Proof}
