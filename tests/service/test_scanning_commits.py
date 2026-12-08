import pytest

from receipts.domain.profile import Profile, RepoLink
from receipts.service.scanning import scan_repo
from receipts.service.session import Session
from tests.practice import UTIL
from tests.repos import TempRepo
from tests.service.repos import link_practice

CONVENTIONAL = "git.conventional_commit"
TYPED = "python.typed_functions"


@pytest.fixture
def link(session: Session, blank_maya: Profile, git_repo: TempRepo) -> RepoLink:
    """An empty practice repository, linked to Maya's blank profile."""
    return link_practice(session, blank_maya, git_repo)


def read_commit_hits(session: Session, profile: Profile) -> list[tuple[str, str, str, str]]:
    """Return the detector, path, symbol and excerpt of each stored commit hit."""
    hits = session.store.hits.list_for(profile.id, [CONVENTIONAL])
    return [(hit.detector, hit.path, hit.symbol, hit.excerpt) for hit in hits]


def test_a_conventional_subject_is_stored_as_a_commit_hit(
    session: Session, blank_maya: Profile, git_repo: TempRepo, link: RepoLink
) -> None:
    sha = git_repo.commit({"README.md": "hello\n"}, "docs: describe the project")

    report = scan_repo(session, link)

    assert (report.scanned_commits, report.new_hits) == (1, 1)
    assert read_commit_hits(session, blank_maya) == [
        (CONVENTIONAL, "", sha, "docs: describe the project")
    ]


def test_a_subject_in_no_conventional_format_is_stored_as_no_hit(
    session: Session, blank_maya: Profile, git_repo: TempRepo, link: RepoLink
) -> None:
    git_repo.commit({"README.md": "hello\n"}, "Describe the project")

    report = scan_repo(session, link)

    assert (report.scanned_commits, report.new_hits) == (1, 0)
    assert read_commit_hits(session, blank_maya) == []


def test_a_commit_that_changes_no_file_still_earns_a_commit_hit(
    session: Session, blank_maya: Profile, git_repo: TempRepo, link: RepoLink
) -> None:
    git_repo.commit({"README.md": "hello\n"}, "docs: describe the project")
    git_repo.git("commit", "--allow-empty", "--message", "chore: mark the milestone")

    report = scan_repo(session, link)

    assert (report.scanned_commits, report.new_hits) == (2, 2)
    assert [excerpt for *_, excerpt in read_commit_hits(session, blank_maya)] == [
        "docs: describe the project",
        "chore: mark the milestone",
    ]


def test_a_commits_hits_are_saved_together_with_the_commit_hit_first(
    session: Session, blank_maya: Profile, git_repo: TempRepo, link: RepoLink
) -> None:
    git_repo.commit({"app/util.py": UTIL}, "feat: add the util module")

    report = scan_repo(session, link)

    assert report.new_hits == 4
    hits = session.store.hits.list_for(blank_maya.id, [CONVENTIONAL, TYPED])
    assert [hit.detector for hit in hits] == [CONVENTIONAL, TYPED, TYPED, TYPED]


def test_the_subject_is_redacted_before_it_is_stored(
    session: Session, blank_maya: Profile, git_repo: TempRepo, link: RepoLink
) -> None:
    git_repo.commit({"README.md": "hello\n"}, f"fix: rotate {'sk-ant-' + 'x' * 24}")

    scan_repo(session, link)

    [(*_, excerpt)] = read_commit_hits(session, blank_maya)
    assert excerpt == "fix: rotate «redacted»"


def test_scanning_a_commit_again_stores_its_commit_hit_once(
    session: Session, blank_maya: Profile, git_repo: TempRepo, link: RepoLink
) -> None:
    git_repo.commit({"README.md": "hello\n"}, "docs: describe the project")
    scan_repo(session, link)

    again = scan_repo(session, link)

    assert (again.scanned_commits, again.new_hits) == (1, 0)
    assert len(read_commit_hits(session, blank_maya)) == 1
