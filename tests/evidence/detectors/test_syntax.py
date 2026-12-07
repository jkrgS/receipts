import ast

import pytest

from receipts.evidence.detectors.syntax import (
    find_import_nodes,
    find_routes,
    format_dotted,
    imports,
    is_call_of,
    is_named,
    list_decorators,
    list_route_calls,
    matches_name,
    walk_scoped,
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


def test_import_nodes_gives_the_statements_of_any_listed_module() -> None:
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
def test_dotted(source: str, expected: str) -> None:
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


def test_decorators_name_what_a_called_decorator_calls() -> None:
    function = first_function("@app.get('/')\n" + "@cache\n" + "@a.b.c(1)\ndef f():\n    pass\n")

    assert list_decorators(function) == ["app.get", "cache", "a.b.c"]


def test_routes_are_functions_with_a_decorator_that_calls_an_http_verb() -> None:
    tree = ast.parse(
        "@app.get('/')\ndef a(): pass\n\n"
        "@router.post('/')\nasync def b(): pass\n\n"
        "@app.get\ndef bare(): pass\n\n"
        "@get('/')\ndef name_only(): pass\n\n"
        "@app.route('/')\ndef other_method(): pass\n\n"
        "def plain(): pass\n"
    )

    assert sorted(function.name for function in find_routes(tree)) == ["a", "b"]


def test_route_calls_are_the_decorators_that_call_a_verb() -> None:
    function = first_function("@cache(1)\n" + "@app.get('/')\n" + "@app.put('/')\ndef f(): pass\n")

    assert [call.func.attr for call in list_route_calls(function)] == ["get", "put"]  # type: ignore[attr-defined]


def test_scoped_names_the_nearest_function_or_class_around_every_node() -> None:
    tree = ast.parse(
        "x = 1\n"
        "@deco\n"
        "def outer(a: int = DEFAULT):\n"
        "    y = 2\n"
        "    def inner():\n"
        "        z = 3\n"
        "class K:\n"
        "    w = 4\n"
    )
    scopes = {
        node.id: scope
        for node, scope in walk_scoped(tree)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store | ast.Load)
    }

    assert scopes == {
        "x": "<module>",
        "deco": "outer",
        "int": "outer",
        "DEFAULT": "outer",
        "y": "outer",
        "z": "inner",
        "w": "K",
    }


def test_scoped_gives_a_definition_the_scope_around_it_and_visits_in_source_order() -> None:
    tree = ast.parse("def a():\n    def b(): pass\nclass C: pass\n")

    visited = [(node.name, scope) for node, scope in walk_scoped(tree) if hasattr(node, "name")]

    assert visited == [("a", "<module>"), ("b", "a"), ("C", "<module>")]
