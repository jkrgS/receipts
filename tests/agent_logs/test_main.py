"""The command line, which finds the lists in git's folder, and the check's own patterns."""

import pytest

from scripts.agent_logs.__main__ import INDEX, Output, find_problems, main
from scripts.agent_logs.scrub import build_rules
from tests.agent_logs.fakes import fake_exporter, slice_exports
from tests.repos import TempRepo

AT = "@"


def _write_lists(repo: TempRepo, keep: str = "") -> None:
    """Write the three lists, as git's info folder holds them, into the temporary repository."""
    info = repo.root / ".git" / "info"
    info.mkdir(exist_ok=True)
    (info / "denylist").write_text("", encoding="utf-8")
    (info / "agent-logs-keep").write_text(keep, encoding="utf-8")
    (info / "agent-logs-cut").write_text("", encoding="utf-8")


def test_the_check_reads_the_file_names_and_every_kind_of_pattern() -> None:
    rules = build_rules("", ["quillfeather"])
    leaks = f"mail bob{AT}corp.io"
    outputs = [Output("ses_a", "01-quillfeather.md", leaks), Output("the index", INDEX, "fine")]

    assert find_problems(outputs, rules) == ["ses_a: email", "ses_a: denylisted name"]


def test_main_runs_in_the_repository_with_the_lists_in_its_git_folder(
    git_repo_in_cwd: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_lists(git_repo_in_cwd, keep="msg_u1\n")
    monkeypatch.setattr("scripts.agent_logs.__main__.run_opencode", fake_exporter(*slice_exports()))
    monkeypatch.setattr("scripts.agent_logs.__main__.getpass.getuser", lambda: "maya")

    assert main(["--out", "logs", "ses_root"]) == 0

    transcript = (git_repo_in_cwd.root / "logs" / "01-build-the-slice.md").read_text("utf-8")
    assert "> Please build it" in transcript


@pytest.mark.usefixtures("plain_folder_in_cwd")
def test_main_outside_a_repository_stops(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["ses_root"]) == 1
    assert capsys.readouterr().err == "agent-logs: this is not inside a git repository\n"


def test_the_folder_defaults_to_agent_logs(
    git_repo_in_cwd: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_lists(git_repo_in_cwd)
    monkeypatch.setattr("scripts.agent_logs.__main__.run_opencode", fake_exporter(*slice_exports()))
    monkeypatch.setattr("scripts.agent_logs.__main__.getpass.getuser", lambda: "maya")

    assert main(["ses_root"]) == 0

    assert (git_repo_in_cwd.root / "agent-logs" / "sessions.md").is_file()
