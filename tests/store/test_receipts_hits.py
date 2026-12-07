import sqlite3
from pathlib import Path

import pytest

from receipts.domain.progress import Proof
from receipts.store.store import Store
from tests.hits import make_hit
from tests.store.records import KEY, link_maya, make_receipt, seed_hits


def test_a_new_receipt_without_hit_ids_has_no_links(store: Store, home: Path) -> None:
    maya, repo = link_maya(store, home)
    seed_hits(store, maya.id, repo.id, 2)

    saved = store.receipts.save(make_receipt(maya.id))

    assert saved.id is not None
    assert store.receipts.list_hits(saved.id) == []


def test_hit_ids_become_exactly_the_receipts_links(store: Store, home: Path) -> None:
    maya, repo = link_maya(store, home)
    ids = seed_hits(store, maya.id, repo.id, 3)
    saved = store.receipts.save(make_receipt(maya.id), ids[:2])
    assert saved.id is not None

    assert [hit.id for hit in store.receipts.list_hits(saved.id)] == ids[:2]

    store.receipts.save(make_receipt(maya.id), [ids[2], ids[0]])

    assert [hit.id for hit in store.receipts.list_hits(saved.id)] == [ids[0], ids[2]]


def test_saving_with_no_hit_ids_removes_the_links_an_earlier_receipt_had(
    store: Store, home: Path
) -> None:
    maya, repo = link_maya(store, home)
    ids = seed_hits(store, maya.id, repo.id, 2)
    saved = store.receipts.save(make_receipt(maya.id), ids)
    assert saved.id is not None

    store.receipts.save(make_receipt(maya.id, proof=Proof.CLAIMED), ())

    assert store.receipts.list_hits(saved.id) == []


def test_saving_with_hit_ids_of_none_keeps_the_links_the_row_has(store: Store, home: Path) -> None:
    maya, repo = link_maya(store, home)
    ids = seed_hits(store, maya.id, repo.id, 2)
    saved = store.receipts.save(make_receipt(maya.id), ids)
    assert saved.id is not None

    store.receipts.save(make_receipt(maya.id, proof=Proof.REJECTED), None)

    assert [hit.id for hit in store.receipts.list_hits(saved.id)] == ids


def test_list_hits_reads_the_linked_hits_by_id(store: Store, home: Path) -> None:
    maya, repo = link_maya(store, home)
    ids = seed_hits(store, maya.id, repo.id, 3)
    saved = store.receipts.save(make_receipt(maya.id), [ids[2], ids[0]])
    other = store.receipts.save(make_receipt(maya.id, "b:1:y"), [ids[1]])
    assert saved.id is not None
    assert other.id is not None

    hits = store.receipts.list_hits(saved.id)

    assert [hit.id for hit in hits] == [ids[0], ids[2]]
    assert hits[0].excerpt == make_hit().excerpt
    assert hits[0].added == (1, 2)
    assert [hit.id for hit in store.receipts.list_hits(other.id)] == [ids[1]]


def test_a_failed_save_leaves_the_receipt_and_its_links_as_they_were(
    store: Store, home: Path
) -> None:
    maya, repo = link_maya(store, home)
    ids = seed_hits(store, maya.id, repo.id, 1)
    saved = store.receipts.save(make_receipt(maya.id), ids)
    assert saved.id is not None

    with pytest.raises(sqlite3.IntegrityError):
        store.receipts.save(make_receipt(maya.id, proof=Proof.CLAIMED), [ids[0], 12345])

    assert store.receipts.list_for(maya.id) == {KEY: saved}
    assert [hit.id for hit in store.receipts.list_hits(saved.id)] == ids
