from textwrap import dedent

import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols

THREE_VERBS = dedent(
    """\
    @app.get('/')
    def a(): ...
    @app.post('/')
    def b(): ...
    @app.delete('/x')
    def c(): ...
    """
)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(THREE_VERBS, ["delete,get,post"], id="three-verbs"),
        pytest.param(
            THREE_VERBS
            + dedent(
                """\
                @app.put('/')
                def d(): ...
                @app.patch('/')
                def e(): ...
                """
            ),
            ["delete,get,patch,post,put"],
            id="five-verbs-sorted",
        ),
        pytest.param(
            dedent(
                """\
                @app.get('/')
                @app.post('/')
                def a(): ...
                @router.put('/')
                def b(): ...
                """
            ),
            ["get,post,put"],
            id="verbs-from-several-decorators",
        ),
        pytest.param(
            dedent(
                """\
                @app.get('/')
                def a(): ...
                @app.post('/')
                def b(): ...
                """
            ),
            [],
            id="two-verbs",
        ),
        pytest.param(
            "".join(f"@app.get('/{n}')\ndef f{n}(): ...\n" for n in range(4)),
            [],
            id="one-verb-four-times",
        ),
        pytest.param(
            dedent(
                """\
                @app.get('/')
                def a(): 1
                @app.post('/')
                def b(): 1
                @app.route('/')
                def c(): 1
                """
            ),
            [],
            id="a-third-decorator-that-is-not-a-verb",
        ),
        pytest.param("def a(): ...\n", [], id="no-routes"),
    ],
)
def test_verbs(source: str, expected: list[str]) -> None:
    assert find_symbols("rest.verbs", "api.py", source) == expected


def test_verbs_is_one_match_from_the_first_route_to_the_last() -> None:
    source = "import x\n\n" + THREE_VERBS + "\nHELPER = 1\n"

    assert find_spans("rest.verbs", "api.py", source) == [(3, 8)]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("@app.post('/', status_code=201)\ndef f(): ...\n", ["f"], id="route-keyword"),
        pytest.param(
            "def f():\n    raise HTTPException(status_code=404)\n", ["f"], id="keyword-404"
        ),
        pytest.param("def f():\n    raise HTTPException(400, 'x')\n", ["f"], id="positional-400"),
        pytest.param("def f():\n    raise HTTPException(499)\n", ["f"], id="positional-499"),
        pytest.param(
            "def f():\n    raise HTTPException(status.HTTP_404_NOT_FOUND)\n", ["f"], id="attribute"
        ),
        pytest.param(
            "def f():\n    raise HTTPException(status_code=HTTP_422_UNPROCESSABLE_ENTITY)\n",
            ["f"],
            id="name",
        ),
        pytest.param("err = HTTPException(404)\n", ["<module>"], id="built-and-not-raised"),
        pytest.param("def f():\n    raise HTTPException(399)\n", [], id="below-400"),
        pytest.param("def f():\n    raise HTTPException(500)\n", [], id="500"),
        pytest.param(
            "def f():\n    raise HTTPException(status.HTTP_500_SERVER)\n", [], id="5xx-name"
        ),
        pytest.param("def f():\n    raise HTTPException(status_code=code)\n", [], id="variable"),
        pytest.param("def f():\n    raise HTTPException(True)\n", [], id="boolean"),
        pytest.param("def f():\n    raise HTTPException(detail='x')\n", [], id="no-status"),
        pytest.param("@app.post('/')\ndef f(): ...\n", [], id="route-without-status-code"),
        pytest.param("@app.route('/', status_code=201)\ndef f(): ...\n", [], id="not-a-verb"),
        pytest.param(
            "x = client.get('/', status_code=201)\n", [], id="a-call-that-is-not-a-decorator"
        ),
    ],
)
def test_status_codes(source: str, expected: list[str]) -> None:
    assert find_symbols("rest.status_codes", "api.py", source) == expected


def test_the_status_code_match_is_the_call_not_the_function() -> None:
    source = "@app.post(\n    '/',\n    status_code=201,\n)\ndef f():\n    return 1\n"

    assert find_spans("rest.status_codes", "api.py", source) == [(1, 4)]


@pytest.mark.parametrize("name", ["limit", "offset", "page", "page_size", "cursor"])
def test_pagination_names_each_parameter(name: str) -> None:
    source = f"@app.get('/')\ndef f(q: str, {name}: int = 10): ...\n"

    assert find_symbols("rest.pagination", "api.py", source) == ["f"]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(
            "@app.get('/')\nasync def f(*, limit: int = 1): ...\n", ["f"], id="keyword-only"
        ),
        pytest.param(
            "@app.get('/')\ndef f(skip: int = 0, size: int = 5): ...\n", [], id="other-names"
        ),
        pytest.param("@app.get('/')\ndef f(limiter: int): ...\n", [], id="longer-name"),
        pytest.param("def f(limit: int = 1): ...\n", [], id="not-a-route"),
        pytest.param("@app.get('/')\ndef f():\n    limit = 1\n", [], id="a-local-variable"),
    ],
)
def test_pagination(source: str, expected: list[str]) -> None:
    assert find_symbols("rest.pagination", "api.py", source) == expected
