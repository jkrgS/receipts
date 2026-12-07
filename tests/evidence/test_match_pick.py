from receipts.domain.catalog import Requirement
from receipts.domain.hits import StoredHit
from receipts.evidence.match import pick_evidence
from tests.evidence.stored import make_hit

TYPED3 = Requirement("python.typed_functions", 3)


def picked(reqs: list[Requirement], hits: list[StoredHit], limit: int = 5) -> list[int]:
    return [hit.id for hit in pick_evidence(reqs, hits, limit)]


def test_a_requirement_for_three_hits_shows_three_functions_newest_first() -> None:
    hits = [make_hit(n, line_start=n, minute=n) for n in (1, 2, 3, 4, 5)]

    assert picked([TYPED3], hits) == [5, 4, 3]


def test_it_goes_round_the_requirements_taking_one_hit_each_time() -> None:
    reqs = [Requirement("python.typed_functions", 2), Requirement("python.dataclass", 2)]
    hits = [
        *(make_hit(n, line_start=n, minute=n) for n in (1, 2, 3)),
        *(make_hit(n, "python.dataclass", line_start=n, minute=n) for n in (11, 12, 13)),
    ]

    assert picked(reqs, hits) == [3, 13, 2, 12]


def test_a_requirement_stops_giving_after_its_min_hits() -> None:
    reqs = [Requirement("python.typed_functions"), Requirement("python.dataclass")]
    hits = [
        *(make_hit(n, line_start=n, minute=n) for n in (1, 2, 3)),
        *(make_hit(n, "python.dataclass", line_start=n, minute=n) for n in (11, 12, 13)),
    ]

    assert picked(reqs, hits) == [3, 13]


def test_it_stops_at_the_limit_which_is_five_by_default() -> None:
    reqs = [Requirement("python.typed_functions", 3), Requirement("python.dataclass", 3)]
    hits = [
        *(make_hit(n, line_start=n, minute=n) for n in (1, 2, 3)),
        *(make_hit(n, "python.dataclass", line_start=n, minute=n) for n in (11, 12, 13)),
    ]

    assert picked(reqs, hits) == [3, 13, 2, 12, 1]
    assert picked(reqs, hits, limit=2) == [3, 13]
    assert picked(reqs, hits, limit=0) == []


def test_a_hit_already_taken_for_one_requirement_is_not_taken_again() -> None:
    reqs = [Requirement("python.typed_functions"), Requirement("python.typed_functions", 2)]
    hits = [make_hit(n, line_start=n, minute=n) for n in (1, 2, 3)]

    assert picked(reqs, hits) == [3, 2, 1]


def test_a_requirement_with_no_hits_gives_nothing_and_the_others_carry_on() -> None:
    reqs = [Requirement("python.generator"), Requirement("python.dataclass", 2)]
    hits = [make_hit(n, "python.dataclass", line_start=n, minute=n) for n in (1, 2, 3)]

    assert picked(reqs, hits) == [3, 2]


def test_with_no_hits_there_is_no_evidence() -> None:
    assert pick_evidence([TYPED3], []) == ()
    assert pick_evidence([], [make_hit(1)]) == ()


def test_the_same_code_counts_once_here_too() -> None:
    hits = [make_hit(n, minute=n) for n in (1, 2, 3)]

    assert picked([TYPED3], hits) == [3]


def test_only_hits_of_the_requirements_symbol_are_picked() -> None:
    req = Requirement("notes.level_note", 1, "sql/level-2")
    hits = [
        make_hit(1, "notes.level_note", symbol="sql/level-1", minute=5),
        make_hit(2, "notes.level_note", symbol="sql/level-2", path="n.md", minute=1),
    ]

    assert picked([req], hits) == [2]
