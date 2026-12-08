"""Helpers the binding tests share: what a name resolves to, and the SQL text it leads to."""

import ast
from textwrap import dedent

from receipts.evidence.detectors.bindings import walk_bound
from receipts.evidence.detectors.sqltext import find_sql_texts


def read_number(node: ast.expr) -> int | None:
    """Read an integer constant, or None for any other expression."""
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, int) else None


def resolve_at_call(source: str, name: str = "x") -> int | None:
    """Return what the name resolves to at the call of `probe()` in the source."""
    for node, resolve in walk_bound(ast.parse(dedent(source)), read_number):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "probe":
            return resolve(name)
    raise AssertionError("no probe call")


def list_sql_texts(source: str) -> list[str]:
    """Return the SQL texts `find_sql_texts` finds in the source, sorted."""
    return sorted(text for _, text in find_sql_texts(ast.parse(dedent(source))))
