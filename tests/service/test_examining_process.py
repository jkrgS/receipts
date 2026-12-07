import fcntl
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from receipts.service.examining import hold_exam_lock, start_background_exam
from receipts.settings import Settings
from tests.examiner.fakes import make_settings
from tests.service.examining import FakePopen, fake_popen


@pytest.fixture
def popen(monkeypatch: pytest.MonkeyPatch) -> list[FakePopen]:
    """Replace `subprocess.Popen`, so no process starts, and list the ones that would have."""
    return fake_popen(monkeypatch)


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return make_settings(tmp_path / "data")


def test_the_background_exam_runs_pending_exams_quietly_in_a_fresh_interpreter(
    popen: list[FakePopen], settings: Settings
) -> None:
    start_background_exam(settings, "maya")

    [started] = popen
    assert started.command == [
        sys.executable,
        "-P",
        "-m",
        "receipts",
        "--home",
        str(settings.home),
        "--profile",
        "maya",
        "exam",
        "--pending",
        "--quiet",
    ]


def test_the_background_exam_detaches_and_writes_to_the_log(
    popen: list[FakePopen], settings: Settings
) -> None:
    start_background_exam(settings, "maya")

    [started] = popen
    assert started.options["stdin"] == subprocess.DEVNULL
    assert started.options["start_new_session"] is True
    assert started.options["stdout"] is started.options["stderr"]
    assert started.log_name == str(settings.log_path)
    assert settings.log_path.parent.is_dir()


def test_the_background_exam_appends_to_a_log_that_exists(
    popen: list[FakePopen], settings: Settings
) -> None:
    settings.log_path.parent.mkdir(parents=True)
    settings.log_path.write_text("earlier line\n", encoding="utf-8")

    start_background_exam(settings, "maya")

    assert popen
    assert settings.log_path.read_text(encoding="utf-8") == "earlier line\n"


def test_the_lock_is_held_inside_the_block_and_free_after_it(settings: Settings) -> None:
    lock_path = settings.home / "exam.lock"

    with hold_exam_lock(settings), lock_path.open("ab") as probe, pytest.raises(BlockingIOError):
        fcntl.flock(probe, fcntl.LOCK_EX | fcntl.LOCK_NB)

    with lock_path.open("ab") as probe:
        fcntl.flock(probe, fcntl.LOCK_EX | fcntl.LOCK_NB)


def test_a_second_holder_waits_until_the_first_lets_go(settings: Settings) -> None:
    events: list[str] = []
    first_in, release, second_started = threading.Event(), threading.Event(), threading.Event()

    def first() -> None:
        with hold_exam_lock(settings):
            events.append("first in")
            first_in.set()
            release.wait(5)
            events.append("first out")

    def second() -> None:
        first_in.wait(5)
        second_started.set()
        with hold_exam_lock(settings):
            events.append("second in")

    threads = [threading.Thread(target=first), threading.Thread(target=second)]
    for thread in threads:
        thread.start()
    second_started.wait(5)
    threading.Event().wait(0.3)  # long enough for the second holder to reach the lock
    release.set()
    for thread in threads:
        thread.join(5)

    assert events == ["first in", "first out", "second in"]
