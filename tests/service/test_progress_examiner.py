from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.service.progress import show_status
from receipts.service.session import Session
from tests.examiner.limits import FAR_PAUSES, budget_text, far_pause, paused_text, write_ledger


def test_a_status_names_nothing_while_no_limit_holds(
    session: Session, stored_maya: Profile
) -> None:
    assert show_status(session, stored_maya).examiner is None


def test_a_status_names_a_pause_that_holds(
    tmp_path: Path, session: Session, stored_maya: Profile
) -> None:
    until = datetime.now().astimezone() + timedelta(minutes=3)
    write_ledger(tmp_path, failures=3, paused_until=until)

    assert show_status(session, stored_maya).examiner == paused_text(until)


def test_a_status_names_a_used_up_budget_and_not_an_old_pause(
    tmp_path: Path, session: Session, stored_maya: Profile
) -> None:
    now = datetime.now().astimezone()
    limit = session.settings.llm_daily_tokens
    write_ledger(tmp_path, failures=3, paused_until=now - timedelta(minutes=1))
    assert show_status(session, stored_maya).examiner is None

    write_ledger(tmp_path, day=now.date(), tokens=limit)

    assert show_status(session, stored_maya).examiner == budget_text(limit)


@pytest.mark.parametrize("kind", FAR_PAUSES)
def test_a_pause_too_far_ahead_is_not_named_east_of_utc(
    tmp_path: Path,
    session: Session,
    stored_maya: Profile,
    set_timezone: Callable[[str], None],
    kind: str,
) -> None:
    set_timezone("Asia/Tokyo")
    write_ledger(tmp_path, failures=3, paused_until=far_pause(kind, datetime.now().astimezone()))

    assert show_status(session, stored_maya).examiner is None
