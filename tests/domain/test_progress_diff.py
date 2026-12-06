from receipts.domain.path import LearningPath
from receipts.domain.progress import PathDiff, Proof, path_diff
from receipts.domain.skills import SkillGraph
from tests.domain.paths import DEMO_GOAL
from tests.domain.progresses import (
    DOCKER_1,
    FASTAPI_1,
    FASTAPI_2,
    PYTHON_1,
    make_receipt,
    make_small_path,
)


def test_with_no_old_keys_every_step_is_added(graph: SkillGraph) -> None:
    diff = path_diff([], make_small_path(graph), {})

    assert diff == PathDiff(
        added=(DOCKER_1, PYTHON_1, FASTAPI_1, FASTAPI_2), removed=(), kept=(), carried=()
    )


def test_steps_match_by_key_and_keep_the_order_of_the_list_they_come_from(
    graph: SkillGraph,
) -> None:
    old_keys = [PYTHON_1, "gone:1:b", DOCKER_1, "gone:1:a"]

    diff = path_diff(old_keys, make_small_path(graph), {})

    assert diff.added == (FASTAPI_1, FASTAPI_2)
    assert diff.kept == (DOCKER_1, PYTHON_1)
    assert diff.removed == ("gone:1:b", "gone:1:a")


def test_carried_lists_the_added_and_kept_steps_that_are_done_or_skipped(
    graph: SkillGraph,
) -> None:
    receipts = {
        DOCKER_1: make_receipt(),
        PYTHON_1: make_receipt(Proof.REJECTED),
        FASTAPI_2: make_receipt(Proof.CLAIMED, skipped_reason="Known."),
        "gone:1:a": make_receipt(),
    }

    diff = path_diff([DOCKER_1, PYTHON_1, "gone:1:a"], make_small_path(graph), receipts)

    assert diff.carried == (DOCKER_1, FASTAPI_2)


def test_an_empty_new_path_removes_every_old_key() -> None:
    diff = path_diff([DOCKER_1, PYTHON_1], LearningPath(DEMO_GOAL, ()), {})

    assert diff == PathDiff(added=(), removed=(DOCKER_1, PYTHON_1), kept=(), carried=())
