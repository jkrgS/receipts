from datetime import timedelta
from pathlib import Path

from receipts.examiner.limits import PAUSE, Ledger, read_ledger, record_run
from tests.examiner.limits import NOW, write_ledger


def test_a_failed_run_creates_the_home_and_counts_one_failure(tmp_path: Path) -> None:
    home = tmp_path / "new" / "home"

    record_run(home, NOW, failed=True, tokens=0)

    assert read_ledger(home) == Ledger(failures=1)
    assert sorted(path.name for path in home.iterdir()) == ["examiner.json", "examiner.lock"]


def test_the_third_failure_in_a_row_pauses_for_five_minutes(tmp_path: Path) -> None:
    for _ in range(2):
        record_run(tmp_path, NOW, failed=True, tokens=0)
    assert read_ledger(tmp_path).paused_until is None

    record_run(tmp_path, NOW, failed=True, tokens=0)

    assert read_ledger(tmp_path) == Ledger(failures=3, paused_until=NOW + PAUSE)


def test_a_failed_trial_pauses_again_from_its_own_time(tmp_path: Path) -> None:
    write_ledger(tmp_path, failures=3, paused_until=NOW - timedelta(minutes=1))
    later = NOW + timedelta(minutes=10)

    record_run(tmp_path, later, failed=True, tokens=0)

    assert read_ledger(tmp_path) == Ledger(failures=4, paused_until=later + PAUSE)


def test_a_success_starts_the_failures_over_and_ends_the_pause(tmp_path: Path) -> None:
    write_ledger(tmp_path, failures=3, paused_until=NOW - timedelta(minutes=1))

    record_run(tmp_path, NOW, failed=False, tokens=40)

    assert read_ledger(tmp_path) == Ledger(day=NOW.date(), tokens=40)


def test_a_failure_leaves_the_days_tokens_alone(tmp_path: Path) -> None:
    write_ledger(tmp_path, day=NOW.date(), tokens=90)

    record_run(tmp_path, NOW, failed=True, tokens=0)

    assert read_ledger(tmp_path) == Ledger(failures=1, day=NOW.date(), tokens=90)


def test_the_days_tokens_add_up_and_start_again_on_a_new_date(tmp_path: Path) -> None:
    record_run(tmp_path, NOW, failed=False, tokens=100)
    record_run(tmp_path, NOW, failed=False, tokens=250)
    assert read_ledger(tmp_path) == Ledger(day=NOW.date(), tokens=350)

    tomorrow = NOW + timedelta(days=1)
    record_run(tmp_path, tomorrow, failed=False, tokens=5)

    assert read_ledger(tmp_path) == Ledger(day=tomorrow.date(), tokens=5)


def test_a_damaged_ledger_is_replaced_by_the_next_run(tmp_path: Path) -> None:
    (tmp_path / "examiner.json").write_text("{broken", encoding="utf-8")

    record_run(tmp_path, NOW, failed=True, tokens=0)

    assert read_ledger(tmp_path) == Ledger(failures=1)


def test_a_home_that_cannot_be_written_never_raises(tmp_path: Path) -> None:
    not_a_folder = tmp_path / "file"
    not_a_folder.write_text("x", encoding="utf-8")

    record_run(not_a_folder, NOW, failed=True, tokens=0)
    record_run(not_a_folder / "inner", NOW, failed=False, tokens=3)

    assert not_a_folder.read_text(encoding="utf-8") == "x"


def test_a_ledger_that_cannot_be_replaced_never_raises(tmp_path: Path) -> None:
    (tmp_path / "examiner.json").mkdir()

    record_run(tmp_path, NOW, failed=True, tokens=0)

    assert sorted(path.name for path in tmp_path.iterdir()) == ["examiner.json", "examiner.lock"]


def test_a_stale_scratch_file_is_replaced_and_leaves_nothing_behind(tmp_path: Path) -> None:
    (tmp_path / "examiner.json.tmp").write_text("left by a crashed run", encoding="utf-8")

    record_run(tmp_path, NOW, failed=True, tokens=0)

    assert read_ledger(tmp_path) == Ledger(failures=1)
    assert sorted(path.name for path in tmp_path.iterdir()) == ["examiner.json", "examiner.lock"]
