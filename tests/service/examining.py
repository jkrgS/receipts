"""Helpers the examining tests share: a fake examiner, and a receipt it can examine."""

import dataclasses
import fcntl
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import IO

import pytest
from pydantic_ai import Agent

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus, Receipt
from receipts.examiner.schema import ExamContext, ExamRecord, Verdict
from receipts.service.planning import refresh_path
from receipts.service.session import Session
from receipts.settings import ExamMode
from tests.examiner.fakes import Script, Step, make_agent
from tests.examiner.samples import make_verdict
from tests.practice import UTIL
from tests.repos import TempRepo
from tests.service.repos import link_practice, verify_repo

PYTHON_1 = "python:1:typed-functions"
FASTAPI_1 = "fastapi:1:first-endpoints"
OFFLINE = "examiner offline: ANTHROPIC_API_KEY is not set"
IN_BACKGROUND = "Exams run in the background; receipts status counts the ones still pending."
SKIPPED = "Exams skipped; run receipts exam --pending when you're ready."


def set_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """Set a fake key, so the examiner is online and the fakes can answer."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-key")


def use_agent(
    monkeypatch: pytest.MonkeyPatch, make: Callable[[], Agent[ExamContext, Verdict]]
) -> None:
    """Set a fake key and replace the examiner's builder with one that makes `make()`."""
    set_key(monkeypatch)
    monkeypatch.setattr("receipts.examiner.service.build_examiner", lambda *_args: make())


def use_examiner(
    monkeypatch: pytest.MonkeyPatch, *steps: Step, name: str = "fake-examiner"
) -> Script:
    """Answer every exam from a scripted model, and return the script, which counts its calls."""
    script = Script(steps, name)
    use_agent(monkeypatch, lambda: make_agent(script))
    return script


def set_exam_mode(session: Session, mode: ExamMode) -> Session:
    """Return the session with its settings in the given exam mode."""
    return dataclasses.replace(
        session, settings=dataclasses.replace(session.settings, exam_mode=mode)
    )


def is_lock_held(home: Path) -> bool:
    """Say whether someone else holds the exam lock under `home`."""
    with (home / "exam.lock").open("ab") as other:
        try:
            fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        return False


def issue_python_1(session: Session, profile: Profile, repo: TempRepo) -> Receipt:
    """Link the repository, commit `app/util.py`, verify, and return the receipt of python:1."""
    link_practice(session, profile, repo)
    repo.commit({"app/util.py": UTIL}, "Add util")
    return verify_repo(session, profile, repo).issued[0].receipt


@dataclass(frozen=True, slots=True)
class FakePopen:
    """Records how a process was started, and starts none."""

    command: list[str]
    stdin: int
    stdout: IO[bytes]
    stderr: IO[bytes]
    start_new_session: bool

    @property
    def log_name(self) -> str:
        """The path of the file the process writes to."""
        return str(self.stdout.name)


def fake_popen(monkeypatch: pytest.MonkeyPatch) -> list[FakePopen]:
    """Replace `subprocess.Popen` with a recorder, and return the list it fills."""
    started: list[FakePopen] = []

    def start(
        command: list[str],
        *,
        stdin: int,
        stdout: IO[bytes],
        stderr: IO[bytes],
        start_new_session: bool,
    ) -> FakePopen:
        started.append(FakePopen(command, stdin, stdout, stderr, start_new_session))
        return started[-1]

    # Only the examining module's view of subprocess changes, so git still runs in the tests.
    monkeypatch.setattr(
        "receipts.service.examining.subprocess",
        SimpleNamespace(Popen=start, DEVNULL=subprocess.DEVNULL),
    )
    return started


def make_exam_record(task: str = "Annotate the next function.") -> ExamRecord:
    """Build the record of a needs-work verdict from `fake-examiner` that sets `task`."""
    verdict = make_verdict("needs_work", level=1).model_copy(update={"next_micro_task": task})
    return ExamRecord(verdict=verdict, model="fake-examiner", failed_models=("primary",))


def save_judged(
    session: Session, profile: Profile, key: str, task: str, *, skipped: str | None = None
) -> Receipt:
    """Save an evidenced receipt of `key` that holds a verdict with the given micro-task."""
    step = next(step for step in refresh_path(session, profile).path.steps if step.key == key)
    receipt = Receipt(
        None,
        profile.id,
        key,
        step.template.skill_id,
        step.template.level,
        Proof.EVIDENCED,
        None,
        None,
        ExamStatus.DONE,
        None,
        skipped,
        verdict_json=make_exam_record(task).model_dump_json(),
    )
    return session.store.receipts.save(receipt, ())
