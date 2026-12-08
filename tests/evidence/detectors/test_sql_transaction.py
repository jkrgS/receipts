import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(
            'def f(conn):\n    with conn:\n        conn.execute("INSERT INTO t VALUES (1)")\n',
            ["f"],
            id="with-block",
        ),
        pytest.param(
            "async def f(conn):\n    async with conn:\n        await conn.execute(q)\n",
            ["f"],
            id="async-with-block",
        ),
        pytest.param(
            "def f(conn):\n    with conn:\n        if x:\n            for r in rs:\n"
            "                conn.execute(q, r)\n",
            ["f"],
            id="execute-at-depth",
        ),
        pytest.param(
            "def f(conn):\n    with conn as c:\n        c.execute(q)\n", ["f"], id="with-as"
        ),
        pytest.param("def f(db):\n    db.commit()\n", ["f"], id="commit"),
        pytest.param("def f(self):\n    self.db.commit()\n", ["f"], id="attribute-commit"),
        pytest.param("def f(self):\n    self.connect().commit()\n", ["f"], id="call-commit"),
        pytest.param('c.execute("BEGIN")\n', ["<module>"], id="begin"),
        pytest.param('c.execute("commit")\n', ["<module>"], id="lowercase-commit"),
        pytest.param(
            'c.executescript("BEGIN; INSERT INTO t VALUES (1); COMMIT;")\n',
            ["<module>"],
            id="script",
        ),
        pytest.param(
            'T = "BEGIN IMMEDIATE"\ndef f(c):\n    c.execute(T)\n', ["f"], id="named-text"
        ),
        pytest.param('def f(c, w):\n    c.execute(f"BEGIN {w}")\n', [], id="f-string"),
        pytest.param("def f(conn):\n    with conn:\n        pass\n", [], id="with-no-execute"),
        pytest.param(
            "def f(conn):\n    with conn.cursor():\n        conn.execute(q)\n",
            [],
            id="with-a-call-not-a-name",
        ),
        pytest.param(
            "def f(conn):\n    with open(p) as fh:\n        conn.execute(q)\n",
            [],
            id="with-a-call-as",
        ),
        pytest.param(
            "def f(conn):\n    with open(p), conn:\n        conn.execute(q)\n",
            ["f"],
            id="name-after-another-item",
        ),
        pytest.param(
            "def f(conn):\n    with conn:\n        rows = [conn.execute(q) for q in qs]\n",
            ["f"],
            id="execute-in-a-comprehension",
        ),
        pytest.param(
            "def f(conn):\n    with conn:\n        def run():\n            conn.execute(q)\n",
            [],
            id="execute-in-a-nested-function",
        ),
        pytest.param(
            "def f(c):\n    with c:\n        async def r():\n            await c.execute(q)\n",
            [],
            id="execute-in-a-nested-async-function",
        ),
        pytest.param(
            "def f(conn):\n    with conn:\n        run = lambda: conn.execute(q)\n",
            [],
            id="execute-in-a-lambda",
        ),
        pytest.param(
            "def f(conn):\n    with conn:\n        def run():\n            pass\n"
            "        conn.execute(q)\n",
            ["f"],
            id="execute-after-a-nested-function",
        ),
        pytest.param("def f(conn):\n    conn.execute(q)\n", [], id="execute-outside-a-with"),
        pytest.param(
            "def f(conn):\n    with conn:\n        pass\n    conn.execute(q)\n",
            [],
            id="execute-after-the-with",
        ),
        pytest.param(
            "def f(conn):\n    with conn:\n        conn.executemany(q, rows)\n",
            [],
            id="executemany-is-not-execute",
        ),
        pytest.param("def f(conn):\n    commit(conn)\n", [], id="function-named-commit"),
        pytest.param("def f(conn):\n    x = conn.commit\n", [], id="commit-not-called"),
        pytest.param("def f(conn):\n    conn.commit_all()\n", [], id="longer-name"),
        pytest.param('c.execute("SELECT 1")\n', [], id="another-statement"),
        pytest.param('c.execute("BEGINNING")\n', [], id="not-a-whole-word"),
        pytest.param('s = "BEGIN"\n', [], id="text-never-executed"),
        pytest.param("def f(conn):\n    with conn:\n", [], id="does-not-parse"),
    ],
)
def test_transaction_in_python(source: str, expected: list[str]) -> None:
    assert find_symbols("sql.transaction", "app/db.py", source) == expected


def test_a_with_block_around_execute_spans_the_block() -> None:
    source = "x = 1\nwith conn:\n    conn.execute(q)\n    y = 2\nz = 3\n"

    assert find_spans("sql.transaction", "a.py", source) == [(2, 4)]


def test_a_commit_spans_the_call() -> None:
    assert find_spans("sql.transaction", "a.py", "x = 1\nconn.commit()\n") == [(2, 2)]


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param(
            "tx.sql", "BEGIN;\nINSERT INTO t VALUES (1);\nCOMMIT;\n", ["tx.sql"] * 2, id="both"
        ),
        pytest.param("tx.sql", "begin transaction;\n", ["tx.sql"], id="lowercase"),
        pytest.param("tx.sql", "  COMMIT;\n", ["tx.sql"], id="indented"),
        pytest.param("tx.sql", "INSERT INTO t VALUES (1);\n", [], id="no-transaction"),
        pytest.param("tx.sql", "SELECT commits FROM t;\n", [], id="not-a-whole-word"),
        pytest.param("tx.txt", "BEGIN;\n", [], id="another-extension"),
    ],
)
def test_transaction_in_a_sql_file(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("sql.transaction", path, source) == expected
