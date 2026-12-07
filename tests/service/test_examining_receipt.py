import pytest

from receipts.domain.exams import VerdictOutcome
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus
from receipts.service.exam_records import read_record
from receipts.service.examining import build_context, examine_receipt
from receipts.service.planning import refresh_path
from receipts.service.session import Session
from tests.examiner.samples import Outcome, make_verdict
from tests.repos import TempRepo
from tests.service.examining import OFFLINE, PYTHON_1, issue_python_1, use_examiner


@pytest.fixture
def issued(session: Session, stored_maya: Profile, git_repo: TempRepo) -> tuple[Session, Profile]:
    """A session whose profile has python:1 evidenced with its exam pending (no key was set)."""
    issue_python_1(session, stored_maya, git_repo)
    return session, stored_maya


def examine_python_1(session: Session, profile: Profile) -> tuple[Proof, ExamStatus, str | None]:
    step = next(s for s in refresh_path(session, profile).path.steps if s.key == PYTHON_1)
    receipt = session.store.receipts.list_for(profile.id)[PYTHON_1]
    assert receipt.id is not None
    result = examine_receipt(session, step, receipt, session.store.receipts.list_hits(receipt.id))
    assert session.store.receipts.list_for(profile.id)[PYTHON_1] == result.receipt
    return result.receipt.proof, result.receipt.exam_status, result.receipt.exam_note


@pytest.mark.parametrize(
    ("outcome", "proof", "exam_status", "note"),
    [
        ("pass", Proof.EXAMINED, ExamStatus.DONE, None),
        ("needs_work", Proof.EVIDENCED, ExamStatus.DONE, None),
        (
            "not_evidence",
            Proof.REJECTED,
            ExamStatus.DONE,
            "Both parameters and the return type are annotated.",
        ),
        (None, Proof.EVIDENCED, ExamStatus.PENDING, OFFLINE),
    ],
    ids=["pass", "needs_work", "not_evidence", "failure"],
)
def test_each_row_of_the_mapping_sets_the_proof_status_and_note_and_keeps_the_links(
    issued: tuple[Session, Profile],
    monkeypatch: pytest.MonkeyPatch,
    outcome: Outcome | None,
    proof: Proof,
    exam_status: ExamStatus,
    note: str | None,
) -> None:
    session, profile = issued
    before = session.store.receipts.list_for(profile.id)[PYTHON_1]
    assert before.id is not None
    linked = session.store.receipts.list_hits(before.id)
    if outcome is not None:
        use_examiner(monkeypatch, make_verdict(outcome))

    assert examine_python_1(session, profile) == (proof, exam_status, note)

    after = session.store.receipts.list_for(profile.id)[PYTHON_1]
    assert after.id is not None
    assert session.store.receipts.list_hits(after.id) == linked


def test_a_verdict_is_kept_with_the_model(
    issued: tuple[Session, Profile], monkeypatch: pytest.MonkeyPatch
) -> None:
    session, profile = issued
    use_examiner(monkeypatch, make_verdict("needs_work"), name="fake-examiner")

    examine_python_1(session, profile)

    record = read_record(session.store.receipts.list_for(profile.id)[PYTHON_1])
    assert record is not None
    assert (record.model, record.verdict.outcome) == ("fake-examiner", "needs_work")


def test_the_result_holds_the_view_of_the_verdict_and_the_hits_examined(
    issued: tuple[Session, Profile], monkeypatch: pytest.MonkeyPatch
) -> None:
    session, profile = issued
    use_examiner(monkeypatch, make_verdict("pass"))
    step = next(s for s in refresh_path(session, profile).path.steps if s.key == PYTHON_1)
    receipt = session.store.receipts.list_for(profile.id)[PYTHON_1]
    assert receipt.id is not None
    hits = session.store.receipts.list_hits(receipt.id)

    result = examine_receipt(session, step, receipt, hits)

    assert result.hits == tuple(hits)
    assert result.exam.failure is None
    assert result.exam.verdict is not None
    assert (result.exam.verdict.outcome, result.exam.verdict.model) == (
        VerdictOutcome.PASS,
        "fake-examiner",
    )


def test_a_failed_exam_stays_pending_with_its_failure_as_the_note(
    issued: tuple[Session, Profile],
) -> None:
    session, profile = issued

    assert examine_python_1(session, profile) == (Proof.EVIDENCED, ExamStatus.PENDING, OFFLINE)


def test_a_failed_exam_keeps_the_verdict_an_earlier_exam_gave(
    issued: tuple[Session, Profile], monkeypatch: pytest.MonkeyPatch
) -> None:
    session, profile = issued
    use_examiner(monkeypatch, make_verdict("needs_work"))
    examine_python_1(session, profile)
    kept = session.store.receipts.list_for(profile.id)[PYTHON_1].verdict_json
    monkeypatch.delenv("ANTHROPIC_API_KEY")

    assert examine_python_1(session, profile) == (Proof.EVIDENCED, ExamStatus.PENDING, OFFLINE)
    assert session.store.receipts.list_for(profile.id)[PYTHON_1].verdict_json == kept


def test_a_later_verdict_clears_the_failure_note(
    issued: tuple[Session, Profile], monkeypatch: pytest.MonkeyPatch
) -> None:
    session, profile = issued
    examine_python_1(session, profile)
    use_examiner(monkeypatch, make_verdict("needs_work"))

    assert examine_python_1(session, profile) == (Proof.EVIDENCED, ExamStatus.DONE, None)


def test_the_context_names_the_skill_and_shows_the_hits_newest_first_with_added_lines(
    issued: tuple[Session, Profile],
) -> None:
    session, profile = issued
    step = next(s for s in refresh_path(session, profile).path.steps if s.key == PYTHON_1)
    receipt = session.store.receipts.list_for(profile.id)[PYTHON_1]
    assert receipt.id is not None
    hits = session.store.receipts.list_hits(receipt.id)

    context = build_context(session, step, hits)

    assert (context.skill, context.level, context.title) == (
        "Python",
        1,
        "Typed functions and modules",
    )
    assert context.rubric == step.template.rubric
    assert [excerpt.line_start for excerpt in context.evidence] == [9, 5, 1]
    first = context.evidence[2]
    assert (first.path, first.commit) == ("app/util.py", (receipt.commit_sha or "")[:7])
    assert first.lines == ("def add(a: int, b: int) -> int:", "    return a + b")
    assert first.added == frozenset({1, 2})
