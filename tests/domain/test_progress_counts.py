from datetime import timedelta

import pytest

from receipts.domain.path import LearningPath
from receipts.domain.progress import Proof, describe_proof_counts, eta, progress, sessions
from receipts.domain.skills import SkillGraph
from tests.domain.paths import DEMO_GOAL
from tests.domain.progresses import (
    DOCKER_1,
    FASTAPI_1,
    PYTHON_1,
    TODAY,
    make_receipt,
    make_small_path,
)


def test_by_proof_lists_every_proof_in_enum_order_with_zero_for_the_absent(
    graph: SkillGraph,
) -> None:
    result = progress(make_small_path(graph), {}, 30, TODAY)

    assert list(result.by_proof.items()) == [(proof, 0) for proof in Proof]


def test_by_proof_counts_receipts_by_proof_and_leaves_out_skipped_steps(graph: SkillGraph) -> None:
    receipts = {
        DOCKER_1: make_receipt(Proof.EVIDENCED),
        PYTHON_1: make_receipt(Proof.CLAIMED, skipped_reason="Known."),
        FASTAPI_1: make_receipt(Proof.REJECTED),
    }

    result = progress(make_small_path(graph), receipts, 30, TODAY)

    assert dict(result.by_proof) == {
        Proof.CLAIMED: 0,
        Proof.EVIDENCED: 1,
        Proof.EXAMINED: 0,
        Proof.DEFENDED: 0,
        Proof.REJECTED: 1,
    }


def test_done_and_skipped_steps_count_as_done_minutes_and_the_rest_as_remaining(
    graph: SkillGraph,
) -> None:
    receipts = {
        DOCKER_1: make_receipt(),
        PYTHON_1: make_receipt(Proof.CLAIMED, skipped_reason="Known."),
        FASTAPI_1: make_receipt(Proof.REJECTED),
    }

    result = progress(make_small_path(graph), receipts, 30, TODAY)

    assert (result.done_minutes, result.remaining_minutes) == (120, 60 + 90)


def test_the_progress_eta_is_the_eta_of_the_remaining_minutes(graph: SkillGraph) -> None:
    receipts = {DOCKER_1: make_receipt(), PYTHON_1: make_receipt()}

    result = progress(make_small_path(graph), receipts, 60, TODAY)

    assert result.remaining_minutes == 150
    assert result.eta == TODAY + timedelta(days=3)


def test_a_finished_path_has_no_eta(graph: SkillGraph) -> None:
    path = make_small_path(graph)
    receipts = {step.key: make_receipt() for step in path.steps}

    result = progress(path, receipts, 30, TODAY)

    assert (result.remaining_minutes, result.eta) == (0, None)


@pytest.mark.parametrize(
    ("remaining", "daily", "days"),
    [
        pytest.param(0, 30, None, id="nothing-remains"),
        pytest.param(1, 30, 1, id="one-minute"),
        pytest.param(30, 30, 1, id="exactly-one-day"),
        pytest.param(31, 30, 2, id="one-minute-over"),
        pytest.param(576, 20, 29, id="maya"),
    ],
)
def test_eta_adds_the_rounded_up_days_to_today(
    remaining: int, daily: int, days: int | None
) -> None:
    expected = None if days is None else TODAY + timedelta(days=days)

    assert eta(remaining, daily, TODAY) == expected


@pytest.mark.parametrize(
    ("minutes", "daily", "expected"),
    [
        pytest.param(0, 30, 0, id="zero"),
        pytest.param(1, 30, 1, id="one-minute"),
        pytest.param(30, 30, 1, id="exact"),
        pytest.param(31, 30, 2, id="over"),
        pytest.param(90, 30, 3, id="three-days"),
    ],
)
def test_sessions_round_up(minutes: int, daily: int, expected: int) -> None:
    assert sessions(minutes, daily) == expected


def test_an_empty_path_has_nothing_to_show() -> None:
    result = progress(LearningPath(DEMO_GOAL, ()), {}, 30, TODAY)

    assert (result.steps, result.next, result.eta, result.proven_levels) == ((), None, None, {})
    assert (result.done_minutes, result.remaining_minutes) == (0, 0)
    assert list(result.by_proof.values()) == [0] * len(Proof)


def test_describe_proof_counts_lists_every_proof_in_order() -> None:
    counts = {Proof.CLAIMED: 1, Proof.EVIDENCED: 0, Proof.EXAMINED: 2, Proof.DEFENDED: 0}

    assert describe_proof_counts({**counts, Proof.REJECTED: 3}) == (
        "claimed 1 · evidenced 0 · examined 2 · defended 0 · rejected 3"
    )
