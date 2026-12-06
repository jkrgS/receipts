import pytest

from receipts.domain.path import LearningPath
from receipts.domain.progress import Proof, StepState, progress
from receipts.domain.skills import SkillGraph
from tests.domain.paths import DEMO_GOAL
from tests.domain.progresses import (
    DOCKER_1,
    FASTAPI_1,
    FASTAPI_2,
    PYTHON_1,
    TODAY,
    list_states,
    make_receipt,
    make_small_path,
    make_step,
)


def test_a_step_without_a_receipt_is_todo_and_only_the_first_is_next(graph: SkillGraph) -> None:
    result = progress(make_small_path(graph), {}, 30, TODAY)

    assert list_states(result) == {
        DOCKER_1: StepState.NEXT,
        PYTHON_1: StepState.TODO,
        FASTAPI_1: StepState.TODO,
        FASTAPI_2: StepState.TODO,
    }


@pytest.mark.parametrize(
    "proof",
    [
        pytest.param(Proof.CLAIMED, id="claimed"),
        pytest.param(Proof.EVIDENCED, id="evidenced"),
        pytest.param(Proof.EXAMINED, id="examined"),
        pytest.param(Proof.DEFENDED, id="defended"),
    ],
)
def test_a_receipt_that_is_not_rejected_makes_a_step_done(graph: SkillGraph, proof: Proof) -> None:
    result = progress(make_small_path(graph), {DOCKER_1: make_receipt(proof)}, 30, TODAY)

    assert list_states(result)[DOCKER_1] is StepState.DONE


def test_a_rejected_receipt_reopens_its_step(graph: SkillGraph) -> None:
    result = progress(make_small_path(graph), {DOCKER_1: make_receipt(Proof.REJECTED)}, 30, TODAY)

    assert list_states(result)[DOCKER_1] is StepState.NEXT


@pytest.mark.parametrize(
    "proof",
    [pytest.param(Proof.CLAIMED, id="claimed"), pytest.param(Proof.REJECTED, id="rejected")],
)
def test_a_skipped_reason_makes_a_step_skipped_whatever_the_proof(
    graph: SkillGraph, proof: Proof
) -> None:
    receipt = make_receipt(proof, skipped_reason="I know it.")

    result = progress(make_small_path(graph), {DOCKER_1: receipt}, 30, TODAY)

    assert list_states(result)[DOCKER_1] is StepState.SKIPPED


def test_next_is_the_first_todo_step_after_the_settled_ones(graph: SkillGraph) -> None:
    receipts = {DOCKER_1: make_receipt(), PYTHON_1: make_receipt(skipped_reason="Known.")}

    result = progress(make_small_path(graph), receipts, 30, TODAY)

    assert result.next is not None
    assert result.next.step.key == FASTAPI_1
    assert result.next.state is StepState.NEXT
    assert result.next == result.steps[2]


def test_next_is_none_when_every_step_is_settled(graph: SkillGraph) -> None:
    path = make_small_path(graph)
    receipts = {step.key: make_receipt() for step in path.steps}

    result = progress(path, receipts, 30, TODAY)

    assert result.next is None
    assert set(list_states(result).values()) == {StepState.DONE}


def test_a_step_whose_dependencies_are_not_settled_is_passed_over(graph: SkillGraph) -> None:
    docker = graph.resolve("Docker")
    path = LearningPath(
        DEMO_GOAL, (make_step(docker, "later:1:a", ("first:1:b",)), make_step(docker, "first:1:b"))
    )

    result = progress(path, {}, 30, TODAY)

    assert list_states(result) == {"later:1:a": StepState.TODO, "first:1:b": StepState.NEXT}


def test_a_skipped_dependency_lets_its_dependent_be_next(graph: SkillGraph) -> None:
    docker = graph.resolve("Docker")
    path = LearningPath(
        DEMO_GOAL, (make_step(docker, "first:1:a"), make_step(docker, "later:1:b", ("first:1:a",)))
    )

    result = progress(path, {"first:1:a": make_receipt(skipped_reason="Known.")}, 30, TODAY)

    assert list_states(result)["later:1:b"] is StepState.NEXT


def test_a_step_takes_the_proof_the_exam_flag_and_the_note_of_its_receipt(
    graph: SkillGraph,
) -> None:
    receipt = make_receipt(Proof.EXAMINED, exam_pending=True, note="Good routes.")

    result = progress(make_small_path(graph), {DOCKER_1: receipt}, 30, TODAY)

    docker, python = result.steps[:2]
    assert (docker.proof, docker.exam_pending, docker.note) == (
        Proof.EXAMINED,
        True,
        "Good routes.",
    )
    assert (python.proof, python.exam_pending, python.note) == (None, False, None)


def test_receipts_for_steps_outside_the_path_change_nothing(graph: SkillGraph) -> None:
    path = make_small_path(graph)
    ghost = {"ghost:1:gone": make_receipt(Proof.DEFENDED)}

    assert progress(path, ghost, 30, TODAY) == progress(path, {}, 30, TODAY)
