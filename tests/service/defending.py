"""Helpers the defense tests share: fake questioner and grader, and a receipt to defend."""

import dataclasses

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import Receipt
from receipts.service.defending import DefenseTarget, find_defense
from receipts.service.session import Session
from tests.examiner.fakes import Script, Step, make_grader, make_questioner
from tests.repos import TempRepo
from tests.service.examining import PYTHON_1, issue_python_1

TITLE = "Typed functions and modules"
OFFLINE = "examiner offline: ANTHROPIC_API_KEY is not set"


def set_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """Set a fake key, so the examiner is online and the fakes below can answer."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-key")


def use_questioner(
    monkeypatch: pytest.MonkeyPatch, *steps: Step, name: str = "fake-questioner"
) -> Script:
    """Ask every question from a scripted model, and return the script, which counts its calls."""
    script = Script(steps, name)
    set_key(monkeypatch)
    monkeypatch.setattr(
        "receipts.examiner.service.build_questioner", lambda *_args: make_questioner(script)
    )
    return script


def use_grader(monkeypatch: pytest.MonkeyPatch, *steps: Step, name: str = "fake-grader") -> Script:
    """Grade every answer from a scripted model, and return the script, which counts its calls."""
    script = Script(steps, name)
    set_key(monkeypatch)
    monkeypatch.setattr(
        "receipts.examiner.service.build_grader", lambda *_args: make_grader(script)
    )
    return script


def set_proof(session: Session, receipt: Receipt, proof: Proof) -> Receipt:
    """Save the receipt with another proof, links kept, and return it as stored."""
    return session.store.receipts.save(dataclasses.replace(receipt, proof=proof), None)


def find_python_1(session: Session, profile: Profile) -> DefenseTarget:
    """Find the defense of python:1."""
    return find_defense(session, profile, PYTHON_1)


def issue_defendable(session: Session, profile: Profile, repo: TempRepo) -> DefenseTarget:
    """Issue python:1 (its exam pending, no key set) and return its defense target."""
    issue_python_1(session, profile, repo)
    return find_python_1(session, profile)
