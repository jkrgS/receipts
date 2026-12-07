"""Detectors for FastAPI code."""

import ast
import sys
from collections.abc import Iterator

from receipts.evidence.detectors.framework import FileContext, Match, detector
from receipts.evidence.detectors.syntax import (
    annotated,
    call_matches,
    definition,
    holds_depends,
    imports,
    is_call_of,
    is_named,
    ordered,
    parameters,
    routes,
    scoped,
    statement,
    status_code,
)

# Types that arrive in an endpoint as itself, not as a body, so they never name a request model.
_NOT_MODEL_MODULES = frozenset(
    {*sys.stdlib_module_names, "fastapi", "starlette", "pydantic", "typing_extensions"}
)


@detector("fastapi.app", description="a FastAPI application object")
def find_apps(context: FileContext) -> Iterator[Match]:
    if context.tree is not None and imports(context.tree, "fastapi"):
        yield from call_matches(context.tree, "FastAPI")


@detector("fastapi.route", description="an endpoint function with an HTTP verb decorator")
def find_routes(context: FileContext) -> Iterator[Match]:
    if context.tree is not None and imports(context.tree, "fastapi"):
        yield from ordered(definition(function) for function in routes(context.tree))


@detector("fastapi.request_model", description="an endpoint that takes a request model")
def find_request_models(context: FileContext) -> Iterator[Match]:
    tree = context.tree
    if tree is None or not imports(tree, "fastapi"):
        return
    models = _model_names(tree)
    yield from ordered(
        definition(function)
        for function in routes(tree)
        if any(_names_model(arg, default, models) for arg, default in parameters(function))
    )


def _model_names(tree: ast.Module) -> set[str]:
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
    base, _ = annotated(arg.annotation)
    return (
        default is None
        and not holds_depends(arg.annotation)
        and isinstance(base, ast.Name)
        and base.id in models
    )


@detector("fastapi.http_exception", description="a raised HTTPException with a status code")
def find_http_exceptions(context: FileContext) -> Iterator[Match]:
    if context.tree is None:
        return
    yield from ordered(
        statement(node, scope)
        for node, scope in scoped(context.tree)
        if isinstance(node, ast.Raise)
        and isinstance(node.exc, ast.Call)
        and is_named(node.exc, "HTTPException")
        and status_code(node.exc) is not None
    )


@detector("fastapi.depends", description="an endpoint with a Depends dependency")
def find_depends(context: FileContext) -> Iterator[Match]:
    if context.tree is None or not imports(context.tree, "fastapi"):
        return
    yield from ordered(
        definition(function)
        for function in routes(context.tree)
        if any(
            (default is not None and is_call_of(default, "Depends"))
            or holds_depends(arg.annotation)
            for arg, default in parameters(function)
        )
    )


@detector("fastapi.router", description="an APIRouter or an include_router call")
def find_routers(context: FileContext) -> Iterator[Match]:
    if context.tree is not None:
        yield from call_matches(context.tree, "APIRouter", "include_router")
