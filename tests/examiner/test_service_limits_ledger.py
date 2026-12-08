from datetime import datetime
from functools import partial
from pathlib import Path

import pytest
from pydantic_ai import Agent
from pydantic_ai.exceptions import ModelAPIError

from receipts.examiner.limits import read_ledger
from receipts.examiner.schema import ExamContext, Verdict
from receipts.examiner.service import examine, run_agent
from tests.examiner.fakes import GOOD, Script, make_agent, make_settings
from tests.examiner.samples import make_context

DOWN = ModelAPIError("m", "down")


@pytest.fixture(autouse=True)
def key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-" + "x" * 24)


def _same(agent: Agent[ExamContext, Verdict]) -> Agent[ExamContext, Verdict]:
    return agent


def test_a_damaged_ledger_never_blocks_an_exam(tmp_path: Path) -> None:
    (tmp_path / "examiner.json").write_text("{broken", encoding="utf-8")

    outcome = examine(make_context(), make_settings(tmp_path), agent=make_agent(Script([GOOD])))

    assert outcome.verdict == GOOD
    ledger = read_ledger(tmp_path)
    assert (ledger.failures, ledger.day) == (0, datetime.now().astimezone().date())
    assert ledger.tokens > 0


def test_a_home_that_cannot_be_written_never_breaks_an_exam(tmp_path: Path) -> None:
    home = tmp_path / "file"
    home.write_text("x", encoding="utf-8")

    outcome = examine(make_context(), make_settings(home), agent=make_agent(Script([GOOD])))

    assert outcome.verdict == GOOD


def test_an_offline_call_records_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY")

    outcome = examine(make_context(), make_settings(tmp_path), agent=make_agent(Script([GOOD])))

    assert outcome.failure == "examiner offline: ANTHROPIC_API_KEY is not set"
    assert list(tmp_path.iterdir()) == []


def test_run_agent_alone_writes_no_ledger(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    for step in (DOWN, DOWN, DOWN, GOOD):
        agent = make_agent(Script([step]))
        run_agent(partial(_same, agent), "p", make_context(), settings)

    assert not (tmp_path / "examiner.json").exists()
    assert not (tmp_path / "examiner.lock").exists()
