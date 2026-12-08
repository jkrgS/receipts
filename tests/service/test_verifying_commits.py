import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.service.profiles import load_profile, remove_skill
from receipts.service.session import Session
from tests.repos import TempRepo
from tests.service.repos import link_practice, verify_repo

GIT_1 = "git:1:commit-messages"
CONVENTIONAL = "git.conventional_commit"
SUBJECTS = (
    "feat: add the util module",
    "fix(api): handle an empty body",
    "docs: describe the project",
    "refactor!: rename the entry point",
    "chore(deps): bump the lockfile",
)


@pytest.fixture
def novice(session: Session, stored_maya: Profile, git_repo: TempRepo) -> Profile:
    """Maya with no Git skill, so Git level 1 is on her path, and her repository linked."""
    remove_skill(session, stored_maya, "Git")
    link_practice(session, stored_maya, git_repo)
    return load_profile(session, "maya")


def commit_all(repo: TempRepo, subjects: tuple[str, ...]) -> list[str]:
    """Commit a new file for each subject, and return the commits' shas."""
    return [
        repo.commit({f"notes/{n}.txt": f"{n}\n"}, subject) for n, subject in enumerate(subjects)
    ]


def test_five_conventional_commits_issue_the_git_1_receipt(
    session: Session, novice: Profile, git_repo: TempRepo
) -> None:
    shas = commit_all(git_repo, SUBJECTS)

    report = verify_repo(session, novice, git_repo)

    [issued] = report.issued
    assert issued.step.key == GIT_1
    assert issued.receipt.proof is Proof.EVIDENCED
    assert issued.receipt.commit_sha == shas[-1]
    assert [hit.symbol for hit in issued.hits] == shas
    assert {hit.detector for hit in issued.hits} == {CONVENTIONAL}
    assert [hit.excerpt for hit in issued.hits] == list(SUBJECTS)


def test_four_conventional_commits_issue_no_receipt(
    session: Session, novice: Profile, git_repo: TempRepo
) -> None:
    commit_all(git_repo, SUBJECTS[:4])

    report = verify_repo(session, novice, git_repo)

    assert report.issued == ()
    assert session.store.receipts.list_for(novice.id) == {}


def test_commits_in_no_conventional_format_do_not_count_toward_the_five(
    session: Session, novice: Profile, git_repo: TempRepo
) -> None:
    commit_all(git_repo, (*SUBJECTS[:4], "Add the last thing", "wip: stuff to do"))

    assert verify_repo(session, novice, git_repo).issued == ()


def test_the_fifth_commit_of_a_later_verify_completes_the_proof(
    session: Session, novice: Profile, git_repo: TempRepo
) -> None:
    commit_all(git_repo, SUBJECTS[:4])
    verify_repo(session, novice, git_repo)
    sha = git_repo.commit({"notes/last.txt": "last\n"}, SUBJECTS[4])

    [issued] = verify_repo(session, novice, git_repo).issued

    assert (issued.step.key, issued.receipt.commit_sha, len(issued.hits)) == (GIT_1, sha, 5)
