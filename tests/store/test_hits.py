import dataclasses
from pathlib import Path

from receipts.domain.hits import StoredHit
from receipts.store.store import Store
from tests.hits import make_hit
from tests.store.records import link_maya
from tests.store.rows import read_rows


def test_save_returns_the_rows_it_added(store: Store, home: Path) -> None:
    _, repo = link_maya(store, home)

    added = store.hits.save(repo.id, [make_hit(commit=1), make_hit(commit=2)])

    assert added == 2


def test_a_hit_reads_back_as_it_was_saved(store: Store, home: Path) -> None:
    maya, repo = link_maya(store, home)
    hit = make_hit(minute=7)

    store.hits.save(repo.id, [hit])

    [stored] = store.hits.list_for(maya.id, ["python.typed_functions"])
    assert stored == StoredHit(**dataclasses.asdict(hit), id=stored.id, repo_id=repo.id)
    assert stored.committed_at == hit.committed_at
    assert stored.committed_at.tzinfo is not None


def test_added_lines_and_committed_at_are_stored_as_text(
    store: Store, home: Path, tmp_path: Path
) -> None:
    _, repo = link_maya(store, home)

    store.hits.save(repo.id, [make_hit(minute=7)])

    assert read_rows(tmp_path, "SELECT committed_at, added_lines FROM hits") == [
        ("2026-12-07T09:07:00+00:00", "[1, 2]")
    ]


def test_saving_the_same_hit_again_adds_nothing(store: Store, home: Path) -> None:
    maya, repo = link_maya(store, home)
    store.hits.save(repo.id, [make_hit()])

    again = store.hits.save(repo.id, [make_hit()])

    assert again == 0
    assert len(store.hits.list_for(maya.id, ["python.typed_functions"])) == 1


def test_a_hit_that_differs_in_its_key_is_added(store: Store, home: Path) -> None:
    maya, repo = link_maya(store, home)
    store.hits.save(repo.id, [make_hit()])
    variants = [
        make_hit("python.dataclass"),
        make_hit(commit=2),
        make_hit(path="app/other.py"),
        make_hit(line_start=9),
    ]

    assert store.hits.save(repo.id, variants) == 4
    assert len(store.hits.list_for(maya.id, ["python.typed_functions", "python.dataclass"])) == 5


def test_a_batch_counts_only_its_new_rows(store: Store, home: Path) -> None:
    _, repo = link_maya(store, home)
    store.hits.save(repo.id, [make_hit(commit=1)])

    assert store.hits.save(repo.id, [make_hit(commit=1), make_hit(commit=2)]) == 1


def test_save_of_no_hits_adds_nothing(store: Store, home: Path) -> None:
    _, repo = link_maya(store, home)

    assert store.hits.save(repo.id, []) == 0
    assert store.hits.save(repo.id, iter([])) == 0


def test_the_same_hit_in_two_repositories_is_kept_in_both(store: Store, home: Path) -> None:
    maya, first = link_maya(store, home)
    second = store.repos.link(maya.id, home / "second", None, None)

    assert store.hits.save(first.id, [make_hit()]) == 1
    assert store.hits.save(second.id, [make_hit()]) == 1


def test_list_for_reads_every_repository_of_the_profile_by_id(store: Store, home: Path) -> None:
    maya, first = link_maya(store, home)
    second = store.repos.link(maya.id, home / "second", None, None)
    store.hits.save(second.id, [make_hit(commit=1)])
    store.hits.save(first.id, [make_hit(commit=2), make_hit(commit=3)])

    hits = store.hits.list_for(maya.id, ["python.typed_functions"])

    assert [hit.repo_id for hit in hits] == [second.id, first.id, first.id]
    assert [hit.id for hit in hits] == sorted(hit.id for hit in hits)


def test_list_for_keeps_only_the_detectors_asked_for(store: Store, home: Path) -> None:
    maya, repo = link_maya(store, home)
    store.hits.save(
        repo.id, [make_hit("python.dataclass"), make_hit("fastapi.app"), make_hit("sql.index")]
    )

    hits = store.hits.list_for(maya.id, {"fastapi.app", "sql.index", "unknown.detector"})

    assert [hit.detector for hit in hits] == ["fastapi.app", "sql.index"]


def test_list_for_of_no_detectors_is_empty(store: Store, home: Path) -> None:
    maya, repo = link_maya(store, home)
    store.hits.save(repo.id, [make_hit()])

    assert store.hits.list_for(maya.id, []) == []


def test_list_for_leaves_out_other_profiles_hits(store: Store, home: Path) -> None:
    maya, mine = link_maya(store, home)
    sam, theirs = link_maya(store, home, "sam")
    store.hits.save(mine.id, [make_hit(commit=1)])
    store.hits.save(theirs.id, [make_hit(commit=2)])

    assert [hit.commit_sha for hit in store.hits.list_for(sam.id, ["python.typed_functions"])] == [
        f"{2:040x}"
    ]
    assert len(store.hits.list_for(maya.id, ["python.typed_functions"])) == 1
