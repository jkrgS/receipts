from pathlib import Path

import pytest

from receipts.errors import ReceiptsError
from receipts.evidence.git import GitRepo
from tests.evidence.changes import read_changes
from tests.repos import TempRepo


def test_changes_lists_added_and_changed_lines_oldest_first(git_repo: TempRepo) -> None:
    git_repo.commit({"a.txt": "one\ntwo\nthree\n"}, "feat: first")
    git_repo.commit({"a.txt": "one\nTWO\nthree\nfour\n", "b.txt": "x\n"}, "feat: second")

    assert read_changes(git_repo) == [
        ("feat: first", [("a.txt", [1, 2, 3])]),
        ("feat: second", [("a.txt", [2, 4]), ("b.txt", [1])]),
    ]


def test_changes_reads_the_commit_without_its_author(git_repo: TempRepo) -> None:
    sha = git_repo.commit({"a.txt": "one\n"}, "feat: first")

    ((commit, _),) = GitRepo(git_repo.root).changes(None)

    assert commit.sha == sha
    assert commit.subject == "feat: first"
    assert commit.committed_at.tzinfo is not None


def test_changes_includes_the_root_commit_when_since_is_none(git_repo: TempRepo) -> None:
    git_repo.commit({"a.txt": "one\n"}, "feat: root")

    assert read_changes(git_repo) == [("feat: root", [("a.txt", [1])])]


def test_changes_starts_after_the_commit_it_is_given(git_repo: TempRepo) -> None:
    first = git_repo.commit({"a.txt": "one\n"}, "feat: first")
    git_repo.commit({"b.txt": "two\n"}, "feat: second")

    assert read_changes(git_repo, first) == [("feat: second", [("b.txt", [1])])]


def test_changes_is_empty_after_the_newest_commit(git_repo: TempRepo) -> None:
    head = git_repo.commit({"a.txt": "one\n"}, "feat: first")

    assert read_changes(git_repo, head) == []


def test_an_empty_commit_yields_no_changes(git_repo: TempRepo) -> None:
    git_repo.commit({"a.txt": "one\n"}, "feat: first")
    git_repo.git("commit", "--allow-empty", "--message", "chore: nothing")

    assert read_changes(git_repo)[1] == ("chore: nothing", [])


def test_a_commit_that_only_deletes_files_yields_no_changes(git_repo: TempRepo) -> None:
    git_repo.commit({"a.txt": "one\n", "b.txt": "two\n"}, "feat: two files")
    git_repo.git("rm", "a.txt", "b.txt")
    git_repo.git("commit", "--message", "chore: remove both")

    assert read_changes(git_repo)[1] == ("chore: remove both", [])


def test_a_binary_file_adds_no_lines(git_repo: TempRepo) -> None:
    (git_repo.root / "data.bin").write_bytes(b"\x00\x01\x02\x03")
    (git_repo.root / "a.txt").write_text("one\n", encoding="utf-8")
    git_repo.git("add", "--all")
    git_repo.git("commit", "--message", "feat: data")

    assert read_changes(git_repo) == [("feat: data", [("a.txt", [1])])]


def test_a_line_that_is_not_utf8_does_not_stop_the_scan(git_repo: TempRepo) -> None:
    (git_repo.root / "old.txt").write_bytes(b"caf\xe9\nok\n")
    git_repo.git("add", "--all")
    git_repo.git("commit", "--message", "feat: latin-1")

    assert read_changes(git_repo) == [("feat: latin-1", [("old.txt", [1, 2])])]


def test_a_merge_commit_is_skipped_but_the_commits_it_merges_are_read(git_repo: TempRepo) -> None:
    git_repo.commit({"a.txt": "one\n"}, "feat: base")
    git_repo.git("checkout", "-b", "topic")
    git_repo.commit({"b.txt": "two\n"}, "feat: topic")
    git_repo.git("checkout", "main")
    git_repo.commit({"c.txt": "three\n"}, "feat: main")
    git_repo.git("merge", "--no-ff", "--message", "chore: merge", "topic")

    subjects = [subject for subject, _ in read_changes(git_repo)]

    assert sorted(subjects) == ["feat: base", "feat: main", "feat: topic"]


def test_changes_ignores_the_diff_prefix_config(git_repo: TempRepo) -> None:
    git_repo.git("config", "diff.noprefix", "true")
    git_repo.commit({"a.txt": "one\n"}, "feat: first")

    assert read_changes(git_repo) == [("feat: first", [("a.txt", [1])])]


def test_changes_keeps_the_root_commit_when_the_config_hides_it(git_repo: TempRepo) -> None:
    git_repo.git("config", "log.showRoot", "false")
    git_repo.commit({"a.txt": "one\n"}, "feat: root")

    assert read_changes(git_repo) == [("feat: root", [("a.txt", [1])])]


def test_changes_counts_the_lines_of_the_blob_not_of_its_textconv(git_repo: TempRepo) -> None:
    git_repo.git("config", "diff.skipfirst.textconv", "sed 1d")
    git_repo.commit({".gitattributes": "*.txt diff=skipfirst\n", "a.txt": "x\ny\nz\n"}, "feat: a")

    assert read_changes(git_repo) == [
        ("feat: a", [(".gitattributes", [1]), ("a.txt", [1, 2, 3])]),
    ]


def test_a_failing_git_becomes_a_receipts_error(git_repo: TempRepo) -> None:
    git_repo.commit({"a.txt": "one\n"}, "feat: first")

    with pytest.raises(ReceiptsError) as failure:
        GitRepo(git_repo.root).changes("0" * 40)

    assert failure.value.message.startswith("git log failed: ")


def test_git_stderr_goes_through_mask_home(
    git_repo: TempRepo, home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GIT_DIR", str(home / "missing"))

    with pytest.raises(ReceiptsError) as failure:
        GitRepo(git_repo.root).changes(None)

    assert "~/missing" in failure.value.message
    assert str(home) not in failure.value.message


def test_changes_before_the_first_commit_is_an_error(git_repo: TempRepo) -> None:
    with pytest.raises(ReceiptsError, match="git log failed"):
        GitRepo(git_repo.root).changes(None)
