import pytest

from tests.evidence.detectors.probe import list_sql_texts


@pytest.mark.parametrize(
    ("source", "expected"),
    [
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
            'sql = "A"\ndef f(x=(sql := "B")):\n    pass\nconn.execute(sql)',
            [],
            id="walrus-in-a-default-rebinds-the-name",
        ),
        pytest.param(
            'def f():\n    sql = "B"\n    def g(c):\n        nonlocal sql\n        c.execute(sql)',
            [],
            id="nonlocal-is-never-sql-text",
        ),
        pytest.param(
            'class K:\n    sql = "A"\n    r = conn.execute(sql)', ["A"], id="class-name-in-a-class"
        ),
    ],
)
def test_a_name_resolves_through_lambdas_classes_and_the_parts_outside_a_body(
    source: str, expected: list[str]
) -> None:
    assert list_sql_texts(source) == expected
