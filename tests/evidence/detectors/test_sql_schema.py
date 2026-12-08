import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param(
            "db/session.py", 'conn.execute("CREATE TABLE t (a)")\n', ["<module>"], id="create-table"
        ),
        pytest.param(
            "app/db.py",
            'def init(c):\n    c.executescript("create table if not exists t (a);")\n',
            ["init"],
            id="lowercase-script",
        ),
        pytest.param(
            "app/db.py",
            'def init(c):\n    c.execute("""\n  CREATE\n  TABLE t (a)""")\n',
            ["init"],
            id="multiline",
        ),
        pytest.param(
            "app/db.py",
            'SCHEMA = "CREATE TABLE t (a)"\ndef init(c):\n    c.execute(SCHEMA)\n',
            ["init"],
            id="named-text",
        ),
        pytest.param(
            "app/db.py",
            'def init(c, n):\n    c.execute(f"CREATE TABLE {n} (a)")\n',
            [],
            id="f-string",
        ),
        pytest.param(
            "app/db.py",
            'def init(c, n):\n    sql = f"CREATE TABLE {n} (a)"\n    c.execute(sql)\n',
            [],
            id="f-string-through-a-name",
        ),
        pytest.param("app/db.py", 'conn.execute("CREATE INDEX i ON t (a)")\n', [], id="index"),
        pytest.param("app/db.py", 'conn.execute("DROP TABLE t")\n', [], id="drop-table"),
        pytest.param("app/db.py", 'conn.execute("CREATE TABLES")\n', [], id="not-a-whole-word"),
        pytest.param("app/db.py", 's = "CREATE TABLE t (a)"\n', [], id="text-never-executed"),
        pytest.param("app/db.py", 'run("CREATE TABLE t (a)")\n', [], id="not-an-execute-call"),
        pytest.param("app/db.py", 'conn.execute("CREATE TABLE t\n', [], id="does-not-parse"),
    ],
)
def test_schema_in_python(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("sql.schema", path, source) == expected


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param("db/001.sql", "CREATE TABLE t (a);\n", ["db/001.sql"], id="create-table"),
        pytest.param("a.sql", "create table if not exists t (a);\n", ["a.sql"], id="lowercase"),
        pytest.param("a.sql", "  CREATE   TABLE t (a);\n", ["a.sql"], id="indented-and-spaced"),
        pytest.param(
            "a.sql", "CREATE TABLE t (a);\nCREATE TABLE u (a);\n", ["a.sql"] * 2, id="each-line"
        ),
        pytest.param("a.sql", "CREATE INDEX i ON t (a);\n", [], id="index"),
        pytest.param("a.sql", "DROP TABLE t;\n", [], id="drop-table"),
        pytest.param("a.sql", "CREATE TABLES;\n", [], id="not-a-whole-word"),
        pytest.param("a.txt", "CREATE TABLE t (a);\n", [], id="another-extension"),
    ],
)
def test_schema_in_a_sql_file(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("sql.schema", path, source) == expected


def test_schema_in_a_sql_file_matches_each_line_that_holds_it() -> None:
    source = "CREATE TABLE t (a);\nINSERT INTO t VALUES (1);\nCREATE TABLE u (a);\n"

    assert find_spans("sql.schema", "a.sql", source) == [(1, 1), (3, 3)]


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param(
            "app/db.py",
            'def f(c):\n    c.execute("SELECT * FROM a JOIN b ON a.id = b.a_id")\n',
            ["f"],
            id="join",
        ),
        pytest.param(
            "app/db.py",
            'rows = conn.execute("select * from a left join b using (id)")\n',
            ["<module>"],
            id="lowercase-left-join",
        ),
        pytest.param(
            "app/db.py",
            'Q = "SELECT * FROM a INNER JOIN b USING (id)"\ndef f(c):\n    c.execute(Q)\n',
            ["f"],
            id="named-text",
        ),
        pytest.param(
            "app/db.py",
            'def f(c, t):\n    c.execute(f"SELECT * FROM a JOIN {t} USING (id)")\n',
            [],
            id="f-string",
        ),
        pytest.param("app/db.py", 'conn.execute("SELECT * FROM a")\n', [], id="no-join"),
        pytest.param("app/db.py", 'conn.execute("SELECT adjoin FROM a")\n', [], id="not-a-word"),
        pytest.param("app/db.py", 's = "SELECT * FROM a JOIN b"\n', [], id="text-never-executed"),
        pytest.param("app/db.py", "x = a.join(b)\n", [], id="string-join-method"),
    ],
)
def test_join_in_python(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("sql.join", path, source) == expected


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param("q.sql", "SELECT * FROM a JOIN b ON a.id = b.a;\n", ["q.sql"], id="join"),
        pytest.param("q.sql", "select * from a left join b using (id);\n", ["q.sql"], id="lower"),
        pytest.param(
            "q.sql", "SELECT * FROM a\nJOIN b ON 1\nJOIN c ON 1;\n", ["q.sql"] * 2, id="two"
        ),
        pytest.param("q.sql", "SELECT * FROM a;\n", [], id="no-join"),
        pytest.param("q.sql", "SELECT adjoin FROM a;\n", [], id="not-a-word"),
        pytest.param("q.txt", "SELECT * FROM a JOIN b;\n", [], id="another-extension"),
    ],
)
def test_join_in_a_sql_file(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("sql.join", path, source) == expected
