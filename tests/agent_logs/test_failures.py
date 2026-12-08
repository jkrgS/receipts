"""Each failure ends the run with one `agent-logs:` line on stderr and exit 1, never a traceback."""

from pathlib import Path

import pytest

from scripts.agent_logs.__main__ import ListPaths, main, run
from scripts.agent_logs.export import run_opencode
from tests.agent_logs.fakes import export, fake_exporter, slice_exports, user


@pytest.fixture
def paths(tmp_path: Path) -> ListPaths:
    folder = tmp_path / "info"
    folder.mkdir()
    for name in ("denylist", "agent-logs-keep", "agent-logs-cut"):
        (folder / name).touch()
    return ListPaths.in_folder(folder)


def _fails(
    capsys: pytest.CaptureFixture[str], reason: str, code: int, out: Path | None = None
) -> None:
    assert code == 1
    assert capsys.readouterr().err == f"agent-logs: {reason}\n"
    assert out is None or not out.exists()


def test_a_missing_git_ends_the_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.chdir(tmp_path)

    _fails(capsys, "git was not found", main(["ses_root"]))


def test_a_missing_opencode_ends_the_run(
    paths: ListPaths,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    out = tmp_path / "logs"

    _fails(capsys, "opencode was not found", run(["ses_root"], out, run_opencode, paths, "x"), out)


def test_an_export_that_is_not_utf8_ends_the_run(
    paths: ListPaths,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    script = tmp_path / "opencode"
    script.write_text("#!/bin/sh\nprintf '\\377'\n", encoding="utf-8")
    script.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))
    out = tmp_path / "logs"

    code = run(["ses_root"], out, run_opencode, paths, "x")

    _fails(capsys, "ses_root: the export is not UTF-8", code, out)


@pytest.mark.parametrize(
    ("output", "reason"),
    [
        ("{not json", "ses_root: the export is not valid JSON"),
        (
            '{"info": {}, "messages": []}',
            "ses_root: the export is not shaped like a session (info.id is not text)",
        ),
    ],
)
def test_an_export_that_is_not_a_session_ends_the_run_naming_it(
    output: str,
    reason: str,
    paths: ListPaths,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = tmp_path / "logs"

    _fails(capsys, reason, run(["ses_root"], out, lambda _: output, paths, "x"), out)


@pytest.mark.parametrize(
    ("which", "reason"),
    [
        ("agent-logs-keep", "cannot read agent-logs-keep (IsADirectoryError)"),
        ("agent-logs-cut", "cannot read agent-logs-cut (UnicodeDecodeError)"),
        ("denylist", "cannot read denylist (UnicodeDecodeError)"),
    ],
)
def test_a_list_that_cannot_be_read_ends_the_run(
    which: str,
    reason: str,
    paths: ListPaths,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    target = paths.denylist.parent / which
    target.unlink()
    if which == "agent-logs-keep":
        target.mkdir()
    else:
        target.write_bytes(b"\xff\xfe")
    out = tmp_path / "logs"

    code = run(["ses_root"], out, fake_exporter(*slice_exports()), paths, "x")

    _fails(capsys, reason, code, out)


def test_a_write_that_fails_ends_the_run(
    paths: ListPaths, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "logs"
    out.write_text("a file, not a folder", encoding="utf-8")

    code = run(["ses_root"], out, fake_exporter(*slice_exports()), paths, "x")

    _fails(capsys, "cannot write the transcripts (FileExistsError)", code)
    assert out.read_text(encoding="utf-8") == "a file, not a folder"


def test_a_text_that_cannot_be_encoded_ends_the_run_before_anything_is_removed(
    paths: ListPaths, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "logs"
    out.mkdir()
    (out / "01-earlier.md").write_text("earlier", encoding="utf-8")
    exports = [export("ses_root", user("msg_u", "lone \ud800 surrogate"), parent="ses_x")]

    code = run(["ses_root"], out, fake_exporter(*exports), paths, "x")

    _fails(capsys, "cannot write the transcripts (UnicodeEncodeError)", code)
    assert (out / "01-earlier.md").read_text(encoding="utf-8") == "earlier"


@pytest.mark.usefixtures("git_repo_in_cwd")
def test_an_account_name_that_cannot_be_found_ends_the_run(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def no_account() -> str:
        raise OSError("no such user")

    monkeypatch.setattr("scripts.agent_logs.__main__.getpass.getuser", no_account)

    _fails(capsys, "cannot find the account name", main(["ses_root"]))
