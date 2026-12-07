from textwrap import dedent

import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols

HEAD = "from fastapi import FastAPI, APIRouter, HTTPException\n"
TWO_ROUTES = dedent(
    """\
    @app.get('/')
    def a(): ...
    @app.delete('/')
    def b(): ...
    """
)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(HEAD + "app = FastAPI()\n", ["<module>"], id="module-level"),
        pytest.param(
            "import fastapi\napp = fastapi.FastAPI(title='x')\n", ["<module>"], id="dotted"
        ),
        pytest.param(HEAD + "def make():\n    return FastAPI()\n", ["make"], id="in-a-function"),
        pytest.param("app = FastAPI()\n", [], id="no-fastapi-import"),
        pytest.param("from .app import FastAPI\napp = FastAPI()\n", [], id="relative-import"),
        pytest.param(HEAD + "router = APIRouter()\n", [], id="a-router-is-not-an-app"),
        pytest.param(HEAD + "app = MyFastAPI()\n", [], id="longer-name"),
        pytest.param(HEAD + "app = FastAPI(\n", [], id="does-not-parse"),
    ],
)
def test_app(source: str, expected: list[str]) -> None:
    assert find_symbols("fastapi.app", "main.py", source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(HEAD + "@app.get('/')\ndef root(): ...\n", ["root"], id="get"),
        pytest.param(
            HEAD + "@router.post('/x')\nasync def make(): ...\n", ["make"], id="async-post"
        ),
        pytest.param(
            HEAD + TWO_ROUTES,
            ["a", "b"],
            id="two",
        ),
        pytest.param("@app.get('/')\ndef root(): ...\n", [], id="no-fastapi-import"),
        pytest.param(HEAD + "@app.route('/')\ndef root(): ...\n", [], id="not-a-verb"),
        pytest.param(HEAD + "@app.get\ndef root(): ...\n", [], id="decorator-not-called"),
        pytest.param(HEAD + "@get('/')\ndef root(): ...\n", [], id="not-an-attribute"),
        pytest.param(HEAD + "def root(): ...\n", [], id="no-decorator"),
    ],
)
def test_route(source: str, expected: list[str]) -> None:
    assert find_symbols("fastapi.route", "main.py", source) == expected


def test_a_route_spans_from_its_first_decorator() -> None:
    source = HEAD + dedent(
        """\
        @cache
        @app.get('/')
        def root():
            return 1
        """
    )

    assert find_spans("fastapi.route", "main.py", source) == [(2, 5)]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("router = APIRouter(prefix='/x')\n", ["<module>"], id="api-router"),
        pytest.param("app.include_router(router)\n", ["<module>"], id="include-router"),
        pytest.param("def build():\n    app.include_router(r)\n", ["build"], id="in-a-function"),
        pytest.param("r = fastapi.APIRouter()\n", ["<module>"], id="dotted"),
        pytest.param("r = Router()\n", [], id="another-router"),
        pytest.param("app.include_routers(r)\n", [], id="longer-method"),
        pytest.param("# APIRouter()\ns = 'APIRouter()'\n", [], id="comment-and-string"),
    ],
)
def test_router(source: str, expected: list[str]) -> None:
    assert find_symbols("fastapi.router", "main.py", source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(
            "def f():\n    raise HTTPException(status_code=404, detail='x')\n", ["f"], id="keyword"
        ),
        pytest.param("def f():\n    raise HTTPException(404)\n", ["f"], id="positional"),
        pytest.param("raise fastapi.HTTPException(404)\n", ["<module>"], id="dotted"),
        pytest.param("def f():\n    raise HTTPException(404) from err\n", ["f"], id="with-cause"),
        pytest.param("def f():\n    raise HTTPException(detail='x')\n", [], id="no-status-code"),
        pytest.param("def f():\n    raise ValueError('x')\n", [], id="another-exception"),
        pytest.param("def f():\n    return HTTPException(404)\n", [], id="not-raised"),
        pytest.param("def f():\n    raise HTTPException\n", [], id="raised-without-a-call"),
        pytest.param("def f():\n    raise\n", [], id="bare-raise"),
    ],
)
def test_http_exception(source: str, expected: list[str]) -> None:
    assert find_symbols("fastapi.http_exception", "main.py", source) == expected


def test_the_raise_statement_is_the_match() -> None:
    source = "def f():\n    if x:\n        raise HTTPException(\n            404\n        )\n"

    assert find_spans("fastapi.http_exception", "main.py", source) == [(3, 5)]
