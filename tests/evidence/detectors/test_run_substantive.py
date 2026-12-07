import pytest

from receipts.domain.hits import Hit
from tests.evidence.detectors.cases import COMMIT, hits_in
from tests.evidence.detectors.hits import register_spans, register_whole_file

OLD_FUNCTION = "def f():\n    x = 1\n\n    # note\n    return x\n"
DOCSTRINGS = (
    '"""Module."""\n\n\n'
    "class A:\n"
    '    """Class."""\n\n'
    "    def f(self):\n"
    '        """One\n\n'
    '        two."""\n'
)


@pytest.mark.usefixtures("empty_registry")
def test_a_hit_carries_the_commit_the_match_and_the_excerpt() -> None:
    register_spans([(3, 4, "f")])

    hits = hits_in("app/a.py", "import os\n\ndef f():\n    return 1\n", {3, 4})

    assert hits == [
        Hit(
            "demo.spans",
            COMMIT.sha,
            COMMIT.committed_at,
            "app/a.py",
            3,
            4,
            "f",
            "def f():\n    return 1",
            (3, 4),
        )
    ]


@pytest.mark.usefixtures("empty_registry")
@pytest.mark.parametrize(
    ("path", "text", "added", "expected"),
    [
        pytest.param("a.py", OLD_FUNCTION, {3}, None, id="blank-line-in-old-code"),
        pytest.param("a.py", OLD_FUNCTION, {4}, None, id="comment-in-old-code"),
        pytest.param("a.py", OLD_FUNCTION, {3, 4}, None, id="blank-and-comment"),
        pytest.param("a.py", OLD_FUNCTION, {2}, (2,), id="code-line"),
        pytest.param("a.py", OLD_FUNCTION, {3, 5}, (3, 5), id="blank-kept-in-added-beside-code"),
        pytest.param("a.py", "x = 1  # note\n", {1}, (1,), id="comment-after-code"),
        pytest.param("a.py", "   \n\t\n", {1, 2}, None, id="whitespace-only-lines"),
        pytest.param("a.py", DOCSTRINGS, {1}, None, id="module-docstring"),
        pytest.param("a.py", DOCSTRINGS, {5}, None, id="class-docstring"),
        pytest.param("a.py", DOCSTRINGS, {8, 9, 10}, None, id="every-line-of-a-function-docstring"),
        pytest.param("a.py", DOCSTRINGS, {4, 5}, (4, 5), id="class-line-beside-its-docstring"),
        pytest.param(
            "a.py", "x = 1\nx\n'''text'''\n", {3}, (3,), id="string-that-is-not-a-docstring"
        ),
        pytest.param("a.sql", "-- note\nSELECT 1;\n", {1}, None, id="sql-comment"),
        pytest.param("a.sql", "-- note\nSELECT 1;\n", {1, 2}, (1, 2), id="sql-comment-and-code"),
        pytest.param("a.sql", "# not a sql comment\n", {1}, (1,), id="hash-in-sql"),
        pytest.param("a.py", "-- not a python comment\n", {1}, (1,), id="dashes-in-python"),
        pytest.param("ci.yml", "# note\n", {1}, None, id="yml-comment"),
        pytest.param("ci.yaml", "# note\n", {1}, None, id="yaml-comment"),
        pytest.param("pyproject.toml", "  # note\n", {1}, None, id="toml-comment-indented"),
        pytest.param("run.sh", "# note\n", {1}, None, id="shell-comment"),
        pytest.param(".gitignore", "# note\n", {1}, None, id="gitignore-comment"),
        pytest.param("Dockerfile", "# note\n", {1}, None, id="dockerfile-comment"),
        pytest.param("app.Dockerfile", "# note\n", {1}, None, id="named-dockerfile-comment"),
        pytest.param("notes.md", "# Heading\n", {1}, (1,), id="markdown-heading-counts"),
        pytest.param("notes.md", "\n\n", {1, 2}, None, id="markdown-blank-lines"),
        pytest.param("a.py", "x = 1\n", {9}, None, id="added-line-beyond-the-file"),
        pytest.param("a.py", "x = 1\n", set(), None, id="nothing-added"),
    ],
)
def test_a_match_needs_a_substantive_added_line(
    path: str, text: str, added: set[int], expected: tuple[int, ...] | None
) -> None:
    register_whole_file()

    hits = hits_in(path, text, added)

    assert [hit.added for hit in hits] == ([] if expected is None else [expected])


@pytest.mark.usefixtures("empty_registry")
def test_a_match_over_old_code_earns_a_hit_for_one_new_line() -> None:
    register_spans([(1, 5, "f")])

    (hit,) = hits_in("a.py", OLD_FUNCTION, {5})

    assert (hit.line_start, hit.line_end, hit.added) == (1, 5, (5,))
    assert hit.excerpt == OLD_FUNCTION.rstrip("\n")


@pytest.mark.usefixtures("empty_registry")
def test_a_match_with_no_added_line_at_all_earns_nothing() -> None:
    register_spans([(1, 5, "f")])

    assert hits_in("a.py", OLD_FUNCTION, set()) == []
