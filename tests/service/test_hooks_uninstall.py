import pytest

from receipts.domain.profile import Profile
from receipts.errors import ReceiptsError, format_path
from receipts.service.hooks import install_hook, uninstall_hook
from receipts.service.session import Session
from tests.repos import TempRepo
from tests.service.hooks import FOREIGN, find_hooks_folder, write_foreign_hook


def test_uninstall_removes_the_hook_it_wrote(
    session: Session, stored_maya: Profile, linked_repo: TempRepo
) -> None:
    hook = install_hook(session, stored_maya, linked_repo.root, force=False).hook

    change = uninstall_hook(session, stored_maya, linked_repo.root)

    assert (change.hook, change.changed, change.chained) == (hook, True, False)
    assert not hook.exists()


def test_uninstall_puts_the_chained_hook_back(
    session: Session, stored_maya: Profile, linked_repo: TempRepo
) -> None:
    folder = find_hooks_folder(linked_repo)
    write_foreign_hook(folder)
    install_hook(session, stored_maya, linked_repo.root, force=True)

    change = uninstall_hook(session, stored_maya, linked_repo.root)

    assert (change.changed, change.chained) == (True, True)
    assert (folder / "post-commit").read_text(encoding="utf-8") == FOREIGN
    assert not (folder / "post-commit.local").exists()


def test_uninstall_with_no_hook_changes_nothing(
    session: Session, stored_maya: Profile, linked_repo: TempRepo
) -> None:
    change = uninstall_hook(session, stored_maya, linked_repo.root)

    assert change.changed is False
    assert change.hook == find_hooks_folder(linked_repo) / "post-commit"


def test_uninstall_leaves_a_foreign_hook_and_its_local_alone(
    session: Session, stored_maya: Profile, linked_repo: TempRepo
) -> None:
    folder = find_hooks_folder(linked_repo)
    hook = write_foreign_hook(folder)
    local = write_foreign_hook(folder, "post-commit.local")

    change = uninstall_hook(session, stored_maya, linked_repo.root)

    assert (change.changed, change.chained) == (False, True)
    assert hook.read_text(encoding="utf-8") == FOREIGN
    assert local.is_file()


def test_uninstall_refuses_a_hooks_path_outside_git(
    session: Session, stored_maya: Profile, linked_repo: TempRepo
) -> None:
    linked_repo.git("config", "core.hooksPath", ".githooks")

    with pytest.raises(ReceiptsError) as raised:
        uninstall_hook(session, stored_maya, linked_repo.root)

    folder = format_path(linked_repo.root.resolve() / ".githooks")
    assert raised.value.message == f"{folder} is outside .git: core.hooksPath points there."
