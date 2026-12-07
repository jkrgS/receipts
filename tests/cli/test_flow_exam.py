from pathlib import Path

import pytest

from receipts.errors import format_path
from tests.cli.flows import read_lines, start_maya
from tests.examiner.samples import make_citation, make_verdict
from tests.practice import UTIL
from tests.repos import TempRepo
from tests.service.examining import use_examiner

pytestmark = pytest.mark.usefixtures("fixed_today")

CITED = "def add(a: int, b: int) -> int:"
MICRO_TASK = "Add a docstring to add in app/util.py line 1."
TIMED_OUT = (
    "Exam pending: both models failed: claude-sonnet-5-5 (simulated): timed out after 1 s; "
    "claude-haiku-5-5 (simulated): timed out after 1 s"
)
HITS = [
    "app/util.py:1-2 · python.typed_functions",
    "app/util.py:5-6 · python.typed_functions",
    "app/util.py:9-10 · python.typed_functions",
]
VERDICT = [
    "Verdict: pass · level 1 · fake-examiner",
    "Both parameters and the return type are annotated.",
    f"Cited app/util.py:1: {CITED}",
    "Strengths: Full annotations",
    f"Micro-task: {MICRO_TASK}",
]


def test_the_flow_from_a_timed_out_exam_to_a_verdict_and_a_micro_task(
    tmp_path: Path, git_repo_in_cwd: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = start_maya(tmp_path, monkeypatch)
    root = format_path(git_repo_in_cwd.root.resolve())
    util = git_repo_in_cwd.commit({"app/util.py": UTIL}, "Add util")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-key")
    monkeypatch.setenv("RECEIPTS_LLM_FAULT", "timeout")
    monkeypatch.setenv("RECEIPTS_LLM_TIMEOUT", "1")

    first = read_lines(home, "verify")

    assert first[:2] == [
        f"Scanned 1 commit in {root}: 3 new hits.",
        f"Receipt: Typed functions and modules (Python 1) · evidenced · {util[:7]}",
    ]
    assert first[2:6] == [*HITS, TIMED_OUT]
    assert first[6] == "Your receipt counts as evidenced; run receipts exam --pending to try again."
    assert read_lines(home, "status")[-1] == "Pending exams: 1"

    monkeypatch.delenv("RECEIPTS_LLM_FAULT")
    monkeypatch.delenv("RECEIPTS_LLM_TIMEOUT")
    verdict = make_verdict("pass", level=1, citations=[make_citation(1, CITED)])
    use_examiner(monkeypatch, verdict.model_copy(update={"next_micro_task": MICRO_TASK}))

    examined = read_lines(home, "exam", "--pending")

    assert examined[0] == f"Receipt: Typed functions and modules (Python 1) · examined · {util[:7]}"
    assert examined[1:] == [*HITS, *VERDICT]

    status = read_lines(home, "status")
    assert "Proof: claimed 0 · evidenced 0 · examined 1 · defended 0 · rejected 0" in status
    assert not any(line.startswith("Pending exams") for line in status)

    receipt = read_lines(home, "receipt", "1")
    assert receipt[:2] == [
        f"Typed functions and modules (Python 1) · examined · {util[:7]}",
        "Exam: done",
    ]
    assert receipt[2:7] == VERDICT

    assert read_lines(home, "next")[-1] == (
        f"Micro-task from Typed functions and modules: {MICRO_TASK}"
    )
