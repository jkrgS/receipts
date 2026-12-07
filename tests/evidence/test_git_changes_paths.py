import pytest

from tests.evidence.changes import read_changes
from tests.repos import TempRepo


@pytest.mark.parametrize(
    "name",
    [
        pytest.param("my file.py", id="space"),
        pytest.param('say"hi".py', id="double-quote"),
        pytest.param("caf\u00e9.py", id="non-ascii"),
        pytest.param("tab\tname.py", id="tab"),
        pytest.param("dir with space/inner file.py", id="space-in-folder"),
    ],
)
def test_changes_names_awkward_paths_as_they_are(git_repo: TempRepo, name: str) -> None:
    git_repo.commit({name: "one\ntwo\n"}, "feat: awkward")

    assert read_changes(git_repo) == [("feat: awkward", [(name, [1, 2])])]


def test_a_pure_rename_adds_no_lines(git_repo: TempRepo) -> None:
    git_repo.git("config", "diff.renames", "false")
    git_repo.commit({"old.py": "".join(f"line {n}\n" for n in range(10))}, "feat: old")
    git_repo.git("mv", "old.py", "new.py")
    git_repo.git("commit", "--message", "refactor: move")

    assert read_changes(git_repo)[1] == ("refactor: move", [])


def test_a_renamed_and_edited_file_adds_only_its_edited_lines(git_repo: TempRepo) -> None:
    git_repo.git("config", "diff.renames", "false")
    text = "".join(f"line {n}\n" for n in range(10))
    git_repo.commit({"old.py": text}, "feat: old")
    git_repo.git("mv", "old.py", "new.py")
    (git_repo.root / "new.py").write_text(text.replace("line 4\n", "line four\n"), encoding="utf-8")
    git_repo.git("commit", "--all", "--message", "refactor: move and edit")

    assert read_changes(git_repo)[1] == ("refactor: move and edit", [("new.py", [5])])


def test_an_added_line_that_starts_with_two_pluses_is_still_an_added_line(
    git_repo: TempRepo,
) -> None:
    git_repo.commit({"a.txt": "one\n++ two\nthree\n"}, "feat: pluses")
    git_repo.commit({"a.txt": "one\n++ two\nthree\n++ four\n"}, "feat: more pluses")

    assert read_changes(git_repo) == [
        ("feat: pluses", [("a.txt", [1, 2, 3])]),
        ("feat: more pluses", [("a.txt", [4])]),
    ]


def test_an_added_line_that_looks_like_a_file_header_names_no_file(git_repo: TempRepo) -> None:
    git_repo.commit({"a.txt": "one\n++ b/other.py\n"}, "feat: header lookalike")

    assert read_changes(git_repo) == [("feat: header lookalike", [("a.txt", [1, 2])])]
