import ast
from textwrap import dedent

import pytest

from receipts.evidence.detectors.syntax import (
    find_import_nodes,
    find_routes,
    format_dotted,
    get_route_verb,
    imports,
    is_call_of,
    is_named,
    list_decorators,
    list_route_calls,
    matches_name,
)
from tests.evidence.detectors.syntax import first_function, parse_expression


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("import fastapi", True, id="import"),
        pytest.param("import fastapi.routing", True, id="import-submodule"),
        pytest.param("import os, fastapi as f", True, id="import-among-others"),
        pytest.param("from fastapi import FastAPI", True, id="from-import"),
        pytest.param("from fastapi.routing import APIRouter", True, id="from-submodule"),
        pytest.param("def f():\n    import fastapi", True, id="inside-a-function"),
        pytest.param("import fastapi_utils", False, id="longer-name"),
        pytest.param("from fastapi_utils import x", False, id="longer-name-from"),
        pytest.param("from .fastapi import x", False, id="relative"),
        pytest.param("from . import fastapi", False, id="relative-bare"),
        pytest.param("x = 'import fastapi'", False, id="in-a-string"),
    ],
)
def test_imports(source: str, expected: bool) -> None:
    assert imports(ast.parse(source), "fastapi") is expected


def test_find_import_nodes_gives_the_statements_of_any_listed_module() -> None:
    tree = ast.parse("import psycopg2\nimport os\nfrom asyncpg import connect\n")

    found = sorted(
        node.lineno for node in find_import_nodes(tree, "psycopg", "psycopg2", "asyncpg")
    )

    assert found == [1, 3]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("name", "name", id="name"),
        pytest.param("a.b.c", "a.b.c", id="attribute"),
        pytest.param("a.b.c(1)", "a.b.c", id="callee-of-a-call"),
        pytest.param("a.b().c", "", id="attribute-of-a-call"),
        pytest.param("a()()", "", id="call-of-a-call"),
        pytest.param("a[0].b", "", id="subscript"),
        pytest.param("'text'", "", id="constant"),
    ],
)
def test_format_dotted(source: str, expected: str) -> None:
    assert format_dotted(parse_expression(source)) == expected


@pytest.mark.parametrize(
    ("source", "names", "expected"),
    [
        pytest.param("HTTPException(1)", ("HTTPException",), True, id="bare"),
        pytest.param("fastapi.HTTPException(1)", ("HTTPException",), True, id="dotted-suffix"),
        pytest.param("MyHTTPException(1)", ("HTTPException",), False, id="longer-name"),
        pytest.param("HTTPException.x(1)", ("HTTPException",), False, id="prefix-only"),
        pytest.param("a.jwt.encode(1)", ("jwt.encode",), True, id="dotted-name-suffix"),
        pytest.param("x.encode(1)", ("jwt.encode",), False, id="part-of-a-dotted-name"),
        pytest.param("a.b()", ("x", "b"), True, id="any-of-several"),
    ],
)
def test_is_named_and_is_call_of(source: str, names: tuple[str, ...], expected: bool) -> None:
    node = parse_expression(source)

    assert is_named(node, *names) is expected
    assert is_call_of(node, *names) is expected


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        pytest.param("fixture", True, id="bare"),
        pytest.param("pytest.fixture", True, id="dotted-suffix"),
        pytest.param("my_fixture", False, id="longer-name"),
        pytest.param("fixture.x", False, id="prefix-only"),
        pytest.param("", False, id="empty"),
    ],
)
def test_matches_name(name: str, expected: bool) -> None:
    assert matches_name(name, "fixture") is expected


def test_is_call_of_needs_a_call() -> None:
    assert is_named(parse_expression("HTTPException"), "HTTPException")
    assert not is_call_of(parse_expression("HTTPException"), "HTTPException")


def test_list_decorators_name_what_a_called_decorator_calls() -> None:
    function = first_function(
        dedent(
            """\
            @app.get('/')
            @cache
            @a.b.c(1)
            def f():
                pass
            """
        )
    )

    assert list_decorators(function) == ["app.get", "cache", "a.b.c"]


def test_find_routes_gives_functions_with_a_decorator_that_calls_an_http_verb() -> None:
    tree = ast.parse(
        dedent(
            """\
            @app.get('/')
            def a(): pass

            @router.post('/')
            async def b(): pass

            @app.get
            def bare(): pass

            @get('/')
            def name_only(): pass

            @app.route('/')
            def other_method(): pass

            def plain(): pass
            """
        )
    )

    assert sorted(function.name for function in find_routes(tree)) == ["a", "b"]


def test_list_route_calls_are_the_decorators_that_call_a_verb() -> None:
    function = first_function(
        dedent(
            """\
            @cache(1)
            @app.get('/')
            @app.put('/')
            def f(): pass
            """
        )
    )

    assert [get_route_verb(call) for call in list_route_calls(function)] == ["get", "put"]
