import ast
from textwrap import dedent

import pytest

from receipts.evidence.detectors.sqltext import sql_texts


def texts(source: str) -> list[str]:
    return sorted(text for _, text in sql_texts(ast.parse(dedent(source))))


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param('conn.execute("SELECT 1")', ["SELECT 1"], id="execute"),
        pytest.param('conn.executemany("INSERT x", rows)', ["INSERT x"], id="executemany"),
        pytest.param(
            'conn.executescript("CREATE TABLE t (a)")', ["CREATE TABLE t (a)"], id="script"
        ),
        pytest.param('db.cursor().execute("SELECT 1")', ["SELECT 1"], id="on-a-call-result"),
        pytest.param('execute("SELECT 1")', [], id="a-function-not-a-method"),
        pytest.param('conn.run("SELECT 1")', [], id="another-method"),
        pytest.param("conn.execute()", [], id="no-argument"),
        pytest.param('conn.execute(b"SELECT 1")', [], id="bytes"),
        pytest.param('conn.execute(f"SELECT {x}")', [], id="f-string"),
        pytest.param('conn.execute("SELECT " + x)', [], id="concatenation"),
        pytest.param("conn.execute(query)", [], id="unknown-name"),
    ],
)
def test_the_first_argument_as_text(source: str, expected: list[str]) -> None:
    assert texts(source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param('sql = "A"\nconn.execute(sql)', ["A"], id="module-name-at-module-level"),
        pytest.param('sql: str = "A"\nconn.execute(sql)', ["A"], id="annotated-module-name"),
        pytest.param(
            'sql = "A"\ndef f():\n    conn.execute(sql)', ["A"], id="module-name-in-function"
        ),
        pytest.param('def f():\n    sql = "A"\n    conn.execute(sql)', ["A"], id="function-name"),
        pytest.param('def f():\n    sql: str = "A"\n    conn.execute(sql)', ["A"], id="annotated"),
        pytest.param(
            'sql = "M"\ndef f():\n    sql = "F"\n    conn.execute(sql)', ["F"], id="function-first"
        ),
        pytest.param(
            'def f():\n    sql = "A"\ndef g():\n    conn.execute(sql)', [], id="another-function"
        ),
        pytest.param('sql = "A"\nsql = "B"\nconn.execute(sql)', [], id="bound-twice-at-module"),
        pytest.param(
            'sql = "M"\ndef f():\n    sql = "A"\n    sql = "B"\n    conn.execute(sql)',
            [],
            id="bound-twice-in-function-hides-the-module",
        ),
        pytest.param('sql = f"A {x}"\nconn.execute(sql)', [], id="bound-to-an-f-string"),
        pytest.param("sql = build()\nconn.execute(sql)", [], id="bound-to-a-call"),
        pytest.param('sql = "A"\nsql += "B"\nconn.execute(sql)', [], id="augmented"),
        pytest.param('for sql in ("A", "B"):\n    conn.execute(sql)', [], id="loop-variable"),
        pytest.param('sql, other = "A", "B"\nconn.execute(sql)', [], id="unpacked"),
        pytest.param(
            'sql = "M"\ndef f(sql):\n    conn.execute(sql)', [], id="a-parameter-hides-the-module"
        ),
        pytest.param('sql = "A"\nsql: str\nconn.execute(sql)', [], id="declared-again"),
    ],
)
def test_a_name_counts_when_one_string_binds_it(source: str, expected: list[str]) -> None:
    assert texts(source) == expected


def test_calls_in_methods_nested_functions_and_at_module_level_are_all_found() -> None:
    source = """
        conn.execute("MODULE")
        class Repo:
            def save(self):
                self.db.execute("METHOD")
        def outer():
            def inner():
                conn.execute("INNER")
            conn.execute("OUTER")
        """

    assert texts(source) == ["INNER", "METHOD", "MODULE", "OUTER"]


def test_the_call_is_yielded_with_its_text() -> None:
    tree = ast.parse('x = 1\nconn.execute(\n    "SELECT 1"\n)\n')

    ((call, text),) = sql_texts(tree)

    assert (call.lineno, call.end_lineno, text) == (2, 4, "SELECT 1")
