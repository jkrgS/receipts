from datetime import datetime, timedelta
from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus
from receipts.errors import ReceiptsError
from receipts.service.examining import examine_step
from receipts.service.receipts import NoReceiptError, RejectedStepError
from receipts.service.session import Session
from tests.examiner.limits import paused_text, write_ledger
from tests.examiner.samples import make_verdict
from tests.hits import make_hit
from tests.practice import MATH
from tests.repos import TempRepo
from tests.service.examining import PYTHON_1, issue_python_1, use_examiner
from tests.service.receipts import KEY, save_proof
from tests.service.repos import link_practice, verify_repo

PYTEST_STEP = "Your first pytest tests"


def test_a_step_with_no_receipt_raises_no_receipt_error(
    session: Session, stored_maya: Profile
) -> None:
    with pytest.raises(NoReceiptError, match=PYTEST_STEP):
        examine_step(session, stored_maya, "4")


@pytest.mark.parametrize("skipped_reason", [None, "I know it."])
def test_a_rejected_step_raises_rejected_step_error_skipped_or_not(
    session: Session, stored_maya: Profile, skipped_reason: str | None
) -> None:
    save_proof(session, stored_maya, Proof.REJECTED, skipped_reason=skipped_reason)

    with pytest.raises(RejectedStepError) as raised:
        examine_step(session, stored_maya, KEY)

    assert raised.value.message == f"{PYTEST_STEP} was rejected."


@pytest.mark.parametrize("proof", [Proof.EXAMINED, Proof.DEFENDED])
def test_an_examined_or_defended_step_is_already_examined(
    session: Session, stored_maya: Profile, proof: Proof
) -> None:
    save_proof(session, stored_maya, proof)

    with pytest.raises(ReceiptsError) as raised:
        examine_step(session, stored_maya, KEY)

    assert (raised.value.message, raised.value.hint) == (f"{PYTEST_STEP} is already {proof}.", None)


@pytest.mark.parametrize("skipped_reason", [None, "I know it."])
def test_a_claim_has_no_evidence_to_examine(
    session: Session, stored_maya: Profile, skipped_reason: str | None
) -> None:
    save_proof(session, stored_maya, Proof.CLAIMED, skipped_reason=skipped_reason)

    with pytest.raises(ReceiptsError) as raised:
        examine_step(session, stored_maya, KEY)

    assert (raised.value.message, raised.value.hint) == (
        f"{PYTEST_STEP} has no evidence to examine.",
        "Commit the code, then run receipts verify.",
    )


def test_a_step_that_is_not_on_the_path_raises(session: Session, stored_maya: Profile) -> None:
    with pytest.raises(ReceiptsError, match=r"Step 40 is not in the path\."):
        examine_step(session, stored_maya, "40")


def test_examining_a_step_returns_the_path_and_the_result(
    session: Session, stored_maya: Profile, git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    issue_python_1(session, stored_maya, git_repo)
    use_examiner(monkeypatch, make_verdict("pass"))

    view, result = examine_step(session, stored_maya, "1")

    assert (view.revision, result.step.key) == (1, PYTHON_1)
    assert result.receipt.proof is Proof.EXAMINED


def test_newer_code_that_meets_the_proof_is_linked_before_the_exam(
    session: Session, stored_maya: Profile, git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = issue_python_1(session, stored_maya, git_repo)
    second = git_repo.commit({"app/math.py": MATH}, "Add math")
    verify_repo(session, stored_maya, git_repo)
    use_examiner(monkeypatch, make_verdict("pass"))

    _, result = examine_step(session, stored_maya, PYTHON_1)

    assert first.commit_sha != second
    assert result.receipt.commit_sha == second
    assert {hit.path for hit in result.hits} == {"app/math.py"}
    assert result.receipt.id is not None
    assert session.store.receipts.list_hits(result.receipt.id) == list(result.hits)


def test_newer_code_in_another_linked_repository_moves_the_receipt_to_it(
    session: Session,
    stored_maya: Profile,
    git_repo: TempRepo,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = issue_python_1(session, stored_maya, git_repo)
    other = TempRepo(tmp_path / "other")
    other.root.mkdir()
    other.git("init", "--initial-branch", "main")
    link = link_practice(session, stored_maya, other)
    second = other.commit({"app/math.py": MATH}, "Add math")
    verify_repo(session, stored_maya, other)
    use_examiner(monkeypatch, make_verdict("pass"))

    _, result = examine_step(session, stored_maya, PYTHON_1)

    assert first.repo_id != link.id
    saved = session.store.receipts.list_for(stored_maya.id)[PYTHON_1]
    assert result.receipt == saved
    assert (saved.repo_id, saved.commit_sha) == (link.id, second)


def test_the_same_evidence_keeps_the_receipts_commit(
    session: Session, stored_maya: Profile, git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = issue_python_1(session, stored_maya, git_repo)
    use_examiner(monkeypatch, make_verdict("pass"))

    _, result = examine_step(session, stored_maya, PYTHON_1)

    assert result.receipt.commit_sha == first.commit_sha
    assert {hit.path for hit in result.hits} == {"app/util.py"}


def test_evidence_that_no_longer_meets_the_proof_falls_back_to_the_linked_hits(
    session: Session, stored_maya: Profile, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = session.store.repos.link(stored_maya.id, session.settings.home / "r", None, None)
    session.store.hits.save(repo.id, [make_hit()])
    [hit] = session.store.hits.list_for(stored_maya.id, ["python.typed_functions"])
    save_proof(session, stored_maya, Proof.EVIDENCED, hit_ids=(hit.id,), key=PYTHON_1)
    use_examiner(monkeypatch, make_verdict("pass"))

    _, result = examine_step(session, stored_maya, PYTHON_1)

    assert result.hits == (hit,)


def test_a_pause_leaves_the_receipt_evidenced_with_the_paused_text_as_its_note(
    session: Session, stored_maya: Profile, git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    issue_python_1(session, stored_maya, git_repo)
    script = use_examiner(monkeypatch, make_verdict("pass"))
    until = datetime.now().astimezone() + timedelta(minutes=3)
    write_ledger(session.settings.home, failures=3, paused_until=until)

    _, result = examine_step(session, stored_maya, PYTHON_1)

    receipt = session.store.receipts.list_for(stored_maya.id)[PYTHON_1]
    assert result.receipt == receipt
    assert (receipt.proof, receipt.exam_status) == (Proof.EVIDENCED, ExamStatus.PENDING)
    assert receipt.exam_note == paused_text(until)
    assert (result.exam is not None and result.exam.failure, script.calls) == (
        paused_text(until),
        0,
    )
