import pytest

from receipts.domain.catalog import Requirement
from receipts.domain.hits import StoredHit
from receipts.evidence.match import requirements_met
from tests.evidence.stored import ids, make_hit

TYPED = Requirement("python.typed_functions", 3)
ONE = Requirement("python.typed_functions")


def test_a_requirement_is_met_by_enough_hits_of_its_detector() -> None:
    hits = [make_hit(n, line_start=n) for n in (1, 2, 3)]

    assert ids(requirements_met([TYPED], hits)) == [1, 2, 3]


def test_a_requirement_with_too_few_hits_is_not_met() -> None:
    hits = [make_hit(n, line_start=n) for n in (1, 2)]

    assert requirements_met([TYPED], hits) is None
    assert requirements_met([ONE], []) is None


def test_with_no_requirements_nothing_is_needed() -> None:
    assert requirements_met([], [make_hit(1)]) == ()


def test_hits_of_another_detector_do_not_count() -> None:
    hits = [make_hit(n, "python.dataclass", line_start=n) for n in (1, 2, 3)]

    assert requirements_met([TYPED], hits) is None


def test_one_short_requirement_fails_the_whole_step() -> None:
    hits = [make_hit(1), make_hit(2, "python.dataclass")]
    reqs = [ONE, Requirement("python.dataclass"), Requirement("python.generator")]

    assert requirements_met(reqs, hits) is None


def test_a_requirement_with_a_symbol_only_counts_hits_of_that_symbol() -> None:
    req = Requirement("notes.level_note", 1, "python/level-1")
    other = make_hit(
        1, "notes.level_note", symbol="python/level-2", path="learning/python/level-2.md"
    )
    right = make_hit(
        2, "notes.level_note", symbol="python/level-1", path="learning/python/level-1.md"
    )

    assert requirements_met([req], [other]) is None
    assert ids(requirements_met([req], [other, right])) == [2]


def test_a_requirement_with_no_symbol_counts_every_symbol() -> None:
    hits = [make_hit(1, symbol="a", line_start=1), make_hit(2, symbol="b", line_start=5)]

    assert ids(requirements_met([Requirement("python.typed_functions", 2)], hits)) == [1, 2]


def test_the_same_code_edited_in_several_commits_counts_once() -> None:
    hits = [make_hit(n, minute=n) for n in (1, 2, 3)]

    assert requirements_met([Requirement("python.typed_functions", 2)], hits) is None
    assert ids(requirements_met([ONE], hits)) == [3]


@pytest.mark.parametrize(
    "second",
    [
        pytest.param(make_hit(2, minute=1, line_start=9), id="code-that-moved"),
        pytest.param(make_hit(2, minute=1, path="b.py"), id="another-file"),
        pytest.param(make_hit(2, minute=1, repo_id=2), id="another-repository"),
        pytest.param(make_hit(2, minute=1, symbol="g"), id="another-symbol"),
    ],
)
def test_code_that_differs_in_place_counts_again(second: StoredHit) -> None:
    hits = [make_hit(1), second]

    assert ids(requirements_met([Requirement("python.typed_functions", 2)], hits)) == [1, 2]


def test_each_commit_hit_counts_once_because_its_symbol_is_its_sha() -> None:
    hits = [
        make_hit(n, "git.conventional_commit", symbol=f"{n:040x}", path="", line_start=0)
        for n in (1, 2, 3)
    ]

    assert ids(requirements_met([Requirement("git.conventional_commit", 3)], hits)) == [1, 2, 3]


def test_the_most_recent_hits_are_chosen_and_come_back_in_id_order() -> None:
    hits = [make_hit(n, line_start=n, minute=m) for n, m in ((1, 4), (2, 1), (3, 3), (4, 2))]

    assert ids(requirements_met([Requirement("python.typed_functions", 2)], hits)) == [1, 3]


def test_two_commits_in_the_same_second_order_by_id() -> None:
    older, newer = make_hit(5, minute=0), make_hit(9, minute=0)

    assert ids(requirements_met([ONE], [newer, older])) == [9]
    assert ids(requirements_met([ONE], [older, newer])) == [9]


def test_a_later_commit_beats_a_higher_id() -> None:
    stored_late = make_hit(9, minute=0)
    committed_late = make_hit(2, minute=5)

    assert ids(requirements_met([ONE], [stored_late, committed_late])) == [2]


def test_the_result_is_the_union_of_each_requirements_hits_in_id_order() -> None:
    hits = [
        make_hit(7, "python.dataclass"),
        make_hit(3, line_start=3),
        make_hit(5, "python.generator"),
    ]
    reqs = [Requirement("python.generator"), Requirement("python.dataclass"), ONE]

    assert ids(requirements_met(reqs, hits)) == [3, 5, 7]


def test_a_hit_that_meets_two_requirements_is_listed_once() -> None:
    hits = [make_hit(n, line_start=n, minute=n) for n in (1, 2, 3)]

    assert ids(requirements_met([ONE, Requirement("python.typed_functions", 2)], hits)) == [2, 3]
