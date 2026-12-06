"""Helpers the progress tests share: receipts, a small path, and the states of a progress."""

from datetime import date

from receipts.domain.path import LearningPath, Step, plan_path
from receipts.domain.progress import Progress, Proof, ReceiptView, StepState
from receipts.domain.skills import Skill, SkillGraph
from tests.domain.paths import BARE_CATALOG, make_gap, make_item, make_template

TODAY = date(2026, 12, 7)
DOCKER_1 = "docker:1:practice-l1"
PYTHON_1 = "python:1:practice-l1"
FASTAPI_1 = "fastapi:1:practice-l1"
FASTAPI_2 = "fastapi:2:practice-l2"


def make_receipt(
    proof: Proof = Proof.EVIDENCED,
    *,
    exam_pending: bool = False,
    skipped_reason: str | None = None,
    note: str | None = None,
) -> ReceiptView:
    """Build a receipt view that is evidenced, not pending and not skipped unless told."""
    return ReceiptView(proof, exam_pending, skipped_reason, note)


def make_small_path(graph: SkillGraph) -> LearningPath:
    """Plan Docker 1, Python 1 and FastAPI 1 to 2: four steps, with FastAPI behind Python."""
    gap = make_gap(
        make_item(graph, "Docker", 0, 1),
        make_item(graph, "Python", 0, 1),
        make_item(graph, "FastAPI", 0, 2),
    )
    return plan_path(gap, graph, BARE_CATALOG)


def make_step(skill: Skill, key: str, depends_on: tuple[str, ...] = ()) -> Step:
    """Build a one-level step of a skill with the given key and dependencies."""
    return Step(key, make_template(skill, 1, key), 30, None, depends_on)


def list_states(result: Progress) -> dict[str, StepState]:
    """Map each step key of a progress to its state."""
    return {entry.step.key: entry.state for entry in result.steps}
