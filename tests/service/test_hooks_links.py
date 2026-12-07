from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.errors import ReceiptsError, format_path
from receipts.service.hooks import install_hook, uninstall_hook
from receipts.service.session import Session
from tests.repos import TempRepo
from tests.service.hooks import FOREIGN, build_expected_hook, find_hooks_folder, write_foreign_hook


def link_to(folder: Path, name: str, target: Path) -> Path:
    """Make `name` in `folder` a symbolic link to `target`, which may not exist."""
    folder.mkdir(parents=True, exist_ok=True)
    link = folder / name
    link.symlink_to(target)
    return link


@pytest.fixture
def target(tmp_path: Path) -> Path:
    """A file outside the repository, which no link may carry a write to."""
    file = tmp_path / "target-hook"
    file.write_text(FOREIGN, encoding="utf-8")
    return file


def test_a_link_at_post_commit_is_refused_and_nothing_is_written_through_it(
    session: Session, stored_maya: Profile, linked_repo: TempRepo, target: Path
) -> None:
    link = link_to(find_hooks_folder(linked_repo), "post-commit", target)

    with pytest.raises(ReceiptsError, match="already exists"):
        install_hook(session, stored_maya, linked_repo.root, force=False)

    assert (link.is_symlink(), target.read_text(encoding="utf-8")) == (True, FOREIGN)


def test_a_link_to_a_receipts_hook_is_not_receipts_hook(
    session: Session, stored_maya: Profile, linked_repo: TempRepo, target: Path
) -> None:
    marked = build_expected_hook(session.settings.home, "maya", linked_repo.root.resolve())
    target.write_text(marked, encoding="utf-8")
    link = link_to(find_hooks_folder(linked_repo), "post-commit", target)

    with pytest.raises(ReceiptsError, match="already exists"):
        install_hook(session, stored_maya, linked_repo.root, force=False)

    assert (link.is_symlink(), target.read_text(encoding="utf-8")) == (True, marked)


def test_a_dangling_link_at_post_commit_is_refused_and_creates_nothing(
    session: Session, stored_maya: Profile, linked_repo: TempRepo, tmp_path: Path
) -> None:
    missing = tmp_path / "missing-hook"
    link = link_to(find_hooks_folder(linked_repo), "post-commit", missing)

    with pytest.raises(ReceiptsError, match="already exists"):
        install_hook(session, stored_maya, linked_repo.root, force=False)

    assert (link.is_symlink(), missing.exists()) == (True, False)


@pytest.mark.parametrize("dangling", [False, True])
def test_force_renames_the_link_itself_and_writes_a_file_at_post_commit(
    session: Session,
    stored_maya: Profile,
    linked_repo: TempRepo,
    target: Path,
    tmp_path: Path,
    dangling: bool,
) -> None:
    where = tmp_path / "missing-hook" if dangling else target
    folder = find_hooks_folder(linked_repo)
    link_to(folder, "post-commit", where)

    change = install_hook(session, stored_maya, linked_repo.root, force=True)

    hook, local = folder / "post-commit", folder / "post-commit.local"
    assert (change.changed, change.chained) == (True, True)
    assert (hook.is_symlink(), local.is_symlink(), local.readlink()) == (False, True, where)
    assert hook.read_text(encoding="utf-8") == build_expected_hook(
        session.settings.home, "maya", linked_repo.root.resolve()
    )
    assert (target.read_text(encoding="utf-8"), where.exists()) == (FOREIGN, not dangling)


@pytest.mark.parametrize("dangling", [False, True])
def test_a_link_at_post_commit_local_blocks_force(
    session: Session,
    stored_maya: Profile,
    linked_repo: TempRepo,
    target: Path,
    tmp_path: Path,
    dangling: bool,
) -> None:
    where = tmp_path / "missing-hook" if dangling else target
    folder = find_hooks_folder(linked_repo)
    hook = write_foreign_hook(folder)
    local = link_to(folder, "post-commit.local", where)

    with pytest.raises(ReceiptsError) as raised:
        install_hook(session, stored_maya, linked_repo.root, force=True)

    assert raised.value.message == f"{format_path(local)} already exists."
    assert (hook.read_text(encoding="utf-8"), local.is_symlink()) == (FOREIGN, True)
    assert where.exists() is not dangling


def test_a_link_at_post_commit_local_is_chained_and_left_alone(
    session: Session, stored_maya: Profile, linked_repo: TempRepo, tmp_path: Path
) -> None:
    missing = tmp_path / "missing-hook"
    local = link_to(find_hooks_folder(linked_repo), "post-commit.local", missing)

    change = install_hook(session, stored_maya, linked_repo.root, force=False)

    assert (change.changed, change.chained) == (True, True)
    assert (local.is_symlink(), missing.exists()) == (True, False)


def test_uninstall_leaves_a_link_at_post_commit_alone(
    session: Session, stored_maya: Profile, linked_repo: TempRepo, target: Path
) -> None:
    marked = build_expected_hook(session.settings.home, "maya", linked_repo.root.resolve())
    target.write_text(marked, encoding="utf-8")
    link = link_to(find_hooks_folder(linked_repo), "post-commit", target)

    change = uninstall_hook(session, stored_maya, linked_repo.root)

    assert (change.changed, change.chained) == (False, False)
    assert (link.is_symlink(), target.read_text(encoding="utf-8")) == (True, marked)


def test_uninstall_restores_a_link_at_post_commit_local(
    session: Session, stored_maya: Profile, linked_repo: TempRepo, tmp_path: Path
) -> None:
    folder = find_hooks_folder(linked_repo)
    missing = tmp_path / "missing-hook"
    link_to(folder, "post-commit.local", missing)
    install_hook(session, stored_maya, linked_repo.root, force=False)

    change = uninstall_hook(session, stored_maya, linked_repo.root)

    assert (change.changed, change.chained) == (True, True)
    assert (folder / "post-commit").readlink() == missing
    assert not (folder / "post-commit.local").is_symlink()
