from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.errors import ReceiptsError, format_path
from receipts.service.session import Session
from tests.cli.runner import plain_lines, run_cli, squash
from tests.examiner.samples import make_verdict
from tests.practice import UTIL
from tests.repos import TempRepo
from tests.service.examining import fake_popen, use_examiner
from tests.service.repos import link_practice

RECEIPT = "receipts: receipt for Typed functions and modules (Python 1)"
BACKGROUND = "receipts: exams run in the background; receipts status shows them."


def test_the_hook_prints_one_line_per_receipt_and_that_the_exam_runs_in_the_background(
    committed: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = committed
    started = fake_popen(monkeypatch)

    result = run_cli(home, "verify", "--hook")

    assert result.exit_code == 0
    assert (plain_lines(result.stdout), plain_lines(result.stderr)) == ([RECEIPT, BACKGROUND], [])
    [process] = started
    assert process.command[-3:] == ["exam", "--pending", "--quiet"]


def test_the_hook_keeps_each_line_whole_on_a_narrow_terminal(
    committed: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = committed
    fake_popen(monkeypatch)

    result = run_cli(home, "verify", "--hook", columns=20)

    assert plain_lines(result.stdout) == [RECEIPT, BACKGROUND]


def test_the_hook_runs_no_exam_inline_so_the_receipt_waits(
    committed: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = committed
    script = use_examiner(monkeypatch, make_verdict("pass"))
    fake_popen(monkeypatch)

    run_cli(home, "verify", "--hook")

    assert script.calls == 0
    assert "Pending exams: 1" in squash(run_cli(home, "status").stdout)


def test_the_hook_with_exams_off_prints_the_receipt_and_starts_nothing(
    committed: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = committed
    monkeypatch.setenv("RECEIPTS_EXAM_MODE", "off")
    started = fake_popen(monkeypatch)

    result = run_cli(home, "verify", "--hook")

    assert (plain_lines(result.stdout), started) == ([RECEIPT], [])


def test_the_hook_with_no_exam_prints_only_the_receipt(
    committed: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = committed
    started = fake_popen(monkeypatch)

    result = run_cli(home, "verify", "--hook", "--no-exam")

    assert (plain_lines(result.stdout), started) == ([RECEIPT], [])


def test_the_hook_prints_nothing_when_a_commit_earns_no_receipt(
    committed: tuple[Path, str], git_repo_in_cwd: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = committed
    run_cli(home, "verify", "--no-exam")
    git_repo_in_cwd.commit({"notes.md": "# Notes\n"}, "Add notes")
    started = fake_popen(monkeypatch)

    result = run_cli(home, "verify", "--hook")

    assert result.exit_code == 0
    assert (plain_lines(result.stdout), plain_lines(result.stderr), started) == ([], [], [])


def test_the_hook_prints_nothing_in_a_repository_with_no_commits(
    session: Session, stored_maya: Profile, git_repo_in_cwd: TempRepo, tmp_path: Path
) -> None:
    link_practice(session, stored_maya, git_repo_in_cwd)

    result = run_cli(tmp_path, "verify", "--hook")

    assert result.exit_code == 0
    assert (plain_lines(result.stdout), plain_lines(result.stderr)) == ([], [])


@pytest.mark.usefixtures("stored_maya")
def test_a_failure_in_the_hook_is_one_line_on_stderr_with_no_hint_and_exit_0(
    tmp_path: Path, git_repo_in_cwd: TempRepo
) -> None:
    git_repo_in_cwd.commit({"app/util.py": UTIL}, "Add util")

    result = run_cli(tmp_path, "verify", "--hook", columns=20)

    root = format_path(git_repo_in_cwd.root.resolve())
    assert result.exit_code == 0
    assert plain_lines(result.stdout) == []
    assert plain_lines(result.stderr) == [f"receipts: {root} is not linked to maya."]


def test_an_unexpected_failure_in_the_hook_names_only_its_type_and_exits_0(
    committed: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = committed

    def explode(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("secret detail")

    monkeypatch.setattr("receipts.service.verifying.verify", explode)

    result = run_cli(home, "verify", "--hook")

    assert result.exit_code == 0
    assert plain_lines(result.stderr) == ["receipts: unexpected failure (RuntimeError)."]


def test_a_failure_before_the_session_opens_is_a_hook_line_too(
    committed: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = committed
    monkeypatch.setenv("RECEIPTS_EXAM_MODE", "sometimes")

    result = run_cli(home, "verify", "--hook")

    assert result.exit_code == 0
    assert plain_lines(result.stdout) == []
    [line] = plain_lines(result.stderr)
    assert line.startswith("receipts: ")
    assert "RECEIPTS_EXAM_MODE" in line


@pytest.mark.usefixtures("stored_maya")
def test_debug_still_raises_in_the_hook(tmp_path: Path, git_repo_in_cwd: TempRepo) -> None:
    git_repo_in_cwd.commit({"app/util.py": UTIL}, "Add util")

    result = run_cli(tmp_path, "--debug", "verify", "--hook")

    assert result.exit_code == 1
    assert isinstance(result.exception, ReceiptsError)
