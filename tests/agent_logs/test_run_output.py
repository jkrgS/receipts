"""What a run does to its folder, and what it prints."""

from pathlib import Path

import pytest

from scripts.agent_logs.__main__ import ListPaths, run
from tests.agent_logs.fakes import fake_exporter, make_lists, slice_exports


@pytest.fixture
def paths(tmp_path: Path) -> ListPaths:
    return make_lists(tmp_path)


def _run(paths: ListPaths, out: Path) -> int:
    return run(["ses_root"], out, fake_exporter(*slice_exports()), paths, "maya")


def test_an_earlier_runs_files_go_and_everything_else_stays(
    paths: ListPaths, tmp_path: Path
) -> None:
    out = tmp_path / "logs"
    out.mkdir()
    gone = ["01-old-title.md", "07-another.md", "100-old.md", "sessions.md"]
    kept = ["README.md", "notes.txt", "2026-notes.md", "7-short.md", "01-Upper.md", "01-a_b.md"]
    for name in [*gone, *kept]:
        (out / name).write_text("earlier", encoding="utf-8")

    assert _run(paths, out) == 0

    files = {path.name: path.read_text(encoding="utf-8") for path in out.iterdir()}
    assert sorted(files) == sorted(
        ["01-build-the-slice.md", "02-write-it.md", "sessions.md", *kept]
    )
    assert {files[name] for name in kept} == {"earlier"}


def test_a_folder_inside_the_home_folder_is_printed_with_a_tilde(
    paths: ListPaths, home: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(paths, home / "logs") == 0

    assert capsys.readouterr().out == "Wrote 2 transcripts to ~/logs.\n"


@pytest.mark.parametrize("folder", ["logs", "nested/logs"])
def test_any_other_folder_is_printed_as_given(
    folder: str,
    paths: ListPaths,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)

    assert _run(paths, Path(folder)) == 0

    assert capsys.readouterr().out == f"Wrote 2 transcripts to {folder}.\n"


def test_a_home_folder_that_cannot_be_found_leaves_the_folder_as_given(
    paths: ListPaths,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def no_home() -> Path:
        raise RuntimeError("could not determine home directory")

    monkeypatch.setattr(Path, "home", no_home)
    monkeypatch.chdir(tmp_path)

    assert _run(paths, Path("logs")) == 0

    assert capsys.readouterr().out == "Wrote 2 transcripts to logs.\n"


def test_the_home_folder_itself_is_a_tilde(
    paths: ListPaths, home: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(paths, home) == 0

    assert capsys.readouterr().out == "Wrote 2 transcripts to ~.\n"
