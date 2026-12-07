from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.service.session import Session
from tests.cli.runner import run_cli, squash
from tests.service.receipts import save_proof

pytestmark = pytest.mark.usefixtures("fixed_today", "stored_maya")
CLAIM = (
    "Claimed Your first pytest tests. It counts as done; "
    "commit the code and run receipts verify to back it with evidence."
)


def test_claim_says_the_step_counts_as_done(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "claim", "4")

    assert (result.exit_code, result.stderr) == (0, "")
    assert squash(result.stdout) == CLAIM


def test_a_claim_shows_in_status(tmp_path: Path) -> None:
    run_cli(tmp_path, "claim", "4")

    status = squash(run_cli(tmp_path, "status").stdout).splitlines()

    assert status[1] == "Proof: claimed 1 · evidenced 0 · examined 0 · defended 0 · rejected 0"


def test_claiming_twice_is_an_error(tmp_path: Path) -> None:
    run_cli(tmp_path, "claim", "4")

    result = run_cli(tmp_path, "claim", "4")

    assert result.exit_code == 1
    assert squash(result.stderr) == "Error: Your first pytest tests is already claimed."
    assert result.stdout == ""


def test_claiming_a_rejected_step_says_only_new_code_answers_it(
    tmp_path: Path, session: Session, stored_maya: Profile
) -> None:
    save_proof(session, stored_maya, Proof.REJECTED)

    result = run_cli(tmp_path, "claim", "4")

    assert result.exit_code == 1
    assert squash(result.stderr) == (
        "Error: Your first pytest tests was rejected.\n"
        "Commit code that shows the skill, then run receipts verify."
    )


def test_claiming_a_step_that_is_not_in_the_path_is_an_error(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "claim", "99")

    assert result.exit_code == 1
    assert squash(result.stderr) == (
        "Error: Step 99 is not in the path.\nRun receipts path to see its steps."
    )


def test_a_key_prefix_in_any_case_names_a_step(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "claim", "Automation-Testing:1")

    assert squash(result.stdout) == CLAIM


def test_skip_prints_the_step_and_the_reason_as_saved(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "skip", "postgresql:1", "--reason", "  I run Postgres at work.  ")

    assert (result.exit_code, result.stderr) == (0, "")
    assert squash(result.stdout) == "Skipped Run Postgres and connect: I run Postgres at work."


def test_skip_without_a_reason_is_a_usage_error(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "skip", "5")

    assert result.exit_code == 2
    assert "--reason" in squash(result.stderr)


def test_skip_with_a_blank_reason_is_an_error(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "skip", "5", "--reason", "  ")

    assert result.exit_code == 1
    assert squash(result.stderr) == "Error: A skip needs a reason.\nPass --reason TEXT."


def test_a_skipped_step_shows_in_status_and_in_the_path(tmp_path: Path) -> None:
    run_cli(tmp_path, "skip", "5", "--reason", "At work.")

    status = squash(run_cli(tmp_path, "status").stdout).splitlines()
    rows = squash(run_cli(tmp_path, "path").stdout).splitlines()

    assert status[2] == "Skipped: 1"
    assert rows[6].endswith("skipped")


def test_skipping_a_step_with_evidence_is_an_error(
    tmp_path: Path, session: Session, stored_maya: Profile
) -> None:
    save_proof(session, stored_maya, Proof.EVIDENCED)

    result = run_cli(tmp_path, "skip", "4", "--reason", "At work.")

    assert result.exit_code == 1
    assert squash(result.stderr) == (
        "Error: Your first pytest tests already has a receipt: evidenced.\n"
        "A step with evidence counts as done; there is nothing to skip."
    )


def test_claim_and_skip_print_the_revision_panel_first_when_the_path_changed(
    tmp_path: Path,
) -> None:
    run_cli(tmp_path, "path")
    run_cli(tmp_path, "profile", "goal", "set", "ai-engineer-python")

    claim = squash(run_cli(tmp_path, "claim", "1").stdout).splitlines()
    run_cli(tmp_path, "profile", "goal", "set", "python-backend")
    skip = squash(run_cli(tmp_path, "skip", "1", "--reason", "Known.").stdout).splitlines()

    assert claim[0] == "Revision 2: goal changed to AI engineer (Python)"
    assert claim[-1].startswith("Claimed ")
    assert skip[0] == "Revision 3: goal changed to Python backend engineer"
    assert skip[-1] == "Skipped Typed functions and modules: Known."
