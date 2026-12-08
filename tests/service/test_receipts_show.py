from dataclasses import replace
from pathlib import Path

import pytest

from receipts.domain.hits import build_permalink
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.errors import ReceiptsError
from receipts.examiner.schema import ExamRecord
from receipts.service.exam_records import view_record
from receipts.service.receipts import NoReceiptError, ReceiptDetail, show_receipt
from receipts.service.session import Session
from tests.examiner.samples import make_verdict
from tests.hits import make_hit
from tests.service.receipts import KEY, save_proof

GITHUB = "https://github.com/maya/practice.git"


def test_a_step_with_no_receipt_raises_no_receipt_error(
    session: Session, stored_maya: Profile
) -> None:
    with pytest.raises(NoReceiptError) as raised:
        show_receipt(session, stored_maya, "4")

    assert isinstance(raised.value, ReceiptsError)
    assert raised.value.message == "Your first pytest tests has no receipt yet."
    assert raised.value.hint == "Commit the code, then run receipts verify."


def test_a_step_that_is_not_in_the_path_raises(session: Session, stored_maya: Profile) -> None:
    with pytest.raises(ReceiptsError, match=r"Step 40 is not in the path\."):
        show_receipt(session, stored_maya, "40")


def test_a_receipt_with_no_hits_shows_none(session: Session, stored_maya: Profile) -> None:
    saved = save_proof(session, stored_maya, Proof.CLAIMED)

    detail = show_receipt(session, stored_maya, KEY)

    assert isinstance(detail, ReceiptDetail)
    assert detail.receipt == saved
    assert detail.step.key == KEY
    assert (detail.hits, detail.permalinks) == ((), ())
    assert detail.view.revision == 1


def test_each_hit_gets_the_permalink_of_its_repositorys_remote(
    session: Session, stored_maya: Profile, home: Path
) -> None:
    store = session.store
    github = store.repos.link(stored_maya.id, home / "github", None, GITHUB)
    other = store.repos.link(stored_maya.id, home / "other", None, "https://example.com/a/b.git")
    bare = store.repos.link(stored_maya.id, home / "bare", None, None)
    for repo, commit in ((github, 1), (other, 2), (bare, 3)):
        store.hits.save(repo.id, [make_hit(commit=commit)])
    ids = [hit.id for hit in store.hits.list_for(stored_maya.id, ["python.typed_functions"])]
    save_proof(session, stored_maya, Proof.EVIDENCED, hit_ids=tuple(ids))

    detail = show_receipt(session, stored_maya, KEY)

    assert [hit.id for hit in detail.hits] == ids
    assert detail.permalinks == (build_permalink(GITHUB, detail.hits[0]), None, None)
    assert detail.permalinks[0] is not None
    assert detail.permalinks[0].startswith("https://github.com/maya/practice/blob/")


def test_a_receipt_with_a_verdict_shows_its_view(session: Session, stored_maya: Profile) -> None:
    record = ExamRecord(verdict=make_verdict("needs_work"), model="fake-examiner")
    saved = save_proof(session, stored_maya, Proof.EVIDENCED)
    session.store.receipts.save(replace(saved, verdict_json=record.model_dump_json()), None)

    detail = show_receipt(session, stored_maya, KEY)

    assert detail.verdict == view_record(record, detail.hits)


def test_a_receipt_with_no_verdict_shows_none(session: Session, stored_maya: Profile) -> None:
    save_proof(session, stored_maya, Proof.EVIDENCED)

    assert show_receipt(session, stored_maya, KEY).verdict is None


def test_a_rejected_receipt_can_be_shown(session: Session, stored_maya: Profile) -> None:
    save_proof(session, stored_maya, Proof.REJECTED, note="Trivial.")

    assert show_receipt(session, stored_maya, KEY).receipt.exam_note == "Trivial."


def test_showing_without_a_goal_raises(session: Session, blank_maya: Profile) -> None:
    with pytest.raises(ReceiptsError, match=r"maya has no goal yet\."):
        show_receipt(session, blank_maya, "1")
