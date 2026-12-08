from datetime import datetime, timedelta
from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof, ReceiptView
from receipts.service.planning import refresh_path
from receipts.service.session import Session
from tests.cli.runner import run_cli, squash
from tests.examiner.limits import budget_text, paused_text, write_ledger
from tests.service.receipts import save_receipts

pytestmark = pytest.mark.usefixtures("fixed_today")


@pytest.mark.usefixtures("stored_maya")
def test_status_prints_nothing_about_the_examiner_while_no_limit_holds(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "status")

    assert "Examiner" not in result.stdout


@pytest.mark.usefixtures("stored_maya")
def test_status_names_a_pause_on_its_last_line(tmp_path: Path) -> None:
    until = datetime.now().astimezone() + timedelta(minutes=4)
    write_ledger(tmp_path, failures=3, paused_until=until)

    lines = squash(run_cli(tmp_path, "status").stdout).splitlines()

    assert lines[-1] == f"Examiner: {paused_text(until)}"


def test_status_names_a_used_up_budget_after_the_pending_exams(
    tmp_path: Path, session: Session, stored_maya: Profile, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("RECEIPTS_LLM_DAILY_TOKENS", "100")
    path = refresh_path(session, stored_maya).path
    pending = ReceiptView(Proof.EVIDENCED, True, None, None)
    save_receipts(session, stored_maya.id, path, {path.steps[0].key: pending})
    write_ledger(tmp_path, day=datetime.now().astimezone().date(), tokens=100)

    result = run_cli(tmp_path, "status")

    assert squash(result.stdout).splitlines()[-2:] == [
        "Pending exams: 1",
        f"Examiner: {budget_text(100)}",
    ]
