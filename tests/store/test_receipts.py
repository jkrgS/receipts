import dataclasses
from datetime import UTC, datetime
from pathlib import Path

import pytest

from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus
from receipts.store import receipts as receipts_module
from receipts.store.store import Store
from tests.store.records import KEY, link_maya, make_receipt
from tests.store.rows import read_rows

SHA = "a" * 40


def test_list_for_of_a_profile_with_no_receipts_is_empty(store: Store) -> None:
    maya = store.profiles.create("maya", 5, 20, None)

    assert store.receipts.list_for(maya.id) == {}


def test_save_inserts_a_new_receipt_and_returns_it_as_stored(store: Store, home: Path) -> None:
    maya, repo = link_maya(store, home)
    receipt = dataclasses.replace(
        make_receipt(
            maya.id,
            repo_id=repo.id,
            commit_sha=SHA,
            exam_status=ExamStatus.PENDING,
            exam_note="Waiting.",
            skipped_reason="At work.",
        ),
        verdict_json='{"outcome": "pass"}',
        defense_json='{"mark": "solid"}',
    )

    saved = store.receipts.save(receipt)

    assert saved.id is not None
    assert saved.created_at is not None
    assert saved.updated_at is not None
    assert dataclasses.replace(saved, id=None, created_at=None, updated_at=None) == receipt
    assert store.receipts.list_for(maya.id) == {KEY: saved}


def test_save_ignores_the_receipts_own_id_and_times(
    store: Store, monkeypatch: pytest.MonkeyPatch
) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    stamp = datetime(2001, 1, 1, tzinfo=UTC)
    stamped = dataclasses.replace(make_receipt(maya.id), id=999, created_at=stamp, updated_at=stamp)
    monkeypatch.setattr(receipts_module, "now", lambda: "2026-12-07T09:30:00+00:00")

    saved = store.receipts.save(stamped)

    assert saved.id != 999
    assert saved.created_at == datetime(2026, 12, 7, 9, 30, tzinfo=UTC)
    assert saved.updated_at == datetime(2026, 12, 7, 9, 30, tzinfo=UTC)


def test_save_stores_times_as_iso_text_from_now(
    store: Store, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    monkeypatch.setattr(receipts_module, "now", lambda: "2026-12-07T09:30:00+00:00")

    saved = store.receipts.save(make_receipt(maya.id))

    assert saved.created_at == datetime(2026, 12, 7, 9, 30, tzinfo=UTC)
    assert read_rows(tmp_path, "SELECT created_at, updated_at FROM receipts") == [
        ("2026-12-07T09:30:00+00:00", "2026-12-07T09:30:00+00:00")
    ]


def test_saving_a_step_again_updates_its_row_and_keeps_its_id_and_created_at(
    store: Store, home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    maya, repo = link_maya(store, home)
    monkeypatch.setattr(receipts_module, "now", lambda: "2026-12-07T09:00:00+00:00")
    first = store.receipts.save(make_receipt(maya.id))
    monkeypatch.setattr(receipts_module, "now", lambda: "2026-12-08T10:00:00+00:00")
    changed = dataclasses.replace(
        make_receipt(
            maya.id,
            proof=Proof.EXAMINED,
            repo_id=repo.id,
            commit_sha=SHA,
            exam_status=ExamStatus.DONE,
            exam_note="Looks right.",
            skipped_reason="At work.",
        ),
        skill_id=8,
        level=2,
        verdict_json="{}",
        defense_json="{}",
    )

    second = store.receipts.save(changed)

    assert second.id == first.id
    assert second.created_at == first.created_at
    assert second.updated_at == datetime(2026, 12, 8, 10, tzinfo=UTC)
    assert dataclasses.replace(second, id=None, created_at=None, updated_at=None) == changed
    assert len(store.receipts.list_for(maya.id)) == 1


def test_an_update_clears_what_the_new_receipt_leaves_empty(store: Store, home: Path) -> None:
    maya, repo = link_maya(store, home)
    store.receipts.save(
        make_receipt(maya.id, repo_id=repo.id, commit_sha=SHA, exam_note="Old.", skipped_reason="x")
    )

    saved = store.receipts.save(make_receipt(maya.id, proof=Proof.CLAIMED))

    assert (saved.repo_id, saved.commit_sha, saved.exam_note, saved.skipped_reason) == (
        None,
        None,
        None,
        None,
    )


def test_list_for_keys_a_profiles_receipts_by_step_and_skips_other_profiles(
    store: Store,
) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    sam = store.profiles.create("sam", 1, 30, None)
    first = store.receipts.save(make_receipt(maya.id, "a:1:x"))
    second = store.receipts.save(make_receipt(maya.id, "b:1:y"))
    theirs = store.receipts.save(make_receipt(sam.id, "a:1:x", proof=Proof.CLAIMED))

    assert store.receipts.list_for(maya.id) == {"a:1:x": first, "b:1:y": second}
    assert store.receipts.list_for(sam.id) == {"a:1:x": theirs}
