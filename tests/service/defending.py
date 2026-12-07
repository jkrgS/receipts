"""Helpers the defense tests share: fake questioner and grader, and a receipt to defend."""

import dataclasses
from collections.abc import Callable

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import Receipt
from receipts.examiner.schema import Grade, GradeContext
from receipts.examiner.service import Answer
from receipts.service.defending import DefenseStart, DefenseTarget, ask_defense, find_defense
from receipts.service.session import Session
from receipts.settings import Settings
from tests.examiner.fakes import Script, Step, make_grader, make_questioner
from tests.examiner.samples import Mark, make_grade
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


def issue_start(session: Session, profile: Profile, repo: TempRepo) -> DefenseStart:
    """Issue python:1 and ask its question offline, so the template asks it."""
    return ask_defense(session, issue_defendable(session, profile, repo))


def record_grading(monkeypatch: pytest.MonkeyPatch, outcome: Mark = "pass") -> list[GradeContext]:
    """Grade every answer `outcome` with no model, and return the contexts it was asked about."""
    asked: list[GradeContext] = []

    def grade_answer(ctx: GradeContext, _settings: Settings) -> Answer[Grade]:
        asked.append(ctx)
        return Answer(make_grade(outcome), "fake-grader", None)

    monkeypatch.setattr("receipts.service.defending.grade", grade_answer)
    return asked


def change_during_grading(
    monkeypatch: pytest.MonkeyPatch,
    session: Session,
    profile: Profile,
    change: Callable[[Receipt], Receipt],
    outcome: Mark = "pass",
) -> None:
    """Grade every answer `outcome`, after saving python:1 as `change` makes it, as an exam may."""

    def grade_meanwhile(_ctx: GradeContext, _settings: Settings) -> Answer[Grade]:
        receipts = session.store.receipts
        receipts.save(change(receipts.list_for(profile.id)[PYTHON_1]), None)
        return Answer(make_grade(outcome), "fake-grader", None)

    monkeypatch.setattr("receipts.service.defending.grade", grade_meanwhile)
