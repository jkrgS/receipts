"""Detectors for FastAPI code."""

import ast
import sys
from collections.abc import Iterator

from receipts.evidence.detectors.files import is_test_file
from receipts.evidence.detectors.framework import FileContext, Match, detector
from receipts.evidence.detectors.scopes import (
    walk_scoped,
)
from receipts.evidence.detectors.syntax import (
    find_routes,
    get_status_code,
    holds_depends,
    imports,
    is_call_of,
    is_named,
    list_parameters,
    match_calls,
    match_definition,
    match_statement,
    order_matches,
    split_annotated,
)

# Types that arrive in an endpoint as itself, not as a body, so they never name a request model.
_NOT_MODEL_MODULES = frozenset(
    {*sys.stdlib_module_names, "fastapi", "starlette", "pydantic", "typing_extensions"}
)


@detector("fastapi.app", description="a FastAPI application object")
def find_apps(context: FileContext) -> Iterator[Match]:
    """Match a `FastAPI(…)` call in a file that imports fastapi."""
    if context.tree is not None and imports(context.tree, "fastapi"):
        yield from match_calls(context.tree, "FastAPI")


@detector("fastapi.route", description="an endpoint function with an HTTP verb decorator")
def find_route_functions(context: FileContext) -> Iterator[Match]:
    """Match a route function in a file that imports fastapi."""
    if context.tree is not None and imports(context.tree, "fastapi"):
        yield from order_matches(
            match_definition(function) for function in find_routes(context.tree)
        )


@detector("fastapi.request_model", description="an endpoint that takes a request model")
def find_request_models(context: FileContext) -> Iterator[Match]:
    """Match a route function with a request model parameter."""
    tree = context.tree
    if tree is None or not imports(tree, "fastapi"):
        return
    models = _collect_model_names(tree)
    yield from order_matches(
        match_definition(function)
        for function in find_routes(tree)
        if any(_names_model(arg, default, models) for arg, default in list_parameters(function))
    )


def _collect_model_names(tree: ast.Module) -> set[str]:
    """Return the file's `BaseModel` classes and the names it imports from third-party code."""
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and any(
            is_named(base, "BaseModel") for base in node.bases
        ):
            names.add(node.name)
        elif isinstance(node, ast.ImportFrom) and (
            node.level > 0 or (node.module or "").split(".")[0] not in _NOT_MODEL_MODULES
        ):
            names.update(alias.asname or alias.name for alias in node.names if alias.name != "*")
    return names


def _names_model(arg: ast.arg, default: ast.expr | None, models: set[str]) -> bool:
    base, _ = split_annotated(arg.annotation)
    return (
        default is None
        and not holds_depends(arg.annotation)
        and isinstance(base, ast.Name)
        and base.id in models
    )


@detector("fastapi.http_exception", description="a raised HTTPException with a status code")
def find_http_exceptions(context: FileContext) -> Iterator[Match]:
    """Match a `raise HTTPException(…)` that gives a status code."""
    if context.tree is None:
        return
    yield from order_matches(
        match_statement(node, scope)
        for node, scope in walk_scoped(context.tree)
        if isinstance(node, ast.Raise)
        and isinstance(node.exc, ast.Call)
        and is_named(node.exc, "HTTPException")
        and get_status_code(node.exc) is not None
    )


@detector("fastapi.depends", description="an endpoint with a Depends dependency")
def find_depends(context: FileContext) -> Iterator[Match]:
    """Match a route function with a `Depends(…)` parameter."""
    if context.tree is None or not imports(context.tree, "fastapi"):
        return
    yield from order_matches(
        match_definition(function)
        for function in find_routes(context.tree)
        if any(
            (default is not None and is_call_of(default, "Depends"))
            or holds_depends(arg.annotation)
            for arg, default in list_parameters(function)
        )
    )


@detector("fastapi.router", description="an APIRouter or an include_router call")
def find_routers(context: FileContext) -> Iterator[Match]:
    """Match a call of `APIRouter(…)` or `include_router(…)`."""
    if context.tree is not None:
        yield from match_calls(context.tree, "APIRouter", "include_router")


@detector("fastapi.test_client", description="a FastAPI TestClient in a test file")
def find_test_clients(context: FileContext) -> Iterator[Match]:
    """Match a call of `TestClient(…)` in a test file."""
    if context.tree is not None and is_test_file(context.path):
        yield from match_calls(context.tree, "TestClient")
