from pathlib import Path

import pytest

from receipts.domain.catalog import UnknownGoalError
from receipts.domain.profile import Profile
from receipts.domain.skills import UnknownSkillError
from receipts.errors import ReceiptsError
from receipts.evidence.git import GitRepo
from receipts.service.profiles import create_profile, list_repos
from receipts.service.session import Session
from tests.repos import TempRepo
from tests.service.maya import create_maya


def assert_nothing_written(session: Session) -> None:
    """Assert that the store holds no profile and no active handle."""
    assert session.store.profiles.list_all() == []
    assert session.store.profiles.get_active_handle() is None


def test_create_profile_makes_the_profile_active_with_its_goal(
    session: Session, plain_folder: Path, maya: Profile
) -> None:
    profile, link = create_profile(
        session, "maya", years=5, daily_minutes=20, goal_text="python backend", here=plain_folder
    )

    assert profile == Profile(1, "maya", 5, 20, {}, maya.goal)
    assert link is None
    assert session.store.profiles.get_active_handle() == "maya"


def test_create_profile_without_a_goal_stores_none(session: Session, plain_folder: Path) -> None:
    profile, _ = create_maya(session, plain_folder, None)

    assert profile.goal is None
    assert session.store.profiles.get("maya") is not None


def test_create_profile_takes_a_stack_goal_from_a_skill_name(
    session: Session, plain_folder: Path
) -> None:
    profile, _ = create_maya(session, plain_folder, "Kubernetes")

    assert profile.goal is not None
    assert (profile.goal.key, profile.goal.title) == ("stack:kubernetes", "New stack: Kubernetes")


def test_create_profile_links_the_repository_at_head_from_a_subfolder(
    session: Session, git_repo: TempRepo
) -> None:
    sha = git_repo.commit({"src/app.py": "print('hi')\n"}, "feat: add app")
    git_repo.git("remote", "add", "origin", "https://user:token@example.com/maya/practice.git")

    profile, link = create_maya(session, git_repo.root / "src")

    assert link is not None
    assert (link.root, link.baseline_sha, link.cursor_sha) == (git_repo.root.resolve(), sha, None)
    assert link.remote_url == "https://example.com/maya/practice.git"
    assert list_repos(session, profile) == [link]


def test_create_profile_links_a_repository_with_no_commits_without_a_baseline(
    session: Session, git_repo: TempRepo
) -> None:
    _, link = create_maya(session, git_repo.root)

    assert link is not None
    assert link.baseline_sha is None


@pytest.mark.parametrize(
    "handle",
    [
        pytest.param("", id="empty"),
        pytest.param("Maya", id="uppercase"),
        pytest.param("-maya", id="leading-dash"),
        pytest.param("_maya", id="leading-underscore"),
        pytest.param("ma ya", id="space"),
        pytest.param("m" * 33, id="too-long"),
    ],
)
def test_create_profile_rejects_a_bad_handle_and_writes_nothing(
    session: Session, plain_folder: Path, handle: str
) -> None:
    with pytest.raises(ReceiptsError) as failure:
        create_profile(
            session, handle, years=5, daily_minutes=20, goal_text=None, here=plain_folder
        )

    assert failure.value.message == (
        "A handle is 1 to 32 lowercase letters, digits, - or _, and starts with a letter or digit."
    )
    assert_nothing_written(session)


@pytest.mark.parametrize(
    "handle",
    [
        pytest.param("m", id="one-character"),
        pytest.param("m" * 32, id="longest"),
        pytest.param("0-m_a-ya", id="digit-first-with-separators"),
    ],
)
def test_create_profile_accepts_a_good_handle(
    session: Session, plain_folder: Path, handle: str
) -> None:
    profile, _ = create_profile(
        session, handle, years=5, daily_minutes=20, goal_text=None, here=plain_folder
    )

    assert profile.handle == handle


def test_create_profile_rejects_a_taken_handle_and_changes_nothing(
    session: Session, plain_folder: Path
) -> None:
    create_maya(session, plain_folder, None)
    session.store.profiles.set_active("other")
    before = session.store.profiles.list_all()

    with pytest.raises(ReceiptsError) as failure:
        create_maya(session, plain_folder)

    assert failure.value.message == "A profile named 'maya' already exists."
    assert failure.value.hint == "Run receipts profile use maya."
    assert session.store.profiles.list_all() == before
    assert session.store.profiles.get_active_handle() == "other"


def test_create_profile_with_an_unknown_goal_writes_nothing(
    session: Session, git_repo: TempRepo
) -> None:
    with pytest.raises(UnknownGoalError):
        create_maya(session, git_repo.root, "nonsense")

    assert_nothing_written(session)


def test_create_profile_with_an_unknown_stack_skill_writes_nothing(
    session: Session, plain_folder: Path
) -> None:
    with pytest.raises(UnknownSkillError):
        create_maya(session, plain_folder, "stack:nonsense")

    assert_nothing_written(session)


def test_create_profile_stops_before_writing_when_git_is_missing(
    session: Session, git_repo: TempRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))

    with pytest.raises(ReceiptsError, match="git is not installed"):
        create_maya(session, git_repo.root)

    assert_nothing_written(session)


@pytest.mark.parametrize("reader", ["head", "remote_url"])
def test_create_profile_stops_before_writing_when_the_repository_cannot_be_read(
    session: Session, git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch, reader: str
) -> None:
    def fail(_: GitRepo) -> str | None:
        raise RuntimeError("unreadable")

    monkeypatch.setattr(GitRepo, reader, fail)

    with pytest.raises(RuntimeError, match="unreadable"):
        create_maya(session, git_repo.root)

    assert_nothing_written(session)
