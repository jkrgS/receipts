import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(
            'def f(c, i):\n    c.execute("SELECT * FROM t WHERE id = ?", (i,))\n',
            ["f"],
            id="select",
        ),
        pytest.param('c.execute("INSERT INTO t VALUES (?)", (1,))\n', ["<module>"], id="insert"),
        pytest.param('c.execute("UPDATE t SET a = ?", [1])\n', ["<module>"], id="update"),
        pytest.param('c.execute("DELETE FROM t WHERE a = ?", [1])\n', ["<module>"], id="delete"),
        pytest.param(
            'c.execute("WITH x AS (SELECT 1) SELECT * FROM x WHERE a = ?", [1])\n',
            ["<module>"],
            id="with",
        ),
        pytest.param('c.executemany("INSERT INTO t VALUES (?)", rows)\n', ["<module>"], id="many"),
        pytest.param('c.execute("select 1 where a = :a", {"a": 1})\n', ["<module>"], id="named"),
        pytest.param('c.execute("  \\n select 1 where a = ?", (1,))\n', ["<module>"], id="indent"),
        pytest.param('c.execute("SELECT ?", parameters=(1,))\n', ["<module>"], id="keyword"),
        pytest.param(
            'Q = "SELECT * FROM t WHERE a = ?"\ndef f(c):\n    c.execute(Q, (1,))\n',
            ["f"],
            id="named-text",
        ),
        pytest.param(
            'def f(c, i):\n    c.execute(f"SELECT * FROM t WHERE id = {i}", (i,))\n',
            [],
            id="f-string",
        ),
        pytest.param(
            'def f(c, i):\n    q = f"SELECT * FROM t WHERE id = {i}"\n    c.execute(q, (i,))\n',
            [],
            id="f-string-through-a-name",
        ),
        pytest.param(
            'def f(c, i):\n    c.execute(f"SELECT {i}", parameters=(i,))\n',
            [],
            id="f-string-keyword",
        ),
        pytest.param('c.execute("SELECT * FROM t WHERE a = 1")\n', [], id="no-parameters"),
        pytest.param('c.execute("SELECT * FROM t WHERE a = " + a, (1,))\n', [], id="concatenated"),
        pytest.param('c.execute("CREATE TABLE t (a)", ())\n', [], id="not-a-query"),
        pytest.param('c.execute("PRAGMA foreign_keys = ?", (1,))\n', [], id="pragma"),
        pytest.param('c.execute("SELECTED = ?", (1,))\n', [], id="not-a-whole-word"),
        pytest.param('c.execute("-- SELECT\\nDROP TABLE t", (1,))\n', [], id="starts-elsewhere"),
        pytest.param('c.executescript("SELECT ?", (1,))\n', [], id="executescript"),
        pytest.param('run("SELECT ?", (1,))\n', [], id="not-a-method-call"),
        pytest.param('s = "SELECT ?"\nt = (1,)\n', [], id="text-never-executed"),
        pytest.param('c.execute("SELECT ?"\n', [], id="does-not-parse"),
    ],
)
def test_parameterized_query(source: str, expected: list[str]) -> None:
    assert find_symbols("sql.parameterized_query", "app/db.py", source) == expected


def test_a_parameterized_query_is_not_looked_for_in_a_sql_file() -> None:
    assert find_symbols("sql.parameterized_query", "q.sql", "SELECT * FROM t WHERE a = ?;\n") == []


def test_a_parameterized_query_spans_the_call_that_runs_it() -> None:
    source = 'x = 1\nconn.execute(\n    "SELECT ?",\n    (1,),\n)\n'

    assert find_spans("sql.parameterized_query", "a.py", source) == [(2, 5)]
