"""Detectors for Python language features."""

import ast
from collections.abc import Iterator

from receipts.evidence.detectors.framework import FileContext, Match, detector
from receipts.evidence.detectors.scopes import (
    walk_own_nodes,
    walk_scoped,
)
from receipts.evidence.detectors.syntax import (
    FUNCTIONS,
    format_dotted,
    list_decorators,
    match_definition,
    match_statement,
    matches_name,
    order_matches,
)

_COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
_METHOD_RECEIVERS = frozenset({"self", "cls"})


@detector(
    "python.typed_functions",
    description="a function with every parameter and its return annotated",
)
def find_typed_functions(context: FileContext) -> Iterator[Match]:
    """Match a function whose parameters and return value are all annotated."""
    if context.tree is None:
        return
    yield from order_matches(
        match_definition(node)
        for node in ast.walk(context.tree)
        if isinstance(node, FUNCTIONS) and _is_typed(node)
    )


def _is_typed(function: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    args = function.args
    positional = [*args.posonlyargs, *args.args]
    if positional and positional[0].arg in _METHOD_RECEIVERS:
        positional = positional[1:]
    others = [arg for arg in (args.vararg, args.kwarg) if arg is not None]
    parameters = [*positional, *args.kwonlyargs, *others]
    return function.returns is not None and all(arg.annotation is not None for arg in parameters)


@detector("python.dataclass", description="a class decorated with @dataclass")
def find_dataclasses(context: FileContext) -> Iterator[Match]:
    """Match a class decorated with `dataclass`."""
    if context.tree is None:
        return
    yield from order_matches(
        match_definition(node)
        for node in ast.walk(context.tree)
        if isinstance(node, ast.ClassDef)
        and any(matches_name(name, "dataclass") for name in list_decorators(node))
    )


@detector("python.comprehension", description="a comprehension or a generator expression")
def find_comprehensions(context: FileContext) -> Iterator[Match]:
    """Match a list, set or dict comprehension, or a generator expression."""
    if context.tree is None:
        return
    yield from order_matches(
        match_statement(node, scope)
        for node, scope in walk_scoped(context.tree)
        if isinstance(node, _COMPREHENSIONS)
    )


@detector("python.generator", description="a function that yields values")
def find_generators(context: FileContext) -> Iterator[Match]:
    """Match a function whose own body yields."""
    if context.tree is None:
        return
    yield from order_matches(
        match_definition(node)
        for node in ast.walk(context.tree)
        if isinstance(node, FUNCTIONS)
        and any(isinstance(inner, ast.Yield | ast.YieldFrom) for inner in walk_own_nodes(node))
    )


@detector("python.context_manager", description="a with block or a custom context manager")
def find_context_managers(context: FileContext) -> Iterator[Match]:
    """Match a `with` block, a class that is a context manager, or a decorated function."""
    if context.tree is None:
        return
    matches: list[Match] = []
    for node, scope in walk_scoped(context.tree):
        if isinstance(node, ast.With | ast.AsyncWith):
            matches.append(match_statement(node, scope))
        elif isinstance(node, ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef) and (
            _is_context_manager(node)
        ):
            matches.append(match_definition(node))
    yield from order_matches(matches)


def _is_context_manager(node: ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Return whether a class defines the protocol, or a function is a generator-based manager."""
    if isinstance(node, ast.ClassDef):
        defined = {member.name for member in node.body if isinstance(member, FUNCTIONS)}
        return {"__enter__", "__exit__"} <= defined or {"__aenter__", "__aexit__"} <= defined
    return any(
        matches_name(name, "contextmanager", "asynccontextmanager")
        for name in list_decorators(node)
    )


@detector("python.custom_exception", description="a custom exception class")
def find_custom_exceptions(context: FileContext) -> Iterator[Match]:
    """Match a class with an exception base."""
    if context.tree is None:
        return
    yield from order_matches(
        match_definition(node)
        for node in ast.walk(context.tree)
        if isinstance(node, ast.ClassDef)
        and any(
            format_dotted(base).rpartition(".")[2].endswith(("Error", "Exception"))
            for base in node.bases
        )
    )


@detector("python.pattern_matching", description="a match statement with two or more cases")
def find_pattern_matching(context: FileContext) -> Iterator[Match]:
    """Match a `match` statement with two or more cases."""
    if context.tree is None:
        return
    yield from order_matches(
        match_statement(node, scope)
        for node, scope in walk_scoped(context.tree)
        if isinstance(node, ast.Match) and len(node.cases) > 1
    )
