from pathlib import Path

import pytest
from pydantic_ai.exceptions import ModelAPIError

from receipts.errors import format_path
from tests.cli.runner import read_plain, run_cli, squash
from tests.examiner.fakes import Script, make_agent
from tests.examiner.samples import make_verdict
from tests.repos import TempRepo
from tests.service.examining import IN_BACKGROUND, SKIPPED, fake_popen, use_agent, use_examiner

pytestmark = pytest.mark.usefixtures("fixed_today")


def test_verify_shows_the_verdict_under_each_receipt_indented_like_the_hits(
    committed: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, sha = committed
    use_examiner(monkeypatch, make_verdict("needs_work"))

    lines = read_plain(home, "verify")

    assert lines[1] == f"Receipt: Typed functions and modules (Python 1) · evidenced · {sha[:7]}"
    assert lines[2:8] == [
        "  app/util.py:1-2 · python.typed_functions",
        "  app/util.py:5-6 · python.typed_functions",
        "  app/util.py:9-10 · python.typed_functions",
        "  Verdict: needs work · level 1 · fake-examiner",
        "    Both parameters and the return type are annotated.",
        "    Cited app/util.py:1: def add",
    ]
    assert lines[8:10] == [
        "    Strengths: Full annotations",
        "    Micro-task: Annotate the next function in app/util.py.",
    ]


def test_verify_shows_an_examined_receipt_with_its_proof_as_saved(
    committed: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, sha = committed
    use_examiner(monkeypatch, make_verdict("pass"))

    lines = squash(run_cli(home, "verify").stdout).splitlines()

    assert lines[1] == f"Receipt: Typed functions and modules (Python 1) · examined · {sha[:7]}"
    assert "Verdict: pass · level 1 · fake-examiner" in lines


def test_verify_names_the_models_that_failed_before_the_one_that_answered(
    committed: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = committed
    primary = Script([ModelAPIError("primary-model", "down")], name="primary-model")
    fallback = Script([make_verdict("pass")], name="fallback-model")
    use_agent(monkeypatch, lambda: make_agent(primary, fallback))

    lines = squash(run_cli(home, "verify").stdout).splitlines()

    assert "Verdict: pass · level 1 · fallback-model" in lines
    assert "Answered by fallback-model after primary-model failed." in lines


def test_verify_shows_a_failed_exam_as_pending_with_its_reason(
    committed: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = committed
    monkeypatch.setenv("RECEIPTS_LLM_FAULT", "api_error")
    monkeypatch.setenv("RECEIPTS_FALLBACK_MODEL", "")

    lines = read_plain(home, "verify")

    assert lines[5:7] == [
        "  Exam pending: provider error (ModelAPIError)",
        "    Your receipt counts as evidenced; run receipts exam --pending to try again.",
    ]


def test_verify_no_exam_says_the_exam_waits_after_the_receipts(
    committed: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = committed
    script = use_examiner(monkeypatch, make_verdict("pass"))

    lines = squash(run_cli(home, "verify", "--no-exam").stdout).splitlines()

    assert lines[5:7] == [
        SKIPPED,
        "692 of 724 minutes to go · 35 sessions at 20 min a day · ETA 2027-01-11",
    ]
    assert not any(line.startswith(("Verdict", "Exam pending")) for line in lines)
    assert script.calls == 0


def test_verify_in_background_mode_starts_the_exam_and_says_so(
    committed: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = committed
    monkeypatch.setenv("RECEIPTS_EXAM_MODE", "background")
    started = fake_popen(monkeypatch)

    lines = squash(run_cli(home, "verify").stdout).splitlines()

    assert lines[5] == IN_BACKGROUND
    assert len(started) == 1


def test_verify_with_exams_off_prints_no_exam_block_and_no_sentence(
    committed: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = committed
    monkeypatch.setenv("RECEIPTS_EXAM_MODE", "off")

    lines = squash(run_cli(home, "verify").stdout).splitlines()

    assert lines[5].startswith("692 of 724 minutes")


def test_verify_prints_no_sentence_when_nothing_was_issued(
    committed: tuple[Path, str], git_repo_in_cwd: TempRepo
) -> None:
    home, _ = committed
    run_cli(home, "verify")
    git_repo_in_cwd.commit({"notes.md": "# Notes\n"}, "Add notes")

    lines = squash(run_cli(home, "verify", "--no-exam").stdout).splitlines()

    assert SKIPPED not in lines
    assert (
        lines[0]
        == f"Scanned 1 commit in {format_path(git_repo_in_cwd.root.resolve())}: 0 new hits."
    )
