from datetime import UTC, datetime

import pytest

from receipts.domain.hits import Hit
from receipts.evidence.detectors import CommitDetector, commit_detector, run_commit
from receipts.evidence.git import Commit

SHA = "a" * 40
WHEN = datetime(2026, 12, 7, 9, 30, tzinfo=UTC)


def accept_all(_: str) -> bool:
    return True


def accept_none(_: str) -> bool:
    return False


def make_commit(subject: str) -> Commit:
    return Commit(SHA, WHEN, subject)


def test_commit_detector_registers_and_returns_the_test_unchanged(
    empty_commit_registry: dict[str, CommitDetector],
) -> None:
    returned = commit_detector("demo.one", description="a demo thing")(accept_all)

    assert returned is accept_all
    assert empty_commit_registry == {
        "demo.one": CommitDetector("demo.one", "a demo thing", accept_all)
    }


def test_a_repeated_id_is_refused(empty_commit_registry: dict[str, CommitDetector]) -> None:
    commit_detector("demo.twice", description="first")(accept_all)

    with pytest.raises(ValueError, match=r"detector 'demo\.twice' is registered twice"):
        commit_detector("demo.twice", description="second")(accept_none)

    assert empty_commit_registry["demo.twice"].description == "first"


@pytest.mark.usefixtures("empty_commit_registry")
def test_a_commit_hit_sits_on_line_1_with_the_sha_as_its_symbol() -> None:
    commit_detector("demo.all", description="a demo thing")(accept_all)

    hits = list(run_commit(make_commit("feat: add a thing")))

    assert hits == [
        Hit(
            detector="demo.all",
            commit_sha=SHA,
            committed_at=WHEN,
            path="",
            line_start=1,
            line_end=1,
            symbol=SHA,
            excerpt="feat: add a thing",
            added=(1,),
        )
    ]


@pytest.mark.usefixtures("empty_commit_registry")
def test_a_detector_that_rejects_the_subject_gives_no_hit() -> None:
    commit_detector("demo.none", description="a demo thing")(accept_none)

    assert list(run_commit(make_commit("feat: add a thing"))) == []


@pytest.mark.usefixtures("empty_commit_registry")
def test_each_matching_detector_gives_a_hit_in_registry_order() -> None:
    commit_detector("demo.first", description="a demo thing")(accept_all)
    commit_detector("demo.skipped", description="a demo thing")(accept_none)
    commit_detector("demo.second", description="a demo thing")(accept_all)

    hits = run_commit(make_commit("feat: add a thing"))

    assert [hit.detector for hit in hits] == ["demo.first", "demo.second"]


@pytest.mark.usefixtures("empty_commit_registry")
def test_the_detector_reads_the_subject_as_written() -> None:
    seen: list[str] = []

    def record(subject: str) -> bool:
        seen.append(subject)
        return False

    commit_detector("demo.seen", description="a demo thing")(record)
    secret = "sk-ant-" + "x" * 24

    list(run_commit(make_commit(f"fix: rotate {secret}")))

    assert seen == [f"fix: rotate {secret}"]


@pytest.mark.usefixtures("empty_commit_registry")
def test_a_secret_in_the_subject_is_redacted_in_the_excerpt() -> None:
    commit_detector("demo.all", description="a demo thing")(accept_all)
    secret = "sk-ant-" + "x" * 24

    (hit,) = run_commit(make_commit(f"fix: rotate {secret} for ops@example.com"))

    assert hit.excerpt == "fix: rotate «redacted» for «redacted»"
    assert secret not in hit.excerpt
