from pathlib import Path

import pytest

from receipts.errors import format_path
from tests.cli.runner import read_plain, run_cli, squash
from tests.repos import TempRepo
from tests.service.hooks import FOREIGN, find_hooks_folder, write_foreign_hook

INSTALLED = "Each commit now runs receipts verify; exams run in the background."


def test_install_says_where_the_hook_went_and_what_each_commit_does(
    tmp_path: Path, linked_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(linked_repo.root)
    hook = format_path(find_hooks_folder(linked_repo) / "post-commit")

    assert read_plain(tmp_path, "hook", "install") == [
        f"Installed the post-commit hook in {hook}.",
        INSTALLED,
    ]


def test_install_with_force_says_the_old_hook_runs_first(
    tmp_path: Path, linked_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(linked_repo.root)
    write_foreign_hook(find_hooks_folder(linked_repo))

    lines = read_plain(tmp_path, "hook", "install", "--force")

    assert lines[1:] == ["Your old hook runs first, as post-commit.local.", INSTALLED]


def test_a_plain_install_finds_post_commit_local_and_says_the_old_hook_runs_first(
    tmp_path: Path, linked_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(linked_repo.root)
    write_foreign_hook(find_hooks_folder(linked_repo), "post-commit.local")
    hook = format_path(find_hooks_folder(linked_repo) / "post-commit")

    assert read_plain(tmp_path, "hook", "install") == [
        f"Installed the post-commit hook in {hook}.",
        "Your old hook runs first, as post-commit.local.",
        INSTALLED,
    ]


def test_force_is_refused_when_post_commit_local_exists_and_changes_nothing(
    tmp_path: Path, linked_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(linked_repo.root)
    hook = write_foreign_hook(find_hooks_folder(linked_repo))
    local = write_foreign_hook(
        find_hooks_folder(linked_repo), "post-commit.local", "#!/bin/sh\necho older\n"
    )

    result = run_cli(tmp_path, "hook", "install", "--force")

    assert result.exit_code == 1
    assert squash(result.stderr).splitlines() == [
        f"Error: {format_path(local)} already exists.",
        "Move it away, then run the install again.",
    ]
    assert (result.stdout, hook.read_text(encoding="utf-8")) == ("", FOREIGN)
    assert local.read_text(encoding="utf-8") == "#!/bin/sh\necho older\n"


def test_install_with_a_hooks_path_inside_git_names_that_folder(
    tmp_path: Path, linked_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(linked_repo.root)
    linked_repo.git("config", "core.hooksPath", ".git/custom")
    hook = format_path(linked_repo.root.resolve() / ".git" / "custom" / "post-commit")

    assert read_plain(tmp_path, "hook", "install") == [
        f"Installed the post-commit hook in {hook}.",
        INSTALLED,
    ]


def test_install_over_a_foreign_hook_fails_with_the_hint_and_changes_nothing(
    tmp_path: Path, linked_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(linked_repo.root)
    hook = write_foreign_hook(find_hooks_folder(linked_repo))

    result = run_cli(tmp_path, "hook", "install")

    assert result.exit_code == 1
    assert squash(result.stderr).splitlines() == [
        f"Error: {format_path(hook)} already exists.",
        "Run receipts hook install --force to keep it: receipts calls it first.",
    ]
    assert (result.stdout, hook.read_text(encoding="utf-8")) == ("", FOREIGN)


def test_install_with_a_hooks_path_outside_git_fails_with_the_hint(
    tmp_path: Path, linked_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(linked_repo.root)
    linked_repo.git("config", "core.hooksPath", ".githooks")

    result = run_cli(tmp_path, "hook", "install")

    folder = format_path(linked_repo.root.resolve() / ".githooks")
    assert result.exit_code == 1
    assert squash(result.stderr).splitlines() == [
        f"Error: {folder} is outside .git: core.hooksPath points there.",
        "Unset core.hooksPath for this repository, or add the hook yourself.",
    ]


def test_install_names_the_repository_with_repo(
    tmp_path: Path, linked_repo: TempRepo, plain_folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(plain_folder)

    lines = read_plain(tmp_path, "hook", "install", "--repo", str(linked_repo.root))

    hook = find_hooks_folder(linked_repo) / "post-commit"
    assert lines == [f"Installed the post-commit hook in {format_path(hook)}.", INSTALLED]
    assert hook.is_file()


@pytest.mark.usefixtures("stored_maya")
def test_install_without_a_linked_repository_fails(
    tmp_path: Path, git_repo_in_cwd: TempRepo
) -> None:
    result = run_cli(tmp_path, "hook", "install")

    root = format_path(git_repo_in_cwd.root.resolve())
    assert result.exit_code == 1
    assert squash(result.stderr).splitlines() == [
        f"Error: {root} is not linked to maya.",
        f"Run receipts link {root} first.",
    ]


def test_uninstall_says_the_hook_was_removed(
    tmp_path: Path, linked_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(linked_repo.root)
    run_cli(tmp_path, "hook", "install")

    lines = read_plain(tmp_path, "hook", "uninstall")

    hook = find_hooks_folder(linked_repo) / "post-commit"
    assert lines == [f"Removed the post-commit hook from {format_path(hook)}."]
    assert not hook.exists()


def test_uninstall_says_the_old_hook_is_back(
    tmp_path: Path, linked_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(linked_repo.root)
    hook = write_foreign_hook(find_hooks_folder(linked_repo))
    run_cli(tmp_path, "hook", "install", "--force")

    lines = read_plain(tmp_path, "hook", "uninstall")

    assert lines[1:] == ["Restored your old hook."]
    assert hook.read_text(encoding="utf-8") == FOREIGN


def test_uninstall_with_no_hook_says_so(
    tmp_path: Path, linked_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(linked_repo.root)
    lines = read_plain(tmp_path, "hook", "uninstall")

    assert lines == [f"No receipts hook in {format_path(linked_repo.root.resolve())}."]


def test_installing_twice_prints_the_same_lines(
    tmp_path: Path, linked_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(linked_repo.root)
    first = read_plain(tmp_path, "hook", "install")

    assert read_plain(tmp_path, "hook", "install") == first
