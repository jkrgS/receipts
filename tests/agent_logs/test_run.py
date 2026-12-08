"""The whole run, with a fake exporter and fake lists: what it writes, and when it does not."""

from pathlib import Path

import pytest

from scripts.agent_logs.__main__ import ListPaths, run
from tests.agent_logs.fakes import export, fake_exporter, slice_exports, user


@pytest.fixture
def paths(tmp_path: Path) -> ListPaths:
    folder = tmp_path / "info"
    folder.mkdir()
    (folder / "denylist").write_text("Quillfeather\n", encoding="utf-8")
    (folder / "agent-logs-keep").touch()
    (folder / "agent-logs-cut").touch()
    return ListPaths.in_folder(folder)


def _run(
    paths: ListPaths, out: Path, exports: list[str] | None = None, account: str = "maya"
) -> int:
    return run(["ses_root"], out, fake_exporter(*(exports or slice_exports())), paths, account)


def _files(out: Path) -> dict[str, str]:
    return {path.name: path.read_text(encoding="utf-8") for path in sorted(out.iterdir())}


def test_a_run_writes_a_transcript_for_each_session_and_the_index(
    paths: ListPaths, tmp_path: Path
) -> None:
    out = tmp_path / "logs"

    assert _run(paths, out) == 0

    files = _files(out)
    assert list(files) == ["01-build-the-slice.md", "02-write-it.md", "sessions.md"]
    assert files["01-build-the-slice.md"].splitlines()[:4] == [
        "# Build the slice",
        "",
        "plan · anthropic/claude-opus-5-5 · 2025-12-08 09:45 UTC · parent: none",
        "",
    ]
    assert "parent: 01-build-the-slice.md" in files["02-write-it.md"]
    assert "| 02 | [Write it](02-write-it.md) | build |" in files["sessions.md"]


def test_the_lists_decide_what_the_transcripts_show(paths: ListPaths, tmp_path: Path) -> None:
    paths.keep.write_text("# the first exchange\nmsg_u1\n", encoding="utf-8")
    paths.cut.write_text("msg_a2\ntoolu_t1\n", encoding="utf-8")

    assert _run(paths, tmp_path / "logs") == 0

    files = _files(tmp_path / "logs")
    assert "> Please build it" in files["01-build-the-slice.md"]
    assert "→ `task`" not in files["01-build-the-slice.md"]
    assert "Written." not in files["02-write-it.md"]
    assert "Delegating." not in files["01-build-the-slice.md"]


def test_an_earlier_runs_files_go_and_everything_else_stays(
    paths: ListPaths, tmp_path: Path
) -> None:
    out = tmp_path / "logs"
    out.mkdir()
    for name in ("01-old-title.md", "07-another.md", "sessions.md", "README.md", "notes.txt"):
        (out / name).write_text("earlier", encoding="utf-8")

    assert _run(paths, out) == 0

    files = _files(out)
    assert sorted(files) == [
        "01-build-the-slice.md",
        "02-write-it.md",
        "README.md",
        "notes.txt",
        "sessions.md",
    ]
    assert files["README.md"] == files["notes.txt"] == "earlier"


@pytest.mark.parametrize("which", ["keep", "cut"])
def test_an_id_that_no_session_holds_stops_the_run_naming_it(
    which: str, paths: ListPaths, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    getattr(paths, which).write_text("msg_u1\nmsg_typo\n", encoding="utf-8")

    assert _run(paths, tmp_path / "logs") == 1

    assert capsys.readouterr().err == "agent-logs: msg_typo is listed, but no session holds it\n"
    assert not (tmp_path / "logs").exists()


@pytest.mark.parametrize("which", ["denylist", "agent-logs-keep", "agent-logs-cut"])
def test_a_missing_list_stops_the_run_naming_it(
    which: str, paths: ListPaths, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (paths.denylist.parent / which).unlink()

    assert _run(paths, tmp_path / "logs") == 1

    assert capsys.readouterr().err == (
        f"agent-logs: there is no {which} in git's info folder: "
        "create it, empty if it holds nothing\n"
    )
    assert not (tmp_path / "logs").exists()


def test_empty_lists_are_fine(paths: ListPaths, tmp_path: Path) -> None:
    paths.denylist.write_text("", encoding="utf-8")

    assert _run(paths, tmp_path / "logs") == 0


def test_a_session_that_cannot_be_exported_stops_the_run(
    paths: ListPaths, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(["ses_gone"], tmp_path / "logs", fake_exporter(), paths, "maya") == 1

    assert "ses_gone" in capsys.readouterr().err
    assert not (tmp_path / "logs").exists()


def test_a_title_is_scrubbed_before_it_names_the_file(paths: ListPaths, tmp_path: Path) -> None:
    exports = slice_exports("Ask  Quillfeather about maya\nand more")

    assert _run(paths, tmp_path / "logs", exports) == 0

    files = _files(tmp_path / "logs")
    assert "01-ask-private-about-user-and-more.md" in files
    assert files["01-ask-private-about-user-and-more.md"].startswith(
        "# Ask [private] about <user> and more\n"
    )


def test_a_session_with_no_title_is_untitled_and_with_no_answer_has_an_unknown_agent(
    paths: ListPaths, tmp_path: Path
) -> None:
    exports = [export("ses_root", title="", created=1_765_187_100_000)]

    assert _run(paths, tmp_path / "logs", exports) == 0

    files = _files(tmp_path / "logs")
    assert list(files) == ["01-untitled-session.md", "sessions.md"]
    assert files["01-untitled-session.md"].splitlines()[:3] == [
        "# Untitled session",
        "",
        "unknown · unknown · 2025-12-08 09:45 UTC · parent: none",
    ]


def test_the_check_refuses_the_account_name_in_another_case_than_the_marker(
    paths: ListPaths, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    exports = slice_exports()
    exports[1] = export("ses_sub", user("msg_u2", "a USER"), parent="ses_root", title="Write it")

    assert _run(paths, tmp_path / "logs", exports, account="USER") == 1

    assert capsys.readouterr().err.splitlines() == [
        "agent-logs: ses_sub: account name",
        "agent-logs: nothing was written",
    ]
    assert not (tmp_path / "logs").exists()


def test_the_check_writes_nothing_and_names_the_session_not_the_text(
    paths: ListPaths, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "logs"
    out.mkdir()
    (out / "01-old.md").write_text("earlier", encoding="utf-8")
    paths.denylist.write_text("priv\n", encoding="utf-8")
    exports = slice_exports()
    exports[1] = export(
        "ses_sub", user("msg_u2", "a private matter"), parent="ses_root", title="Write it"
    )

    assert _run(paths, out, exports) == 1

    assert capsys.readouterr().err.splitlines() == [
        "agent-logs: ses_sub: denylisted name",
        "agent-logs: nothing was written",
    ]
    assert _files(out) == {"01-old.md": "earlier"}
