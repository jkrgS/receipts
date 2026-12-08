"""Detectors for pytest tests."""

import ast
from collections.abc import Iterator

from receipts.evidence.detectors.files import is_test_file
from receipts.evidence.detectors.framework import FileContext, Match, detector
from receipts.evidence.detectors.syntax import (
    FUNCTIONS,
    find_import_nodes,
    is_named,
    list_decorators,
    list_parameters,
    match_definition,
    match_statement,
    matches_name,
    order_matches,
    walk_own_nodes,
    walk_scoped,
)

_MOCK_FIXTURES = frozenset({"monkeypatch", "mocker"})


@detector("pytest.test_function", description="a test function that asserts something")
def find_test_functions(context: FileContext) -> Iterator[Match]:
    """Match a `test_` function of a test file whose own body asserts."""
    if context.tree is None or not is_test_file(context.path):
        return
    yield from order_matches(
        match_definition(node)
        for node in ast.walk(context.tree)
        if isinstance(node, FUNCTIONS)
        and node.name.startswith("test_")
        and any(isinstance(inner, ast.Assert) for inner in walk_own_nodes(node))
    )


@detector("pytest.fixture", description="a pytest fixture")
def find_fixtures(context: FileContext) -> Iterator[Match]:
    """Match a function decorated with `fixture`."""
    if context.tree is None:
        return
    yield from order_matches(
        match_definition(node)
        for node in ast.walk(context.tree)
        if isinstance(node, FUNCTIONS)
        and any(matches_name(name, "fixture") for name in list_decorators(node))
    )


@detector("pytest.parametrize", description="a test parametrized with pytest.mark.parametrize")
def find_parametrized(context: FileContext) -> Iterator[Match]:
    """Match a function decorated with a `mark.parametrize(…)` call."""
    if context.tree is None:
        return
    yield from order_matches(
        match_definition(node)
        for node in ast.walk(context.tree)
        if isinstance(node, FUNCTIONS)
        and any(
            isinstance(decorator, ast.Call) and is_named(decorator, "mark.parametrize")
            for decorator in node.decorator_list
        )
    )


@detector("pytest.mock", description="a test that uses monkeypatch, mocker or unittest.mock")
def find_mocks(context: FileContext) -> Iterator[Match]:
    """Match a test with a `monkeypatch` or `mocker` parameter, or an import of `unittest.mock`."""
    tree = context.tree
    if tree is None or not is_test_file(context.path):
        return
    imported = {id(node) for node in find_import_nodes(tree, "unittest.mock")}
    tests = (
        match_definition(node)
        for node in ast.walk(tree)
        if isinstance(node, FUNCTIONS)
        and node.name.startswith("test_")
        and any(arg.arg in _MOCK_FIXTURES for arg, _ in list_parameters(node))
    )
    imports = (
        match_statement(node, scope)
        for node, scope in walk_scoped(tree)
        if isinstance(node, ast.Import | ast.ImportFrom)
        and (id(node) in imported or _imports_mock_module(node))
    )
    yield from order_matches([*tests, *imports])


def _imports_mock_module(node: ast.Import | ast.ImportFrom) -> bool:
    return (
        isinstance(node, ast.ImportFrom)
        and node.level == 0
        and node.module == "unittest"
        and any(alias.name == "mock" for alias in node.names)
    )
