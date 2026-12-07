"""Helpers the examining tests share: a fake examiner, and a receipt it can examine."""

import subprocess
from types import SimpleNamespace
from typing import Any

import pytest

from receipts.domain.profile import Profile
from receipts.domain.receipts import Receipt
from receipts.service.session import Session
from tests.examiner.fakes import Script, Step, make_agent
from tests.practice import UTIL
from tests.repos import TempRepo
from tests.service.repos import link_practice, verify_repo

PYTHON_1 = "python:1:typed-functions"
FASTAPI_1 = "fastapi:1:first-endpoints"
OFFLINE = "examiner offline: ANTHROPIC_API_KEY is not set"


def use_examiner(
    monkeypatch: pytest.MonkeyPatch, *steps: Step, name: str = "fake-examiner"
) -> Script:
    """Set a fake key and replace the examiner's builder with one on a scripted model."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-key")
    script = Script(steps, name)
    monkeypatch.setattr(
        "receipts.examiner.service.build_examiner", lambda *_args: make_agent(script)
    )
    return script


def issue_python_1(session: Session, profile: Profile, repo: TempRepo) -> Receipt:
    """Link the repository, commit `app/util.py`, verify, and return the receipt of python:1."""
    link_practice(session, profile, repo)
    repo.commit({"app/util.py": UTIL}, "Add util")
    return verify_repo(session, profile, repo).issued[0].receipt


class FakePopen:
    """Records how a process was started, and starts none."""

    def __init__(self, command: list[str], **options: Any) -> None:
        self.command = command
        self.options = options
        self.log_name = options["stdout"].name


def fake_popen(monkeypatch: pytest.MonkeyPatch) -> list[FakePopen]:
    """Replace `subprocess.Popen` with a recorder, and return the list it fills."""
    started: list[FakePopen] = []

    def start(command: list[str], **options: Any) -> FakePopen:
        started.append(FakePopen(command, **options))
        return started[-1]

    # Only the examining module's view of subprocess changes, so git still runs in the tests.
    monkeypatch.setattr(
        "receipts.service.examining.subprocess",
        SimpleNamespace(Popen=start, DEVNULL=subprocess.DEVNULL),
    )
    return started
