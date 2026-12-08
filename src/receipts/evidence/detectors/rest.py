"""Detectors for REST API design: verbs, status codes and pagination."""

import ast
from collections.abc import Iterator

from receipts.evidence.detectors.framework import FileContext, Match, detector
from receipts.evidence.detectors.scopes import (
    walk_scoped,
)
from receipts.evidence.detectors.syntax import (
    find_routes,
    format_dotted,
    get_route_verb,
    get_status_code,
    is_named,
    list_parameters,
    list_route_calls,
    match_definition,
    match_statement,
    order_matches,
)

_MIN_VERBS = 3
_CLIENT_ERRORS = range(400, 500)
_PAGE_PARAMETERS = frozenset({"limit", "offset", "page", "page_size", "cursor"})


@detector("rest.verbs", description="endpoints that use three or more HTTP verbs")
def find_verbs(context: FileContext) -> Iterator[Match]:
    """Match the routes of a file that uses three or more HTTP verbs."""
    if context.tree is None:
        return
    functions = list(find_routes(context.tree))
    verbs = {get_route_verb(call) for function in functions for call in list_route_calls(function)}
    if len(verbs) >= _MIN_VERBS:
        spans = [match_definition(function) for function in functions]
        first = min(span.line_start for span in spans)
        last = max(span.line_end for span in spans)
        yield Match(first, last, ",".join(sorted(verbs)))


@detector("rest.status_codes", description="a route status code or a 4xx HTTPException")
def find_status_codes(context: FileContext) -> Iterator[Match]:
    """Match a route decorator with a `status_code`, or a 4xx `HTTPException`."""
    if context.tree is None:
        return
    with_status = {
        id(call)
        for function in find_routes(context.tree)
        for call in list_route_calls(function)
        if any(keyword.arg == "status_code" for keyword in call.keywords)
    }
    yield from order_matches(
        match_statement(node, scope)
        for node, scope in walk_scoped(context.tree)
        if isinstance(node, ast.Call) and (id(node) in with_status or _is_client_error(node))
    )


def _is_client_error(call: ast.Call) -> bool:
    """Return whether the call is an `HTTPException` whose status code is a 4xx one."""
    if not is_named(call, "HTTPException"):
        return False
    code = get_status_code(call)
    if isinstance(code, ast.Constant):
        return isinstance(code.value, int) and code.value in _CLIENT_ERRORS
    if isinstance(code, ast.Name | ast.Attribute):
        return format_dotted(code).rpartition(".")[2].startswith("HTTP_4")
    return False


@detector("rest.pagination", description="an endpoint with a limit, offset, page or cursor")
def find_pagination(context: FileContext) -> Iterator[Match]:
    """Match a route function with a limit, offset, page or cursor parameter."""
    if context.tree is None:
        return
    yield from order_matches(
        match_definition(function)
        for function in find_routes(context.tree)
        if any(arg.arg in _PAGE_PARAMETERS for arg, _ in list_parameters(function))
    )
