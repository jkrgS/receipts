from pathlib import Path

from pydantic_ai import Agent
from pydantic_ai.exceptions import ContentFilterError, ModelAPIError

from receipts.examiner.failures import log_failure
from receipts.examiner.schema import ExamContext, Verdict
from receipts.examiner.service import run_agent
from tests.examiner.fakes import Script, make_agent, make_settings
from tests.examiner.samples import make_context


def _cannot_build() -> Agent[ExamContext, Verdict]:
    raise RuntimeError("cannot build")


def _read_log_lines(home: Path) -> list[str]:
    return (home / "logs" / "receipts.log").read_text(encoding="utf-8").splitlines()


def test_a_failure_is_one_line_with_the_class_and_the_message(tmp_path: Path) -> None:
    log_failure(RuntimeError("boom"), "unexpected", make_settings(tmp_path))

    assert _read_log_lines(tmp_path) == ["RuntimeError: boom"]


def test_each_failure_appends_a_line(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)

    log_failure(RuntimeError("one"), "x", settings)
    log_failure(ValueError("two"), "x", settings)

    assert _read_log_lines(tmp_path) == ["RuntimeError: one", "ValueError: two"]


def test_a_message_over_several_lines_is_squashed_to_one(tmp_path: Path) -> None:
    log_failure(RuntimeError("a\n\n  b\tc\r\nd"), "x", make_settings(tmp_path))

    assert _read_log_lines(tmp_path) == ["RuntimeError: a b c d"]


def test_the_home_directory_is_masked(home: Path, tmp_path: Path) -> None:
    log_failure(RuntimeError(f"cannot read {home}/notes.txt"), "x", make_settings(tmp_path))

    assert _read_log_lines(tmp_path) == ["RuntimeError: cannot read ~/notes.txt"]


def test_the_log_takes_the_message_not_the_models_answer(tmp_path: Path) -> None:
    error = ContentFilterError("the model refused", body="MODEL ANSWER WITH CODE")

    log_failure(error, "the model declined to review this code", make_settings(tmp_path))

    assert _read_log_lines(tmp_path) == ["ContentFilterError: the model refused"]


def test_a_failure_without_a_message_attribute_logs_its_text(tmp_path: Path) -> None:
    log_failure(KeyError("missing"), "x", make_settings(tmp_path))

    assert _read_log_lines(tmp_path) == ["KeyError: 'missing'"]


def test_a_run_logs_the_class_and_message_but_no_traceback_or_prompt(tmp_path: Path) -> None:
    answer = run_agent(_cannot_build, "PROMPT WITH CODE", make_context(), make_settings(tmp_path))

    assert answer.failure == "unexpected examiner error (details in receipts.log)"
    assert _read_log_lines(tmp_path) == ["RuntimeError: cannot build"]


def test_a_log_that_cannot_be_written_does_not_stop_the_exam(tmp_path: Path) -> None:
    blocker = tmp_path / "blocker"
    blocker.write_text("a file where the home folder should be", encoding="utf-8")

    answer = run_agent(_cannot_build, "p", make_context(), make_settings(blocker))

    assert answer.failure == "unexpected examiner error (details in receipts.log)"


def test_a_group_logs_its_failure_text_not_the_groups_own_message(tmp_path: Path) -> None:
    primary = Script([ModelAPIError("first", "down")], "first")
    fallback = Script([ModelAPIError("second", "down")], "second")

    run_agent(lambda: make_agent(primary, fallback), "p", make_context(), make_settings(tmp_path))

    assert _read_log_lines(tmp_path) == [
        "FallbackExceptionGroup: both models failed: "
        "first: provider error (ModelAPIError); second: provider error (ModelAPIError)"
    ]
