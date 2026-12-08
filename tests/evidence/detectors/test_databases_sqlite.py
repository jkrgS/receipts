import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param("app/db.py", 'db = sqlite3.connect("app.db")\n', ["<module>"], id="module"),
        pytest.param(
            "app/db.py",
            'def open_db():\n    return sqlite3.connect(":memory:")\n',
            ["open_db"],
            id="in-a-function",
        ),
        pytest.param(
            "app/db.py",
            'class Store:\n    def __init__(self):\n        self.db = sqlite3.connect("a.db")\n',
            ["__init__"],
            id="in-a-method",
        ),
        pytest.param(
            "app/db.py",
            'with sqlite3.connect("a.db") as db:\n    pass\n',
            ["<module>"],
            id="with-statement",
        ),
        pytest.param(
            "app/db.py", 'db = app.sqlite3.connect("a.db")\n', ["<module>"], id="deeper-name"
        ),
        pytest.param("app/db.py", 'db = psycopg2.connect("x")\n', [], id="another-driver"),
        pytest.param("app/db.py", 'db = connect("a.db")\n', [], id="bare-connect"),
        pytest.param("app/db.py", 'db = engine.connect("a.db")\n', [], id="another-object"),
        pytest.param("app/db.py", "db = sqlite3.Connection\n", [], id="no-call"),
        pytest.param("app/db.py", "db = sqlite3.connect_x()\n", [], id="longer-name"),
        pytest.param("app/db.py", 'db = mysqlite3.connect("a.db")\n', [], id="longer-module"),
        pytest.param("app/db.py", 'db = sqlite3.connect("a.db"\n', [], id="does-not-parse"),
        pytest.param("app/db.js", 'db = sqlite3.connect("a.db")\n', [], id="not-python"),
    ],
)
def test_sqlite_connect(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("sqlite.connect", path, source) == expected


def test_a_sqlite_connect_spans_the_call() -> None:
    source = 'x = 1\ndb = sqlite3.connect(\n    "a.db",\n)\n'

    assert find_spans("sqlite.connect", "a.py", source) == [(2, 4)]
