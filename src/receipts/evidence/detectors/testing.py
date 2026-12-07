"""Detectors for pytest tests."""

import ast
from collections.abc import Iterator

from receipts.evidence.detectors.files import is_test_file
from receipts.evidence.detectors.framework import FileContext, Match, detector
from receipts.evidence.detectors.syntax import (
    FUNCTIONS,
    is_named,
    list_decorators,
    match_definition,
    matches_name,
    order_matches,
    walk_own_nodes,
)


@detector("pytest.test_function", description="a test function that asserts something")
def find_test_functions(context: FileContext) -> Iterator[Match]:
    if context.tree is None or not is_test_file(context.path):
        return
    """Match a `test_` function of a test file whose own body asserts."""
    yield from order_matches(
        match_definition(node)
        for node in ast.walk(context.tree)
        if isinstance(node, FUNCTIONS)
        and node.name.startswith("test_")
        and any(isinstance(inner, ast.Assert) for inner in walk_own_nodes(node))
    )


@detector("pytest.fixture", description="a pytest fixture")
def find_fixtures(context: FileContext) -> Iterator[Match]:
    if context.tree is None:
        return
    """Match a function decorated with `fixture`."""
    yield from order_matches(
        match_definition(node)
        for node in ast.walk(context.tree)
        if isinstance(node, FUNCTIONS)
        and any(matches_name(name, "fixture") for name in list_decorators(node))
    )


@detector("pytest.parametrize", description="a test parametrized with pytest.mark.parametrize")
def find_parametrized(context: FileContext) -> Iterator[Match]:
    if context.tree is None:
        return
    """Match a function decorated with a `mark.parametrize(…)` call."""
    yield from order_matches(
        match_definition(node)
        for node in ast.walk(context.tree)
        if isinstance(node, FUNCTIONS)
        and any(
            isinstance(decorator, ast.Call) and is_named(decorator, "mark.parametrize")
            for decorator in node.decorator_list
        )
    )
