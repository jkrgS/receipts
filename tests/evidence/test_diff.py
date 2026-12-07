from datetime import UTC, datetime

import pytest

from receipts.evidence._diff import parse_log
from receipts.evidence.git import Commit

SHA = "a" * 40


def record(body: str, sha: str = SHA) -> str:
    return f"\x1e{sha}\x1f2026-12-07T10:00:00+00:00\x1fsubject\n\n{body}"


def parse(output: str) -> list[tuple[str, list[int]]]:
    return [
        (change.path, sorted(change.added))
        for _, changes in parse_log(output)
        for change in changes
    ]


def test_an_empty_output_has_no_commits() -> None:
    assert list(parse_log("")) == []


def test_a_record_gives_the_commit_and_its_files() -> None:
    body = (
        "diff --git a/x.py b/x.py\nindex 1..2 100644\n--- a/x.py\n+++ b/x.py\n"
        "@@ -3 +3,2 @@\n+a\n+b\n"
    )

    ((commit, changes),) = parse_log(record(body))

    assert commit == Commit(SHA, datetime(2026, 12, 7, 10, tzinfo=UTC), "subject")
    assert [(change.path, change.added) for change in changes] == [("x.py", frozenset({3, 4}))]


@pytest.mark.parametrize(
    ("hunks", "expected"),
    [
        pytest.param("@@ -0,0 +1,3 @@\n", [1, 2, 3], id="added-file"),
        pytest.param("@@ -2 +2 @@\n", [2], id="count-defaults-to-one"),
        pytest.param("@@ -2,1 +2,0 @@\n", [], id="pure-deletion-adds-nothing"),
        pytest.param("@@ -1 +1 @@ def f():\n", [1], id="text-after-the-header-is-ignored"),
        pytest.param("@@ -1 +1 @@\n@@ -5,0 +9,2 @@\n", [1, 9, 10], id="two-hunks"),
    ],
)
def test_hunk_headers_give_the_added_lines(hunks: str, expected: list[int]) -> None:
    body = f"diff --git a/x.py b/x.py\n--- a/x.py\n+++ b/x.py\n{hunks}"

    assert parse(record(body)) == ([("x.py", expected)] if expected else [])


@pytest.mark.parametrize(
    ("plus_line", "expected"),
    [
        pytest.param("+++ b/my file.py\t", "my file.py", id="trailing-tab-after-a-space"),
        pytest.param('+++ "b/say\\"hi\\".py"', 'say"hi".py', id="quoted"),
        pytest.param('+++ "b/a\\tb.py"', "a\tb.py", id="quoted-escape"),
        pytest.param("+++ /dev/null", None, id="deleted-file"),
        pytest.param('+++ "b/broken\\xzz.py"', None, id="undecodable-quoted-path"),
        pytest.param('+++ "b/unterminated', None, id="unterminated-quote"),
        pytest.param("+++ c/other.py", None, id="unexpected-prefix"),
    ],
)
def test_the_plus_header_names_the_file(plus_line: str, expected: str | None) -> None:
    body = f"diff --git a/x b/x\n--- a/x\n{plus_line}\n@@ -0,0 +1 @@\n+one\n"

    assert parse(record(body)) == ([(expected, [1])] if expected else [])


def test_a_plus_line_in_a_hunk_is_not_a_file_header() -> None:
    body = "diff --git a/x.py b/x.py\n--- a/x.py\n+++ b/x.py\n@@ -0,0 +1,2 @@\n+one\n+++ b/y.py\n"

    assert parse(record(body)) == [("x.py", [1, 2])]


def test_a_separator_inside_a_diff_line_does_not_split_the_record() -> None:
    body = "diff --git a/x.py b/x.py\n--- a/x.py\n+++ b/x.py\n@@ -0,0 +1 @@\n+a\x1eb\n"

    assert len(list(parse_log(record(body)))) == 1
    assert parse(record(body)) == [("x.py", [1])]


def test_each_record_is_one_commit() -> None:
    first = record("", "a" * 40)
    second = record("diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -0,0 +1 @@\n+one\n", "b" * 40)

    commits = [(commit.sha, len(changes)) for commit, changes in parse_log(first + second)]

    assert commits == [("a" * 40, 0), ("b" * 40, 1)]


def test_a_sha256_commit_id_is_a_record() -> None:
    sha = "c" * 64
    body = "diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -0,0 +1 @@\n+one\n"

    commits = [(commit.sha, len(changes)) for commit, changes in parse_log(record(body, sha))]

    assert commits == [(sha, 1)]


@pytest.mark.parametrize("length", [39, 41, 63, 65])
def test_a_hex_run_of_another_length_is_not_a_record(length: int) -> None:
    assert list(parse_log(record("", "d" * length))) == []
