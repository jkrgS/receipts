import shlex
import shutil
import stat
import sys
from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.errors import ReceiptsError, format_path
from receipts.service.hooks import HookChange, install_hook
from receipts.service.session import Session
from receipts.settings import Settings
from tests.repos import TempRepo
from tests.service.hooks import FOREIGN, expected_hook, hooks_folder, write_foreign_hook
from tests.service.repos import link_practice


@pytest.fixture
def linked(session: Session, stored_maya: Profile, git_repo: TempRepo) -> TempRepo:
    """The temporary repository, linked to Maya."""
    link_practice(session, stored_maya, git_repo)
    return git_repo


def test_a_fresh_install_writes_an_executable_hook_with_the_spec_text(
    session: Session, stored_maya: Profile, linked: TempRepo
) -> None:
    change = install_hook(session, stored_maya, linked.root, force=False)

    hook = hooks_folder(linked) / "post-commit"
    assert change == HookChange(change.repo, hook, changed=True, chained=False)
    assert change.repo.root == linked.root.resolve()
    assert stat.S_IMODE(hook.stat().st_mode) == 0o755
    assert hook.read_text(encoding="utf-8") == expected_hook(
        session.settings.home, "maya", linked.root.resolve()
    )


def test_install_creates_a_missing_hooks_folder(
    session: Session, stored_maya: Profile, linked: TempRepo
) -> None:
    shutil.rmtree(hooks_folder(linked))

    install_hook(session, stored_maya, linked.root, force=False)

    assert (hooks_folder(linked) / "post-commit").is_file()


def test_installing_twice_rewrites_the_hook_and_chains_nothing(
    session: Session, stored_maya: Profile, linked: TempRepo
) -> None:
    install_hook(session, stored_maya, linked.root, force=False)

    again = install_hook(session, stored_maya, linked.root, force=False)

    folder = hooks_folder(linked)
    assert (again.changed, again.chained) == (True, False)
    assert not (folder / "post-commit.local").exists()
    assert (folder / "post-commit").read_text(encoding="utf-8").count("receipts post-commit") == 1


def test_a_hook_that_is_not_ours_is_refused_and_left_alone(
    session: Session, stored_maya: Profile, linked: TempRepo
) -> None:
    hook = write_foreign_hook(hooks_folder(linked))

    with pytest.raises(ReceiptsError) as raised:
        install_hook(session, stored_maya, linked.root, force=False)

    assert raised.value.message == f"{format_path(hook)} already exists."
    assert raised.value.hint == (
        "Run receipts hook install --force to keep it: receipts calls it first."
    )
    assert hook.read_text(encoding="utf-8") == FOREIGN
    assert not (hooks_folder(linked) / "post-commit.local").exists()


def test_a_line_that_only_mentions_the_marker_does_not_make_a_hook_ours(
    session: Session, stored_maya: Profile, linked: TempRepo
) -> None:
    hook = hooks_folder(linked) / "post-commit"
    hook.write_text("#!/bin/sh\necho '# receipts post-commit hook'\n", encoding="utf-8")

    with pytest.raises(ReceiptsError, match="already exists"):
        install_hook(session, stored_maya, linked.root, force=False)


def test_force_moves_a_foreign_hook_to_post_commit_local_and_chains_it(
    session: Session, stored_maya: Profile, linked: TempRepo
) -> None:
    folder = hooks_folder(linked)
    write_foreign_hook(folder)

    change = install_hook(session, stored_maya, linked.root, force=True)

    assert (change.changed, change.chained) == (True, True)
    assert (folder / "post-commit.local").read_text(encoding="utf-8") == FOREIGN
    assert "receipts post-commit hook" in (folder / "post-commit").read_text(encoding="utf-8")


def test_a_post_commit_local_that_is_there_is_chained_by_a_plain_install(
    session: Session, stored_maya: Profile, linked: TempRepo
) -> None:
    write_foreign_hook(hooks_folder(linked), "post-commit.local")

    change = install_hook(session, stored_maya, linked.root, force=False)

    assert (change.changed, change.chained) == (True, True)


def test_force_never_overwrites_a_post_commit_local_that_exists(
    session: Session, stored_maya: Profile, linked: TempRepo
) -> None:
    folder = hooks_folder(linked)
    hook = write_foreign_hook(folder)
    local = write_foreign_hook(folder, "post-commit.local")
    local.write_text("#!/bin/sh\necho older\n", encoding="utf-8")

    with pytest.raises(ReceiptsError) as raised:
        install_hook(session, stored_maya, linked.root, force=True)

    assert raised.value.message == f"{format_path(local)} already exists."
    assert raised.value.hint == "Move it away, then run the install again."
    assert hook.read_text(encoding="utf-8") == FOREIGN
    assert local.read_text(encoding="utf-8") == "#!/bin/sh\necho older\n"


def test_a_hooks_path_inside_git_gets_the_hook_there(
    session: Session, stored_maya: Profile, linked: TempRepo
) -> None:
    linked.git("config", "core.hooksPath", ".git/custom")

    change = install_hook(session, stored_maya, linked.root, force=False)

    assert change.hook == linked.root.resolve() / ".git" / "custom" / "post-commit"
    assert change.hook.is_file()
    assert not (hooks_folder(linked) / "post-commit").exists()


def test_a_hooks_path_outside_git_is_refused_and_nothing_is_written(
    session: Session, stored_maya: Profile, linked: TempRepo
) -> None:
    linked.git("config", "core.hooksPath", ".githooks")
    folder = linked.root.resolve() / ".githooks"

    with pytest.raises(ReceiptsError) as raised:
        install_hook(session, stored_maya, linked.root, force=True)

    assert raised.value.message == (
        f"{format_path(folder)} is outside .git: core.hooksPath points there."
    )
    assert (
        raised.value.hint == "Unset core.hooksPath for this repository, or add the hook yourself."
    )
    assert not folder.exists()


def test_a_repository_the_profile_has_not_linked_raises(
    session: Session, stored_maya: Profile, git_repo: TempRepo
) -> None:
    with pytest.raises(ReceiptsError, match="is not linked to maya"):
        install_hook(session, stored_maya, git_repo.root, force=False)


def test_values_with_a_space_and_a_quote_are_quoted_for_the_shell(
    stored_maya: Profile, linked: TempRepo, session: Session, tmp_path: Path
) -> None:
    home = tmp_path / "it's a home"
    odd = Session(
        session.store,
        session.graph,
        session.catalog,
        Settings.from_env({"RECEIPTS_HOME": str(home)}),
        session.today,
    )

    change = install_hook(odd, stored_maya, linked.root, force=False)

    command = change.hook.read_text(encoding="utf-8").splitlines()[3]
    assert shlex.split(command) == [
        sys.executable,
        "-P",
        "-m",
        "receipts",
        "--home",
        str(home),
        "--profile",
        "maya",
        "verify",
        "--hook",
        "--repo",
        str(linked.root.resolve()),
        "||",
        "true",
    ]
