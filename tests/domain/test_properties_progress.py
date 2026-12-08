"""Properties of progress (planning spec §6): states, minutes, the ETA, the next step, counts."""

from collections import Counter
from datetime import date, timedelta

from hypothesis import given
from hypothesis import strategies as st

from receipts.domain.progress import Proof, StepState, eta, progress, sessions
from tests.domain.oracles import expect_states
from tests.domain.strategies import ProgressCase, progress_cases

TODAY = date(2026, 12, 7)
_SETTLED = (StepState.DONE, StepState.SKIPPED)


@given(st.integers(min_value=0, max_value=10_000), st.integers(min_value=1, max_value=500))
def test_sessions_is_the_ceiling_of_the_division(minutes: int, daily_minutes: int) -> None:
    assert sessions(minutes, daily_minutes) == -(-minutes // daily_minutes)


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


@given(progress_cases())
def test_each_steps_state_follows_its_receipt_and_the_first_todo_is_next(
    case: ProgressCase,
) -> None:
    path = case.plan.path
    result = progress(path, case.receipts, case.plan.profile.daily_minutes, TODAY)
    expected = expect_states(path, case.receipts)

    assert {entry.step.key: entry.state for entry in result.steps} == expected
    assert [entry.step.key for entry in result.steps] == [step.key for step in path.steps]
    nexts = [entry for entry in result.steps if entry.state is StepState.NEXT]
    assert result.next == (nexts[0] if nexts else None)
    assert len(nexts) <= 1
    for entry in result.steps:
        if entry.state is StepState.NEXT:
            break
        assert entry.state in _SETTLED


@given(progress_cases())
def test_the_minutes_and_the_eta_follow_the_settled_steps(case: ProgressCase) -> None:
    path, daily = case.plan.path, case.plan.profile.daily_minutes
    result = progress(path, case.receipts, daily, TODAY)
    expected = expect_states(path, case.receipts)
    done = sum(step.minutes for step in path.steps if expected[step.key] in _SETTLED)

    assert result.done_minutes == done
    assert result.remaining_minutes == path.total_minutes - done
    if result.remaining_minutes:
        assert result.eta == TODAY + timedelta(days=sessions(result.remaining_minutes, daily))
    else:
        assert result.eta is None


@given(progress_cases())
def test_receipts_for_keys_off_the_path_change_nothing(case: ProgressCase) -> None:
    path, daily = case.plan.path, case.plan.profile.daily_minutes
    keys = {step.key for step in path.steps}
    on_path = {key: held for key, held in case.receipts.items() if key in keys}

    assert progress(path, case.receipts, daily, TODAY) == progress(path, on_path, daily, TODAY)


@given(progress_cases(), st.data())
def test_more_receipts_never_leave_more_to_do_or_a_later_eta(
    case: ProgressCase, data: st.DataObject
) -> None:
    daily = case.plan.profile.daily_minutes
    kept = data.draw(st.integers(min_value=0, max_value=len(case.receipts)))
    fewer = progress(case.plan.path, dict(list(case.receipts.items())[:kept]), daily, TODAY)
    more = progress(case.plan.path, case.receipts, daily, TODAY)

    assert more.remaining_minutes <= fewer.remaining_minutes
    if more.eta is not None and fewer.eta is not None:
        assert more.eta <= fewer.eta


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
