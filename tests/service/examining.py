"""Helpers the examining tests share: a fake examiner, and a receipt it can examine."""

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
