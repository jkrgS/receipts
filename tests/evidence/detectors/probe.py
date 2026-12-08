"""Helpers the binding tests share: what a name resolves to where a `probe()` call stands."""

import ast
from textwrap import dedent

from receipts.evidence.detectors.bindings import walk_bound


def read_number(node: ast.expr) -> int | None:
    """Read an integer constant, or None for any other expression."""
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, int) else None


def resolve_at_call(source: str, name: str = "x") -> int | None:
    """Return what the name resolves to at the call of `probe()` in the source."""
    for node, resolve in walk_bound(ast.parse(dedent(source)), read_number):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "probe":
            return resolve(name)
    raise AssertionError("no probe call")
