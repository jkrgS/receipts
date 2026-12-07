from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof, ReceiptView
from receipts.service.planning import refresh_path
from receipts.service.session import Session
from tests.cli.runner import run_cli, squash
from tests.service.examining import PYTHON_1, save_judged
from tests.service.receipts import save_receipt, save_receipts

pytestmark = pytest.mark.usefixtures("fixed_today")
DONE = ReceiptView(Proof.EVIDENCED, False, None, None)


@pytest.mark.usefixtures("stored_maya")
def test_next_prints_the_step_its_task_proof_and_time_in_five_lines(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "next")

    lines = squash(result.stdout).splitlines()
    assert (result.exit_code, result.stderr) == (0, "")
    assert len(lines) == 5
    assert lines[0] == "Next: Typed functions and modules (Python 1) · step 1 of 17"
    assert lines[1].endswith(".")
    assert lines[2].startswith("Task: ")
    assert (
        lines[3] == "Proof needed: a function with every parameter and its return annotated \u00d73"
    )
    assert lines[4] == "About 32 minutes: 2 sessions at 20 min a day."


def test_next_counts_the_position_of_the_step_in_the_path(
    tmp_path: Path, session: Session, stored_maya: Profile
) -> None:
    path = refresh_path(session, stored_maya).path
    save_receipt(session, stored_maya.id, path, "python:1:typed-functions", DONE)

    result = run_cli(tmp_path, "next")

    assert squash(result.stdout).splitlines()[0] == (
        "Next: First endpoints (FastAPI 1) · step 2 of 17"
    )


def test_next_joins_the_requirements_of_a_step_with_semicolons(
    tmp_path: Path, session: Session, stored_maya: Profile
) -> None:
    path = refresh_path(session, stored_maya).path
    save_receipts(session, stored_maya.id, path, {step.key: DONE for step in path.steps[:5]})

    result = run_cli(tmp_path, "next")

    lines = squash(result.stdout).splitlines()
    assert lines[0].startswith(
        "Next: Model data: dataclasses, comprehensions, exceptions (Python 2)"
    )
    assert lines[3].count("; ") == 2
    assert lines[3].startswith("Proof needed: ")


@pytest.mark.usefixtures("stored_maya")
def test_next_counts_one_session_in_the_singular(tmp_path: Path) -> None:
    run_cli(tmp_path, "profile", "daily", "40")

    result = run_cli(tmp_path, "next")

    assert squash(result.stdout).splitlines()[4] == "About 32 minutes: 1 session at 40 min a day."


def test_next_with_every_step_settled_says_nothing_is_left(
    tmp_path: Path, session: Session, stored_maya: Profile
) -> None:
    path = refresh_path(session, stored_maya).path
    save_receipts(session, stored_maya.id, path, {step.key: DONE for step in path.steps})

    result = run_cli(tmp_path, "next")

    assert squash(result.stdout) == "Nothing left: every step is done or skipped."


@pytest.mark.usefixtures("stored_maya")
def test_next_prints_the_revision_panel_first_when_the_path_changed(tmp_path: Path) -> None:
    run_cli(tmp_path, "path")
    run_cli(tmp_path, "profile", "goal", "set", "ai-engineer-python")

    result = run_cli(tmp_path, "next")

    lines = squash(result.stdout).splitlines()
    assert lines[:3] == [
        "Revision 2: goal changed to AI engineer (Python)",
        "10 added · 12 removed · 5 kept · 0 carried over",
        "+ Call an LLM from code (AI Engineering 1)",
    ]
    assert any(line.startswith("Next: ") and "step 1 of 15" in line for line in lines)


@pytest.mark.usefixtures("blank_maya")
def test_next_without_a_goal_asks_for_one(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "next")

    assert result.exit_code == 1
    assert squash(result.stderr).startswith("Error: maya has no goal yet.")


def test_next_ends_with_the_micro_task_of_the_last_verdict(
    tmp_path: Path, session: Session, stored_maya: Profile
) -> None:
    save_judged(session, stored_maya, PYTHON_1, "Add a docstring to add.")

    lines = squash(run_cli(tmp_path, "next").stdout).splitlines()

    assert len(lines) == 6
    assert lines[-1] == "Micro-task from Typed functions and modules: Add a docstring to add."


def test_next_prints_the_micro_task_after_nothing_left(
    tmp_path: Path, session: Session, stored_maya: Profile
) -> None:
    path = refresh_path(session, stored_maya).path
    save_receipts(session, stored_maya.id, path, {step.key: DONE for step in path.steps})
    save_judged(session, stored_maya, PYTHON_1, "Add a docstring to add.")

    assert squash(run_cli(tmp_path, "next").stdout).splitlines() == [
        "Nothing left: every step is done or skipped.",
        "Micro-task from Typed functions and modules: Add a docstring to add.",
    ]
