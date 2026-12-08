import tempfile
from pathlib import Path

import pytest

from receipts.domain.demo import DemoStep
from receipts.errors import ReceiptsError, format_path
from receipts.service.demo import run_demo
from tests.service.demos import Recorder, make_commit, make_run, play

VERSION = make_run("--version")


def test_the_sandbox_has_a_home_and_a_repository_with_mayas_identity(tmp_path: Path) -> None:
    folder = play([VERSION], tmp_path / "new" / "demo")

    assert folder == tmp_path / "new" / "demo"
    assert (folder / "home").is_dir()
    assert (folder / "repo" / ".git").is_dir()
    config = (folder / "repo" / ".git" / "config").read_text(encoding="utf-8")
    assert "name = Maya" in config
    assert "email = maya@example.com" in config


def test_an_empty_folder_is_used(tmp_path: Path) -> None:
    (tmp_path / "demo").mkdir()

    assert play([VERSION], tmp_path / "demo") == tmp_path / "demo"


def test_a_relative_folder_is_resolved_before_the_children_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)

    assert play([make_run("--version")], Path("demo")) == tmp_path.resolve() / "demo"


def test_no_folder_makes_a_temporary_one(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # `tempfile` reads TMPDIR once, so the setting is changed where it was kept.
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    recorder = Recorder()

    folder = run_demo([VERSION], None, no_llm=True, show=recorder.show, wait=recorder.wait)

    assert folder.parent == tmp_path
    assert folder.name.startswith("receipts-demo-")
    assert (folder / "repo" / ".git").is_dir()


@pytest.mark.parametrize("kind", ["a file inside", "a file in place of the folder"])
def test_a_folder_that_isnt_empty_is_refused_and_left_alone(tmp_path: Path, kind: str) -> None:
    folder = tmp_path / "demo"
    if kind == "a file inside":
        folder.mkdir()
        (folder / "notes.txt").write_text("mine", encoding="utf-8")
    else:
        folder.write_text("mine", encoding="utf-8")
    recorder = Recorder()

    with pytest.raises(ReceiptsError) as raised:
        play([VERSION], folder, recorder)

    assert raised.value.message == f"{format_path(folder)} isn't empty."
    assert raised.value.hint == "Pass --dir with a new or empty folder."
    assert recorder.events == []
    assert sorted(path.name for path in tmp_path.iterdir()) == ["demo"]
    assert folder.is_file() or [path.name for path in folder.iterdir()] == ["notes.txt"]


def test_it_shows_each_say_and_command_and_waits_before_every_step_after_the_first(
    tmp_path: Path,
) -> None:
    recorder = Recorder()
    script = [
        make_run("--version", say="One."),
        make_commit("a.txt", "a\n", "Add a b", say="Two."),
        make_run("--version", env={"A": "1", "B": "two"}),
    ]

    play(script, tmp_path / "demo", recorder)

    assert recorder.events == [
        "# One.",
        "$ receipts --version",
        "<wait>",
        "# Two.",
        "$ git commit -m 'Add a b'",
        "<wait>",
        "$ A=1 B=two receipts --version",
    ]


def test_a_step_for_the_model_is_skipped_under_no_llm_and_wait_follows_the_steps_that_ran(
    tmp_path: Path,
) -> None:
    script = [
        VERSION,
        DemoStep("Model.", {}, True, ("--version",), None, ()),
        VERSION,
        DemoStep(None, {}, True, ("--version",), None, ()),
    ]
    recorder = Recorder()

    play(script, tmp_path / "skip", recorder)

    assert recorder.events == ["$ receipts --version", "<wait>", "$ receipts --version"]

    recorder = Recorder()

    play(script, tmp_path / "all", recorder, no_llm=False)

    assert recorder.events.count("<wait>") == 3
    assert "# Model." in recorder.events


def test_the_first_step_waits_for_nothing_even_when_the_model_skips_it(tmp_path: Path) -> None:
    script = [DemoStep(None, {}, True, ("--version",), None, ()), VERSION]
    recorder = Recorder()

    play(script, tmp_path / "demo", recorder)

    assert recorder.events == ["$ receipts --version"]
