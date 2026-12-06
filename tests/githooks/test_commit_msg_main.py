"""The two ways to run commit_msg.py: as git's hook on one message file, and over a range."""

import pytest

from scripts.githooks.commit_msg import main
from tests.conftest import TempRepo

WORKLOG_TEXT = "# Log\n\n### D1. First\n\n### D4. Fourth\n"


def _stage_worklog(repo: TempRepo, text: str = WORKLOG_TEXT) -> None:
    """Write the work log into the repository and stage it."""
    (repo.root / ".worklog").mkdir()
    (repo.root / ".worklog" / "README.md").write_text(text, encoding="utf-8")
    repo.git("add", ".worklog/README.md")


def _write_message_file(repo: TempRepo, text: str) -> str:
    """Write a commit message file and return its path."""
    path = repo.root / "COMMIT_EDITMSG"
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_the_hook_accepts_a_good_message(
    git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(git_repo.root)
    _stage_worklog(git_repo)

    assert main([_write_message_file(git_repo, "feat: x\n\nDecision: D1\n")]) == 0
    assert capsys.readouterr().err == ""


def test_the_hook_reads_the_staged_worklog(
    git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(git_repo.root)
    (git_repo.root / ".worklog").mkdir()
    (git_repo.root / ".worklog" / "README.md").write_text(WORKLOG_TEXT, encoding="utf-8")

    assert main([_write_message_file(git_repo, "feat: x\n\nDecision: D1\n")]) == 1
    assert "commit-msg: D1 is not logged in .worklog/README.md" in capsys.readouterr().err


def test_the_hook_without_a_worklog_rejects_decisions(
    git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(git_repo.root)

    assert main([_write_message_file(git_repo, "feat: x\n\nDecision: D1\n")]) == 1
    assert "D1 is not logged" in capsys.readouterr().err


def test_the_hook_prints_each_problem_and_the_hint(
    git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(git_repo.root)

    assert main([_write_message_file(git_repo, "wip: x\n# comment\n")]) == 1

    assert capsys.readouterr().err.splitlines() == [
        "commit-msg: type 'wip' is not allowed; use one of "
        "build, chore, ci, docs, feat, fix, perf, refactor, test",
        "commit-msg: Your message is in .git/COMMIT_EDITMSG: "
        "fix it and run git commit -e -F .git/COMMIT_EDITMSG",
    ]


def test_the_hook_passes_a_message_that_is_empty_after_cleaning(
    git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(git_repo.root)

    assert main([_write_message_file(git_repo, "# Please enter a message\n")]) == 0
    assert capsys.readouterr().err == ""


def test_range_mode_checks_each_commit_against_its_own_worklog(
    git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(git_repo.root)
    git_repo.commit({"a.txt": "a"}, "chore: start")
    early = git_repo.commit({"b.txt": "b"}, "feat: names a decision early\n\nDecision: D1")
    git_repo.commit({".worklog/README.md": "### D1. First\n"}, "docs(worklog): log D1")
    capsys.readouterr()

    assert main(["--range", "HEAD"]) == 1

    err = capsys.readouterr().err
    assert err.splitlines()[0] == f"commit-msg: {early[:7]}: D1 is not logged in .worklog/README.md"
    assert len(err.splitlines()) == 1


def test_range_mode_reports_how_many_commits_passed(
    git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(git_repo.root)
    git_repo.commit({".worklog/README.md": "### D1. First\n"}, "docs(worklog): log D1")
    base = git_repo.git("rev-parse", "HEAD").stdout.strip()
    git_repo.commit({"a.txt": "a"}, "feat: use it\n\nDecision: D1")
    git_repo.commit({"b.txt": "b"}, "fix: another")

    assert main(["--range", f"{base}..HEAD"]) == 0

    assert capsys.readouterr().out == "commit-msg: checked 2 commits\n"


def test_range_mode_fails_when_git_cannot_list_the_range(
    git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(git_repo.root)
    git_repo.commit({"a.txt": "a"}, "chore: start")

    assert main(["--range", f"{'0' * 39}1..HEAD"]) == 1

    assert capsys.readouterr().err.startswith("commit-msg: git rev-list failed")


@pytest.mark.parametrize(
    "argv",
    [
        pytest.param([], id="no-arguments"),
        pytest.param(["--range"], id="range-without-revs"),
        pytest.param(["--bogus"], id="unknown-option"),
        pytest.param(["a", "b"], id="two-positionals"),
        pytest.param(["--range", "HEAD", "extra"], id="range-with-extra"),
    ],
)
def test_wrong_arguments_print_the_usage(
    argv: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(argv) == 2
    assert capsys.readouterr().err == "usage: commit_msg.py MSG_FILE | --range REVS\n"


def test_range_mode_lists_problems_from_the_oldest_commit_first(
    git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(git_repo.root)
    base = git_repo.commit({"a.txt": "a"}, "chore: start")
    shas = [git_repo.commit({f"{n}.txt": n}, f"bad subject {n}") for n in "123"]

    assert main(["--range", f"{base}..HEAD"]) == 1

    assert [line.split(":")[1].strip() for line in capsys.readouterr().err.splitlines()] == [
        sha[:7] for sha in shas
    ]


def test_range_mode_skips_merge_commits(
    git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(git_repo.root)
    base = git_repo.commit({"a.txt": "a"}, "chore: start")
    git_repo.git("checkout", "--quiet", "-b", "side")
    side = git_repo.commit({"b.txt": "b"}, "bad side commit")
    git_repo.git("checkout", "--quiet", "main")
    git_repo.commit({"c.txt": "c"}, "fix: on main")
    git_repo.git("merge", "--no-ff", "--message", "Merged the side branch", "side")
    merge = git_repo.git("rev-parse", "HEAD").stdout.strip()

    assert main(["--range", f"{base}..HEAD"]) == 1

    err = capsys.readouterr().err
    assert f"commit-msg: {side[:7]}: the first line must look like" in err
    assert merge[:7] not in err
    assert len(err.splitlines()) == 1
