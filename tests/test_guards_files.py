"""The guards over a git repository: the files they read, the script, and the repository itself."""

import re
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.guards import find_problems, main, text_files
from tests.agent_logs.private import SECRETS
from tests.repos import TempRepo

ROOT = Path(__file__).parents[1]
WORKLOG = ".worklog/README.md"


def test_text_files_skips_a_binary_file_and_reads_a_non_utf8_one_with_replacements(
    git_repo: TempRepo,
) -> None:
    (git_repo.root / "bin.dat").write_bytes(b"a\x00b")
    (git_repo.root / "late.dat").write_bytes(b"a" * 8000 + b"\x00")
    (git_repo.root / "latin.txt").write_bytes(b"caf\xe9")

    files = text_files(git_repo.root)

    assert sorted(files) == ["late.dat", "latin.txt"]
    assert files["latin.txt"] == "caf\ufffd"


def test_text_files_lists_tracked_and_untracked_files_but_not_ignored_or_deleted_ones(
    git_repo: TempRepo,
) -> None:
    git_repo.commit({".gitignore": "*.log\n", "kept.txt": "k", "gone.txt": "g"}, "init")
    (git_repo.root / "gone.txt").unlink()
    (git_repo.root / "new.txt").write_text("n", encoding="utf-8")
    (git_repo.root / "x.log").write_text("l", encoding="utf-8")

    assert text_files(git_repo.root) == {".gitignore": "*.log\n", "kept.txt": "k", "new.txt": "n"}


def test_main_prints_the_count_when_nothing_is_wrong(
    git_repo_in_cwd: TempRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    git_repo_in_cwd.commit({"a.py": "x = 1\n", WORKLOG: "# Log\n" * 199}, "init")

    assert main() == 0
    assert capsys.readouterr().out == "guards: 2 files checked.\n"


def test_main_prints_each_problem_to_stderr_without_its_text(
    git_repo_in_cwd: TempRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    git_repo_in_cwd.commit({WORKLOG: "x\n" * 200, "a.py": f"k = '{SECRETS['aws']}'\n"}, "init")

    assert main() == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "guards: a.py:1: a secret\nguards: the work log has 200 lines; it must stay under 200\n"
    )


def test_main_works_from_a_subfolder_and_counts_a_work_log_without_a_last_newline(
    git_repo_in_cwd: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    git_repo_in_cwd.commit({"sub/a.py": "x\n", WORKLOG: "x\n" * 199 + "y"}, "init")
    monkeypatch.chdir(git_repo_in_cwd.root / "sub")

    assert main() == 0


def test_the_module_runs_as_a_script_from_the_repository_root() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "scripts.guards"],
        cwd=ROOT,
        capture_output=True,
        encoding="utf-8",
        check=False,
    )

    assert result.stderr == ""
    assert re.fullmatch(r"guards: \d+ files checked\.\n", result.stdout)


def test_the_repository_passes_its_own_guards() -> None:
    worklog = ROOT / WORKLOG

    assert find_problems(text_files(ROOT), worklog.read_bytes().count(b"\n")) == []
