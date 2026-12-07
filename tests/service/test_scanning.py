import pytest

from receipts.domain.profile import Profile, RepoLink
from receipts.evidence.git import GitRepo
from receipts.service.scanning import ScanReport, scan_repo
from receipts.service.session import Session
from receipts.service.verifying import find_repo
from tests.practice import MAIN, UTIL
from tests.repos import TempRepo
from tests.service.repos import link_practice

CHANGED = "History changed since the last scan; scanning again."
GONE = "The baseline commit is gone from history; scanning every commit."
TYPED = "python.typed_functions"
DETECTORS = (TYPED, "fastapi.app", "fastapi.route")
UNKNOWN = "f" * 40


@pytest.fixture
def repo(git_repo: TempRepo) -> TempRepo:
    """A practice repository with `app/util.py` committed, and `app/main.py` after it."""
    git_repo.commit({"app/util.py": UTIL}, "Add util")
    git_repo.commit({"app/main.py": MAIN}, "Add app")
    return git_repo


def read_hits(session: Session, profile: Profile) -> list[tuple[str, str]]:
    """Return the path and detector of each stored hit, by id."""
    return [(hit.path, hit.detector) for hit in session.store.hits.list_for(profile.id, DETECTORS)]


def test_a_repository_with_no_commits_gives_an_empty_report_and_writes_nothing(
    session: Session, blank_maya: Profile, git_repo: TempRepo
) -> None:
    link = link_practice(session, blank_maya, git_repo)

    report = scan_repo(session, link)

    assert report == ScanReport(None, 0, 0, ())
    assert find_repo(session, blank_maya, git_repo.root).cursor_sha is None


def test_with_no_baseline_and_no_cursor_the_scan_covers_all_of_head(
    session: Session, blank_maya: Profile, repo: TempRepo
) -> None:
    link = link_practice(session, blank_maya, repo)

    report = scan_repo(session, link)

    head = GitRepo(repo.root).head()
    assert report == ScanReport(head, 2, 8, ())
    assert find_repo(session, blank_maya, repo.root).cursor_sha == head
    assert read_hits(session, blank_maya).count(("app/util.py", TYPED)) == 3


def test_a_baseline_that_is_an_ancestor_starts_the_scan_after_it(
    session: Session, blank_maya: Profile, repo: TempRepo
) -> None:
    baseline = GitRepo(repo.root).head()
    repo.commit({"app/extra.py": UTIL}, "Add extra")
    link = link_practice(session, blank_maya, repo, baseline=baseline)

    report = scan_repo(session, link)

    assert (report.scanned_commits, report.warnings) == (1, ())
    assert {path for path, _ in read_hits(session, blank_maya)} == {"app/extra.py"}


def test_a_cursor_that_is_an_ancestor_starts_the_scan_after_it(
    session: Session, blank_maya: Profile, repo: TempRepo
) -> None:
    scan_repo(session, link_practice(session, blank_maya, repo))
    repo.commit({"app/extra.py": UTIL}, "Add extra")

    report = scan_repo(session, find_repo(session, blank_maya, repo.root))

    assert (report.scanned_commits, report.new_hits, report.warnings) == (1, 3, ())


def test_scanning_again_with_nothing_new_scans_no_commits(
    session: Session, blank_maya: Profile, repo: TempRepo
) -> None:
    scan_repo(session, link_practice(session, blank_maya, repo))

    report = scan_repo(session, find_repo(session, blank_maya, repo.root))

    assert (report.scanned_commits, report.new_hits, report.warnings) == (0, 0, ())
    assert report.head == GitRepo(repo.root).head()


def test_a_cursor_that_is_not_an_ancestor_warns_and_scans_from_the_baseline(
    session: Session, blank_maya: Profile, repo: TempRepo
) -> None:
    baseline = repo.git("rev-parse", "HEAD~1").stdout.strip()
    link = link_practice(session, blank_maya, repo, baseline=baseline)
    session.store.repos.set_cursor(link.id, UNKNOWN)

    report = scan_repo(session, find_repo(session, blank_maya, repo.root))

    assert (report.scanned_commits, report.new_hits, report.warnings) == (1, 5, (CHANGED,))


def test_a_baseline_that_is_not_an_ancestor_warns_and_scans_every_commit(
    session: Session, blank_maya: Profile, repo: TempRepo
) -> None:
    link = link_practice(session, blank_maya, repo, baseline=UNKNOWN)

    report = scan_repo(session, link)

    assert (report.scanned_commits, report.new_hits, report.warnings) == (2, 8, (GONE,))


def test_a_lost_cursor_and_a_lost_baseline_give_both_warnings_in_order(
    session: Session, blank_maya: Profile, repo: TempRepo
) -> None:
    link = link_practice(session, blank_maya, repo, baseline=UNKNOWN)
    session.store.repos.set_cursor(link.id, "e" * 40)

    report = scan_repo(session, find_repo(session, blank_maya, repo.root))

    assert (report.scanned_commits, report.warnings) == (2, (CHANGED, GONE))


def test_a_lost_cursor_with_no_baseline_scans_every_commit_with_one_warning(
    session: Session, blank_maya: Profile, repo: TempRepo
) -> None:
    link = link_practice(session, blank_maya, repo)
    session.store.repos.set_cursor(link.id, UNKNOWN)

    report = scan_repo(session, find_repo(session, blank_maya, repo.root))

    assert (report.scanned_commits, report.warnings) == (2, (CHANGED,))


def test_scanning_a_commit_again_stores_no_hit_twice(
    session: Session, blank_maya: Profile, repo: TempRepo
) -> None:
    link = link_practice(session, blank_maya, repo)
    scan_repo(session, link)
    stored = len(read_hits(session, blank_maya))

    again = scan_repo(session, link)

    assert (again.scanned_commits, again.new_hits) == (2, 0)
    assert len(read_hits(session, blank_maya)) == stored


def test_a_change_whose_text_is_none_adds_no_hit_and_does_not_stop_the_scan(
    session: Session, blank_maya: Profile, git_repo: TempRepo
) -> None:
    git_repo.commit({"app/large.py": "x = 1\n" * 100_000}, "Add a file over the size limit")
    git_repo.commit({"app/util.py": UTIL}, "Add util")
    link = link_practice(session, blank_maya, git_repo)

    report = scan_repo(session, link)

    assert (report.scanned_commits, report.new_hits) == (2, 3)
    assert {path for path, _ in read_hits(session, blank_maya)} == {"app/util.py"}


def test_the_report_names_the_head_the_scan_reached(
    session: Session, blank_maya: Profile, repo: TempRepo
) -> None:
    link: RepoLink = link_practice(session, blank_maya, repo)

    assert scan_repo(session, link).head == repo.git("rev-parse", "HEAD").stdout.strip()
