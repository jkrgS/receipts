"""Detectors for REST API design: verbs, status codes and pagination."""

import ast
from collections.abc import Iterator

from receipts.evidence.detectors.framework import FileContext, Match, detector
from receipts.evidence.detectors.syntax import (
    definition,
    dotted,
    is_named,
    ordered,
    parameters,
    route_calls,
    route_verb,
    routes,
    scoped,
    statement,
    status_code,
)

_MIN_VERBS = 3
_CLIENT_ERRORS = range(400, 500)
_PAGE_PARAMETERS = frozenset({"limit", "offset", "page", "page_size", "cursor"})


@detector("rest.verbs", description="endpoints that use three or more HTTP verbs")
def find_verbs(context: FileContext) -> Iterator[Match]:
    if context.tree is None:
        return
    functions = list(routes(context.tree))
    verbs = {route_verb(call) for function in functions for call in route_calls(function)}
    if len(verbs) >= _MIN_VERBS:
        spans = [definition(function) for function in functions]
        first = min(span.line_start for span in spans)
        last = max(span.line_end for span in spans)
        yield Match(first, last, ",".join(sorted(verbs)))


@detector("rest.status_codes", description="a route status code or a 4xx HTTPException")
def find_status_codes(context: FileContext) -> Iterator[Match]:
    if context.tree is None:
        return
    with_status = {
        id(call)
        for function in routes(context.tree)
        for call in route_calls(function)
        if any(keyword.arg == "status_code" for keyword in call.keywords)
    }
    yield from ordered(
        statement(node, scope)
        for node, scope in scoped(context.tree)
        if isinstance(node, ast.Call) and (id(node) in with_status or _is_client_error(node))
    )


def _is_client_error(call: ast.Call) -> bool:
    """Return whether the call is an `HTTPException` whose status code is a 4xx one."""
    if not is_named(call, "HTTPException"):
        return False
    code = status_code(call)
    if isinstance(code, ast.Constant):
        return isinstance(code.value, int) and code.value in _CLIENT_ERRORS
    if isinstance(code, ast.Name | ast.Attribute):
        return dotted(code).rpartition(".")[2].startswith("HTTP_4")
    return False


@detector("rest.pagination", description="an endpoint with a limit, offset, page or cursor")
def find_pagination(context: FileContext) -> Iterator[Match]:
    if context.tree is None:
        return
    yield from ordered(
        definition(function)
        for function in routes(context.tree)
        if any(arg.arg in _PAGE_PARAMETERS for arg, _ in parameters(function))
    )
