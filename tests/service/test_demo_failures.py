from pathlib import Path

import pytest

from receipts.errors import ReceiptsError
from tests.service.demos import Recorder, make_commit, make_run, play


def test_a_receipts_command_that_fails_stops_the_demo_with_its_exit_code(tmp_path: Path) -> None:
    recorder = Recorder()
    script = [make_run("--version"), make_run("nonesuch"), make_run("--version", say="Never.")]

    with pytest.raises(ReceiptsError) as raised:
        play(script, tmp_path / "demo", recorder)

    assert raised.value.message == "The demo stopped at step 2: receipts nonesuch exited with 2."
    assert raised.value.hint is None
    assert recorder.events == [
        "$ receipts --version",
        "<wait>",
        "$ receipts nonesuch",
    ]


def test_a_commit_with_nothing_new_stops_the_demo_at_git_commit(tmp_path: Path) -> None:
    script = [make_commit("a.txt", "a\n", "Add a"), make_commit("a.txt", "a\n", "Add a again")]

    with pytest.raises(ReceiptsError) as raised:
        play(script, tmp_path / "demo")

    assert raised.value.message == "The demo stopped at step 2: git commit exited with 1."
    assert raised.value.hint is None


def test_a_failed_git_command_gives_its_stderr_with_the_home_masked(
    home: Path,
) -> None:
    folder = home / "demo"

    with pytest.raises(ReceiptsError) as raised:
        play([make_commit("../outside.txt", "x\n", "Add x")], folder)

    assert raised.value.message == "The demo stopped at step 1: git add exited with 128."
    assert raised.value.hint is not None
    assert "outside repository" in raised.value.hint
    assert str(home) not in raised.value.hint
    assert "~/demo/repo" in raised.value.hint


def test_a_missing_git_is_a_receipts_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))

    with pytest.raises(ReceiptsError) as raised:
        play([make_run("--version")], tmp_path / "demo")

    assert raised.value.message == "git is not installed or not on PATH."
    assert raised.value.hint == "Install git, then run the command again."
    assert not (tmp_path / "demo").exists()


def test_a_repository_that_cant_be_set_up_says_so_with_gits_stderr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The one fake git: no real repository makes `git init` fail where the demo runs it."""
    bin_folder = tmp_path / "bin"
    bin_folder.mkdir()
    fake_git = bin_folder / "git"
    fake_git.write_text("#!/bin/sh\necho 'fatal: no way' >&2\nexit 128\n", encoding="utf-8")
    fake_git.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_folder))
    recorder = Recorder()

    with pytest.raises(ReceiptsError) as raised:
        play([make_run("--version")], tmp_path / "demo", recorder)

    assert raised.value.message == (
        "The demo couldn't set up its repository: git init exited with 128."
    )
    assert raised.value.hint == "fatal: no way"
    assert recorder.events == []
