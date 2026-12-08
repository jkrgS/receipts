from collections.abc import Callable, Sequence
from datetime import UTC, datetime

import pytest

from receipts.domain.exams import CitedLine
from receipts.domain.hits import StoredHit
from receipts.examiner.schema import Citation, ExamOutcome, ExamRecord
from receipts.service.exam_records import view_outcome, view_question, view_record
from tests.examiner.samples import make_citation, make_question, make_verdict

type Cite = Callable[[Citation, Sequence[StoredHit]], CitedLine]

FIRST = "a1b2c3d" + "0" * 33
SECOND = "b2c3d4e" + "0" * 33
THIRD = "c3d4e5f" + "0" * 33


def make_commit_hit(sha: str, subject: str, hit_id: int = 1, path: str = "") -> StoredHit:
    """Build a stored hit of the commit `sha`, whose excerpt is the subject."""
    return StoredHit(
        "git.conventional_commit",
        sha,
        datetime(2026, 12, 7, tzinfo=UTC),
        path,
        1,
        1,
        sha,
        subject,
        (1,),
        id=hit_id,
        repo_id=1,
    )


def cite_in_record(citation: Citation, hits: Sequence[StoredHit]) -> CitedLine:
    record = ExamRecord(verdict=make_verdict(citations=[citation]), model="fake-examiner")
    return view_record(record, hits).citations[0]


def cite_in_outcome(citation: Citation, hits: Sequence[StoredHit]) -> CitedLine:
    outcome = ExamOutcome(make_verdict(citations=[citation]), "fake-examiner", None)
    view = view_outcome(outcome, hits).verdict
    assert view is not None
    return view.citations[0]


def cite_in_question(citation: Citation, hits: Sequence[StoredHit]) -> CitedLine:
    return view_question(make_question(citation), None, None, hits).focus


@pytest.fixture(
    params=[cite_in_record, cite_in_outcome, cite_in_question],
    ids=["view_record", "view_outcome", "view_question"],
)
def cite(request: pytest.FixtureRequest) -> Cite:
    """Each view that carries a citation, as a function of the citation and the hits."""
    cite: Cite = request.param
    return cite


HITS = (
    make_commit_hit(FIRST, "feat: add the util module", 1),
    make_commit_hit(SECOND, "fix(api): guard the parser", 2),
)


def test_a_commit_citation_gets_the_sha_of_the_commit_hit_that_holds_its_quote(
    cite: Cite,
) -> None:
    citation = Citation(path="", line=1, quote="guard the parser")

    assert cite(citation, HITS) == CitedLine("", 1, "guard the parser", "b2c3d4e")


def test_the_quote_is_compared_with_every_run_of_whitespace_squashed(cite: Cite) -> None:
    citation = Citation(path="", line=1, quote="fix(api):   guard\tthe parser")

    assert cite(citation, HITS).commit == "b2c3d4e"


def test_the_first_hit_that_holds_the_quote_wins(cite: Cite) -> None:
    twin = make_commit_hit(THIRD, "feat: add the util module again", 3)
    citation = Citation(path="", line=1, quote="add the util module")

    assert cite(citation, (twin, *HITS)).commit == "c3d4e5f"
    assert cite(citation, (*HITS, twin)).commit == "a1b2c3d"


def test_a_commit_citation_no_hit_holds_gets_the_sha_of_the_first_commit_hit(cite: Cite) -> None:
    citation = Citation(path="", line=1, quote="something else entirely")

    assert cite(citation, HITS) == CitedLine("", 1, "something else entirely", "a1b2c3d")


def test_a_hit_with_a_path_is_no_commit_hit(cite: Cite) -> None:
    file_hit = make_commit_hit(SECOND, "fix(api): guard the parser", 1, path="app/util.py")
    citation = Citation(path="", line=1, quote="guard the parser")

    assert cite(citation, (file_hit, HITS[0])).commit == "a1b2c3d"


@pytest.mark.parametrize(
    "hits",
    [
        pytest.param((), id="no-hits"),
        pytest.param(
            (make_commit_hit(FIRST, "feat: add the util module", path="app/util.py"),),
            id="only-hits-with-a-path",
        ),
    ],
)
def test_a_commit_citation_with_no_commit_hit_has_no_sha(
    cite: Cite, hits: tuple[StoredHit, ...]
) -> None:
    citation = Citation(path="", line=1, quote="add the util module")

    assert cite(citation, hits) == CitedLine("", 1, "add the util module", "")


def test_a_citation_with_a_path_keeps_the_commit_empty(cite: Cite) -> None:
    citation = make_citation(1, "feat: add the util module")

    assert cite(citation, HITS) == CitedLine("app/util.py", 1, "feat: add the util module", "")
