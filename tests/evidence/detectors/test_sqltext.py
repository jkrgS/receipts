import ast
from textwrap import dedent, indent

import pytest

from receipts.evidence.detectors.sqltext import find_sql_texts

BINDINGS = {
    "augmented": 'sql += "B"',
    "declared": "sql: str",
    "for": "for sql in rows:\n    pass",
    "with": "with opened() as sql:\n    pass",
    "except": "try:\n    pass\nexcept Exception as sql:\n    pass",
    "tuple": "sql, other = rows",
    "starred": "*sql, other = rows",
    "walrus": "(sql := 1)",
    "import": "import sql",
    "import-as": "import other as sql",
    "from-import": "from lib import sql",
    "def": "def sql():\n    pass",
    "async-def": "async def sql():\n    pass",
    "class": "class sql:\n    pass",
    "match-capture": "match rows:\n    case [sql]:\n        pass",
    "match-as": "match rows:\n    case 1 as sql:\n        pass",
    "match-star": "match rows:\n    case [*sql]:\n        pass",
    "match-rest": 'match rows:\n    case {"a": 1, **sql}:\n        pass',
}
PARAMETERS = ["sql", "sql, /", "*sql", "*, sql", "**sql"]


def texts(source: str) -> list[str]:
    return sorted(text for _, text in find_sql_texts(ast.parse(dedent(source))))


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param('conn.execute("SELECT 1")', ["SELECT 1"], id="execute"),
        pytest.param('conn.executemany("INSERT x", rows)', ["INSERT x"], id="executemany"),
        pytest.param(
            'conn.executescript("CREATE TABLE t (a)")', ["CREATE TABLE t (a)"], id="script"
        ),
        pytest.param('db.cursor().execute("SELECT 1")', ["SELECT 1"], id="on-a-call-result"),
        pytest.param('h = lambda c: c.execute("SELECT 1")', ["SELECT 1"], id="in-a-lambda"),
        pytest.param('class K:\n    r = conn.execute("SELECT 1")', ["SELECT 1"], id="in-a-class"),
        pytest.param(
            'sql = "A"\nh = lambda c: c.execute(sql)', ["A"], id="module-name-in-a-lambda"
        ),
        pytest.param(
            'sql = "A"\nh = lambda sql: c.execute(sql)', [], id="lambda-parameter-hides-the-name"
        ),
        pytest.param(
            'sql = "A"\ndef f():\n    sql = "B"\n    def g(c):\n        c.execute(sql)',
            ["B"],
            id="nested-function-reads-the-function-around",
        ),
        pytest.param(
            'def f():\n    sql = "B"\n    return lambda c: c.execute(sql)',
            ["B"],
            id="lambda-reads-the-function-around",
        ),
        pytest.param(
            'sql = "A"\nclass K:\n    sql = "B"\n    h = lambda c: c.execute(sql)',
            ["A"],
            id="lambda-in-a-class-reads-the-module",
        ),
        pytest.param(
            'sql = "A"\nclass K:\n    sql = "B"\n    def f(self, c):\n        c.execute(sql)',
            ["A"],
            id="method-reads-the-module",
        ),
        pytest.param(
            'sql = "A"\ndef f():\n    global sql\n    def g(c):\n        c.execute(sql)',
            [],
            id="nested-function-reads-a-global-declaration",
        ),
        pytest.param(
            'SQL = "A"\ndef f(cb=lambda c: c.execute(SQL)):\n    pass',
            ["A"],
            id="lambda-in-a-default",
        ),
        pytest.param(
            'SQL = "A"\ndef f(SQL, cb=lambda c: c.execute(SQL)):\n    pass',
            ["A"],
            id="a-parameter-does-not-hide-a-name-in-a-default",
        ),
        pytest.param(
            'SQL = "A"\n@deco(lambda c: c.execute(SQL))\ndef f(SQL):\n    pass',
            ["A"],
            id="lambda-in-a-decorator",
        ),
        pytest.param(
            'SQL = "A"\nclass K(deco(lambda c: c.execute(SQL))):\n    SQL = "B"',
            ["A"],
            id="lambda-in-a-base",
        ),
        pytest.param(
            'SQL = "A"\nclass K(meta=lambda c: c.execute(SQL)):\n    SQL = "B"',
            ["A"],
            id="lambda-in-a-class-keyword",
        ),
        pytest.param(
            'def f():\n    sql = "B"\n    def g(c):\n        nonlocal sql\n        c.execute(sql)',
            [],
            id="nonlocal-is-never-sql-text",
        ),
        pytest.param(
            'class K:\n    sql = "A"\n    r = conn.execute(sql)', ["A"], id="class-name-in-a-class"
        ),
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

    ((call, text),) = find_sql_texts(tree)

    assert (call.lineno, call.end_lineno, text) == (2, 4, "SELECT 1")


@pytest.mark.parametrize("binding", BINDINGS.values(), ids=BINDINGS.keys())
def test_a_second_binding_of_any_kind_makes_a_module_name_no_text(binding: str) -> None:
    assert texts(f'sql = "A"\n{binding}\nconn.execute(sql)') == []


@pytest.mark.parametrize("binding", [*BINDINGS.values(), "global sql"], ids=[*BINDINGS, "global"])
def test_a_function_that_binds_the_name_in_any_way_hides_the_modules(binding: str) -> None:
    source = f'sql = "M"\ndef f():\n{indent(binding, "    ")}\n    conn.execute(sql)'

    assert texts(source) == []


@pytest.mark.parametrize("parameters", PARAMETERS)
def test_a_parameter_of_any_kind_hides_the_modules_name(parameters: str) -> None:
    assert texts(f'sql = "M"\ndef f({parameters}):\n    conn.execute(sql)') == []
