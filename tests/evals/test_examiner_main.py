from pathlib import Path

import pytest
from pydantic_ai import Agent
from pydantic_ai.exceptions import ModelAPIError

from evals.cases import load_cases
from evals.examiner import CASES_DIR, main
from receipts.examiner.schema import ExamContext, Verdict
from tests.evals.answers import make_answer
from tests.examiner.fakes import Script, Step, make_agent

_FAKE_KEY = "sk-ant-" + "x" * 24


def _use_script(monkeypatch: pytest.MonkeyPatch, script: Script) -> None:
    def build(*_: object) -> Agent[ExamContext, Verdict]:
        return make_agent(script)

    monkeypatch.setattr("evals.examiner.build_examiner", build)


def test_without_a_key_it_prints_the_offline_failure_and_exits_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    script = Script([ModelAPIError("fake", "must not be called")])
    _use_script(monkeypatch, script)

    assert main({"RECEIPTS_HOME": str(tmp_path)}) == 1

    assert capsys.readouterr().out == "examiner offline: ANTHROPIC_API_KEY is not set\n"
    assert script.calls == 0


def test_with_a_key_it_prints_the_table_and_exits_0(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _use_script(monkeypatch, Script([make_answer(case) for case in load_cases(CASES_DIR)]))

    status = main({"RECEIPTS_HOME": str(tmp_path), "ANTHROPIC_API_KEY": _FAKE_KEY})

    lines = capsys.readouterr().out.splitlines()
    assert status == 0
    assert lines[:3] == [
        "Models: anthropic:claude-sonnet-5-5, falling back to anthropic:claude-haiku-5-5",
        "",
        "| Case | Expected | Outcome | Right | Model | Retries | Seconds |",
    ]
    assert len(lines) == 2 + 2 + 12 + 2
    assert lines[-1] == "Accuracy: 12 of 12"


@pytest.mark.parametrize(
    ("env", "models"),
    [
        pytest.param(
            {"RECEIPTS_MODEL": "openai:big", "RECEIPTS_FALLBACK_MODEL": "openai:small"},
            "Models: openai:big, falling back to openai:small",
            id="both",
        ),
        pytest.param(
            {"RECEIPTS_FALLBACK_MODEL": ""},
            "Models: anthropic:claude-sonnet-5-5",
            id="no-fallback",
        ),
    ],
)
def test_the_models_line_names_the_fallback_only_when_there_is_one(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    env: dict[str, str],
    models: str,
) -> None:
    _use_script(monkeypatch, Script([make_answer(case) for case in load_cases(CASES_DIR)]))
    keys = {"ANTHROPIC_API_KEY": _FAKE_KEY, "OPENAI_API_KEY": _FAKE_KEY}

    main({"RECEIPTS_HOME": str(tmp_path), **keys, **env})

    assert capsys.readouterr().out.splitlines()[:2] == [models, ""]


def test_a_wrong_outcome_still_exits_0(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _use_script(monkeypatch, Script([make_answer(case, "pass") for case in load_cases(CASES_DIR)]))

    status = main({"RECEIPTS_HOME": str(tmp_path), "ANTHROPIC_API_KEY": _FAKE_KEY})

    assert status == 0
    assert capsys.readouterr().out.splitlines()[-1] == "Accuracy: 5 of 12"


def test_a_case_that_could_not_run_exits_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _use_script(monkeypatch, Script([ModelAPIError("fake", "down")]))

    status = main({"RECEIPTS_HOME": str(tmp_path), "ANTHROPIC_API_KEY": _FAKE_KEY})

    out = capsys.readouterr().out
    assert status == 1
    assert out.count("failed: provider error (ModelAPIError)") == 12
    assert out.splitlines()[-1] == "Accuracy: 0 of 12"


def test_one_case_that_could_not_run_among_good_answers_exits_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    steps: list[Step] = [make_answer(case) for case in load_cases(CASES_DIR)]
    steps[4] = ModelAPIError("fake", "down")
    _use_script(monkeypatch, Script(steps))

    status = main({"RECEIPTS_HOME": str(tmp_path), "ANTHROPIC_API_KEY": _FAKE_KEY})

    out = capsys.readouterr().out
    assert status == 1
    assert out.count("failed: provider error (ModelAPIError)") == 1
    assert out.splitlines()[-1] == "Accuracy: 11 of 12"
