"""Walkers that follow Python's scopes: which function or class a node sits in, and what it owns."""

import ast
from collections.abc import Iterator, Sequence

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
SCOPES = (*FUNCTIONS, ast.ClassDef)
NESTED = (*SCOPES, ast.Lambda)

type Function = ast.FunctionDef | ast.AsyncFunctionDef
type Definition = Function | ast.ClassDef
type Scope = ast.Module | Definition | ast.Lambda | ast.With | ast.AsyncWith


def walk_scoped(tree: ast.Module) -> Iterator[tuple[ast.AST, str]]:
    """Yield every node in source order with its nearest function or class, or `<module>`."""
    stack: list[tuple[ast.AST, str]] = [(tree, "<module>")]
    while stack:
        node, scope = stack.pop()
        yield node, scope
        inner = node.name if isinstance(node, SCOPES) else scope
        stack.extend((child, inner) for child in reversed(list(ast.iter_child_nodes(node))))


def map_scopes(tree: ast.Module) -> dict[int, str]:
    """Map the id of every node to its nearest function or class, or `<module>`."""
    return {id(node): scope for node, scope in walk_scoped(tree)}


def walk_own_nodes(scope: Scope) -> Iterator[ast.AST]:
    """Yield the nodes of a body, never entering a nested function, class or lambda."""
    return walk_nodes(scope.body if isinstance(scope.body, list) else [scope.body])


def walk_nodes(roots: Sequence[ast.AST]) -> Iterator[ast.AST]:
    """Yield the roots and the nodes under them, never entering a nested scope or lambda."""
    stack = list(reversed(roots))
    while stack:
        node = stack.pop()
        yield node
        if not isinstance(node, NESTED):
            stack.extend(reversed(list(ast.iter_child_nodes(node))))
