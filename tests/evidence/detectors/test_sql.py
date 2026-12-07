import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param(
            "db/session.py",
            'conn.execute("CREATE INDEX ix ON t (a)")\n',
            ["<module>"],
            id="create-index",
        ),
        pytest.param(
            "migrations_helper.py",
            'conn.execute("create unique index ix on t (a)")\n',
            ["<module>"],
            id="unique",
        ),
        pytest.param(
            "app/db.py",
            'def f(c):\n    c.execute("""\n  CREATE\n  INDEX ix ON t (a)""")\n',
            ["f"],
            id="multiline",
        ),
        pytest.param(
            "app/db.py",
            'conn.executescript("CREATE TABLE t (a); CREATE INDEX ix ON t (a);")\n',
            ["<module>"],
            id="script",
        ),
        pytest.param(
            "app/db.py",
            'SQL = "CREATE INDEX ix ON t (a)"\ndef f(c):\n    c.execute(SQL)\n',
            ["f"],
            id="named-text",
        ),
        pytest.param(
            "app/db.py",
            'def upgrade():\n    op.create_index("ix", "t", ["a"])\n',
            ["upgrade"],
            id="alembic",
        ),
        pytest.param("app/db.py", 'ix = Index("ix", t.c.a)\n', ["<module>"], id="sqlalchemy-index"),
        pytest.param(
            "app/db.py", 'ix = sa.Index("ix", t.c.a)\n', ["<module>"], id="dotted-sqlalchemy-index"
        ),
        pytest.param(
            "app/db.py",
            'def f(c, n):\n    c.execute(f"CREATE INDEX {n} ON t (a)")\n',
            [],
            id="f-string",
        ),
        pytest.param(
            "app/db.py",
            'def f(c, n):\n    sql = f"CREATE INDEX {n} ON t (a)"\n    c.execute(sql)\n',
            [],
            id="f-string-through-a-name",
        ),
        pytest.param("app/db.py", 'conn.execute("SELECT 1")\n', [], id="other-sql"),
        pytest.param("app/db.py", 'conn.execute("DROP INDEX ix")\n', [], id="drop-index"),
        pytest.param("app/db.py", 'conn.execute("CREATE INDEXES x")\n', [], id="not-a-whole-word"),
        pytest.param("app/db.py", 's = "CREATE INDEX ix ON t (a)"\n', [], id="text-never-executed"),
        pytest.param(
            "app/db.py", 'run("CREATE INDEX ix ON t (a)")\n', [], id="not-an-execute-call"
        ),
        pytest.param(
            "app/db.py",
            "x = create_index_name()\ny = MyIndex(1)\nz = index(1)\n",
            [],
            id="other-names",
        ),
        pytest.param("app/db.py", 'conn.execute("CREATE INDEX ix\n', [], id="does-not-parse"),
    ],
)
def test_index_in_python(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("sql.index", path, source) == expected


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param(
            "db/001.sql", "CREATE INDEX ix ON t (a);\n", ["db/001.sql"], id="create-index"
        ),
        pytest.param("a.sql", "CREATE UNIQUE INDEX ix ON t (a);\n", ["a.sql"], id="unique"),
        pytest.param(
            "a.sql", "create   index ix on t (a);\n", ["a.sql"], id="lowercase-and-spaces"
        ),
        pytest.param(
            "a.sql",
            "CREATE TABLE t (a);\nCREATE INDEX i ON t (a);\nCREATE INDEX j ON t (a);\n",
            ["a.sql"] * 2,
            id="each-line",
        ),
        pytest.param("a.sql", "  CREATE INDEX ix ON t (a);\n", ["a.sql"], id="indented"),
        pytest.param("a.sql", "CREATE TABLE t (a);\n", [], id="no-index"),
        pytest.param("a.sql", "CREATE INDEXES x;\n", [], id="not-a-whole-word"),
        pytest.param("a.sql", "DROP INDEX ix;\n", [], id="drop-index"),
        pytest.param(
            "a.SQL", "CREATE INDEX ix ON t (a);\n", [], id="upper-case-extension-is-not-a-path"
        ),
        pytest.param("a.txt", "CREATE INDEX ix ON t (a);\n", [], id="another-extension"),
    ],
)
def test_index_in_a_sql_file(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("sql.index", path, source) == expected


def test_an_index_in_a_sql_file_matches_each_line_that_holds_it() -> None:
    source = "CREATE TABLE t (a);\nCREATE INDEX i ON t (a);\n\nCREATE INDEX j ON t (a);\n"

    assert find_spans("sql.index", "a.sql", source) == [(2, 2), (4, 4)]


def test_an_index_in_python_matches_the_call_that_runs_it() -> None:
    source = 'x = 1\nconn.execute(\n    "CREATE INDEX ix ON t (a)"\n)\n'

    assert find_spans("sql.index", "a.py", source) == [(2, 4)]
