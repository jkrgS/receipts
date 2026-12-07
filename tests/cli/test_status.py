from datetime import date
from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof, ReceiptView
from receipts.service.planning import refresh_path
from receipts.service.session import Session
from tests.cli.runner import run_cli, squash
from tests.service.receipts import save_receipts

pytestmark = pytest.mark.usefixtures("fixed_today")
PROGRESS = "724 of 724 minutes to go · 37 sessions at 20 min a day · ETA 2027-01-13"
CLAIMED = ReceiptView(Proof.CLAIMED, False, None, None)


@pytest.mark.usefixtures("stored_maya")
def test_a_fresh_status_shows_zero_counts_nothing_proven_and_no_eta_line(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "status")

    assert (result.exit_code, result.stderr) == (0, "")
    assert squash(result.stdout) == (
        "Status for maya → Python backend engineer · revision 1\n"
        "Proof: claimed 0 · evidenced 0 · examined 0 · defended 0 · rejected 0\n"
        "Proven: none yet\n"
        f"{PROGRESS}"
    )


def test_status_shows_each_proof_skips_proven_levels_and_pending_exams(
    tmp_path: Path, session: Session, stored_maya: Profile
) -> None:
    path = refresh_path(session, stored_maya).path
    save_receipts(
        session,
        stored_maya.id,
        path,
        {
            "python:1:typed-functions": ReceiptView(Proof.EVIDENCED, True, None, None),
            "fastapi:1:first-endpoints": ReceiptView(Proof.EXAMINED, False, None, None),
            "rest-api:1:resource-routes": ReceiptView(Proof.REJECTED, False, None, "Only GET."),
            "automation-testing:1:first-tests": ReceiptView(Proof.CLAIMED, False, "Work.", None),
            "postgresql:1:connect": CLAIMED,
            "python:2:data-and-errors": ReceiptView(Proof.EVIDENCED, True, None, None),
        },
    )

    result = run_cli(tmp_path, "status")

    assert squash(result.stdout) == (
        "Status for maya → Python backend engineer · revision 1\n"
        "Proof: claimed 1 · evidenced 2 · examined 1 · defended 0 · rejected 1\n"
        "Skipped: 1\n"
        "Proven: Python 2, FastAPI 1\n"
        "576 of 724 minutes to go · 29 sessions at 20 min a day · ETA 2027-01-05\n"
        "Pending exams: 2"
    )


@pytest.mark.usefixtures("stored_maya")
def test_a_second_status_says_the_eta_is_unchanged(tmp_path: Path) -> None:
    run_cli(tmp_path, "status")

    result = run_cli(tmp_path, "status")

    assert squash(result.stdout).splitlines()[-1] == "ETA unchanged since the last check."


@pytest.mark.parametrize(
    ("last", "line"),
    [
        (date(2027, 1, 12), "ETA 1 day later than at the last check."),
        (date(2027, 1, 14), "ETA 1 day earlier than at the last check."),
        (date(2027, 1, 1), "ETA 12 days later than at the last check."),
        (date(2027, 2, 1), "ETA 19 days earlier than at the last check."),
    ],
)
def test_status_says_how_many_days_the_eta_moved_since_the_last_check(
    tmp_path: Path, session: Session, stored_maya: Profile, last: date, line: str
) -> None:
    session.store.profiles.set_last_eta(stored_maya.id, last)

    result = run_cli(tmp_path, "status")

    assert squash(result.stdout).splitlines()[-1] == line


def test_status_remembers_the_eta_it_showed(
    tmp_path: Path, session: Session, stored_maya: Profile
) -> None:
    run_cli(tmp_path, "status")

    assert session.store.profiles.get_last_eta(stored_maya.id) == date(2027, 1, 13)


def test_status_with_every_step_settled_says_done_and_has_no_eta_line(
    tmp_path: Path, session: Session, stored_maya: Profile
) -> None:
    path = refresh_path(session, stored_maya).path
    run_cli(tmp_path, "status")
    save_receipts(session, stored_maya.id, path, {step.key: CLAIMED for step in path.steps})

    result = run_cli(tmp_path, "status")

    assert squash(result.stdout).splitlines()[-1] == "Done."
    assert session.store.profiles.get_last_eta(stored_maya.id) is None


@pytest.mark.usefixtures("stored_maya")
def test_status_prints_the_revision_panel_first_when_the_path_changed(tmp_path: Path) -> None:
    run_cli(tmp_path, "path")
    run_cli(tmp_path, "profile", "goal", "set", "ai-engineer-python")

    lines = squash(run_cli(tmp_path, "status").stdout).splitlines()

    assert lines[0] == "Revision 2: goal changed to AI engineer (Python)"
    assert any(line.startswith("Status for maya → AI engineer (Python)") for line in lines)


@pytest.mark.usefixtures("blank_maya")
def test_status_without_a_goal_asks_for_one(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "status")

    assert result.exit_code == 1
    assert squash(result.stderr).startswith("Error: maya has no goal yet.")
