from pathlib import Path

import pytest

from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus
from receipts.service.demo import load_demo_script, run_demo
from receipts.settings import Settings
from receipts.store.store import Store
from tests.service.demos import Recorder


def read_proofs(folder: Path) -> dict[str, tuple[Proof, ExamStatus]]:
    """Return the proof and exam status of each receipt in the demo's own database, by step key."""
    with Store.open(Settings.from_env({"RECEIPTS_HOME": str(folder / "home")}).db_path) as store:
        profile = store.profiles.get("maya")
        assert profile is not None
        receipts = store.receipts.list_for(profile.id)
        return {key: (receipt.proof, receipt.exam_status) for key, receipt in receipts.items()}


def test_the_whole_demo_runs_with_no_llm_in_a_sandbox_and_leaves_the_learners_data_alone(
    tmp_path: Path, home: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    learner = tmp_path / "learner"
    monkeypatch.setenv("RECEIPTS_HOME", str(learner))
    # No command survives this setting, so a leak into the children would stop step 1.
    monkeypatch.setenv("RECEIPTS_LLM_TIMEOUT", "soon")
    recorder = Recorder()

    def show(line: str) -> None:
        """Record the line, and print it as the CLI does, in step with the children's output."""
        recorder.show(line)
        print(line, flush=True)

    folder = run_demo(
        load_demo_script(), tmp_path / "demo", no_llm=True, show=show, wait=recorder.wait
    )

    out = capfd.readouterr().out
    assert folder == tmp_path / "demo"
    # With the exam off, no receipt waits for one.
    assert sorted((key.split(":")[0], state) for key, state in read_proofs(folder).items()) == [
        ("automation-testing", (Proof.EVIDENCED, ExamStatus.NONE)),
        ("fastapi", (Proof.EVIDENCED, ExamStatus.NONE)),
        ("python", (Proof.EVIDENCED, ExamStatus.NONE)),
    ]
    assert not learner.exists()
    assert list(home.iterdir()) == []
    assert recorder.events.count("<wait>") == len(load_demo_script()) - 2
    assert recorder.events[0] == (
        "# Maya, a TypeScript developer, starts a profile aiming at Python backend work."
    )
    assert "$ receipts gap --add Kubernetes --remove 'GitHub Actions'" in recorder.events
    assert "$ git commit -m 'Add typed utilities'" in recorder.events
    assert "$ RECEIPTS_LLM_FAULT=timeout RECEIPTS_LLM_TIMEOUT=3 receipts verify" in recorder.events
    assert "$ receipts exam --pending" not in recorder.events
    for title in (
        "Typed functions and modules (Python 1)",
        "First endpoints (FastAPI 1)",
        "Your first pytest tests (Automation Testing 1)",
    ):
        assert f"Receipt: {title} · evidenced · " in out
    assert "Proof: claimed 0 · evidenced 3 · examined 0 · defended 0 · rejected 0" in out
    assert "# Proof portfolio: maya" in out
    assert "Revision 2: goal changed to AI engineer (Python)" in out
    assert "10 added · 11 removed · 6 kept · 2 carried over" in out
    assert "Path for maya → AI engineer (Python) · revision 2" in out
